import json
from pathlib import Path
import time
import traceback

import unreal


SOURCE_MESH_PATH = "/Game/GVHMRPreview/smpl_dance_preview_mesh_anim.smpl_dance_preview_mesh_anim"
SOURCE_ANIM_PATH = "/Game/GVHMRPreview/smpl_dance_preview_mesh_anim_Anim.smpl_dance_preview_mesh_anim_Anim"
TARGET_MESH_PATH = "/MoverTests/Characters/Mannequins/Meshes/SKM_Manny.SKM_Manny"
UE_PREVIEW_LEVEL = "/Game/GVHMRPreview/LVL_GVHMR_DancePreview"

IK_DIR = "/Game/GVHMRPreview/IK"
RETARGET_DIR = "/Game/GVHMRPreview/MannyRetarget"
SOURCE_IK_PATH = IK_DIR + "/IK_SMPL_GVHMR"
TARGET_IK_PATH = IK_DIR + "/IK_Manny_Simple"
RETARGETER_PATH = IK_DIR + "/RTG_SMPL_to_Manny"
RETARGETED_ANIM_PATH = RETARGET_DIR + "/MannyFull_smpl_dance_preview_mesh_anim_Anim"

MANNY_ACTOR_LABEL = "Manny_RetargetPreview_Actor"
RESULT_PATH = Path(__file__).resolve().parents[1] / "outputs" / "ue_preview" / "ue_manny_retarget_result.json"


SOURCE_CHAINS = [
    ("Spine", "spine1", "head"),
    ("LeftShoulder", "left_collar", "left_shoulder"),
    ("RightShoulder", "right_collar", "right_shoulder"),
    ("LeftArm", "left_shoulder", "left_wrist"),
    ("RightArm", "right_shoulder", "right_wrist"),
    ("LeftLeg", "left_hip", "left_foot"),
    ("RightLeg", "right_hip", "right_foot"),
]

TARGET_CHAINS = [
    ("Spine", "spine_01", "head"),
    ("LeftShoulder", "clavicle_l", "upperarm_l"),
    ("RightShoulder", "clavicle_r", "upperarm_r"),
    ("LeftArm", "upperarm_l", "hand_l"),
    ("RightArm", "upperarm_r", "hand_r"),
    ("LeftLeg", "thigh_l", "foot_l"),
    ("RightLeg", "thigh_r", "foot_r"),
]


def object_path(asset_path):
    leaf = asset_path.rsplit("/", 1)[-1]
    return asset_path + "." + leaf


def load_asset(path):
    asset = unreal.load_asset(path)
    if not asset:
        raise RuntimeError("Could not load asset: " + path)
    return asset


def safe_delete_asset(asset_path, log):
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        try:
            deleted = unreal.EditorAssetLibrary.delete_asset(asset_path)
            log.append({"delete": asset_path, "deleted": bool(deleted)})
        except Exception as exc:
            log.append({"delete": asset_path, "delete_error": repr(exc)})


def get_bones_from_mesh(mesh):
    actor = None
    try:
        actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        actor = actor_subsystem.spawn_actor_from_class(
            unreal.SkeletalMeshActor,
            unreal.Vector(999999.0, 999999.0, 999999.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        if actor is None:
            return fallback_chain_bones(mesh)
        actor.set_actor_label("TMP_RetargetBoneProbe")
        comp = actor.get_component_by_class(unreal.SkeletalMeshComponent)
        if hasattr(comp, "set_skeletal_mesh_asset"):
            comp.set_skeletal_mesh_asset(mesh)
        else:
            comp.set_editor_property("skeletal_mesh", mesh)
        try:
            comp.refresh_bone_transforms()
        except Exception:
            pass
        return [str(comp.get_bone_name(i)) for i in range(comp.get_num_bones())]
    finally:
        if actor:
            actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
            actor_subsystem.destroy_actor(actor)


def verify_chain_bones(chain_defs, bones, label):
    missing = []
    bone_set = set(bones)
    for chain, start, end in chain_defs:
        if start not in bone_set:
            missing.append({"mesh": label, "chain": chain, "missing": start})
        if end not in bone_set:
            missing.append({"mesh": label, "chain": chain, "missing": end})
    if missing:
        raise RuntimeError("Missing retarget chain bones: " + json.dumps(missing, ensure_ascii=False))


def fallback_chain_bones(mesh):
    path = mesh.get_path_name() if mesh else ""
    if "smpl_dance_preview_mesh_anim" in path:
        chain_defs = SOURCE_CHAINS
        roots = ["SK_SMPL_DancePreview_Rig", "pelvis"]
    elif "SKM_Manny" in path:
        chain_defs = TARGET_CHAINS
        roots = ["root", "pelvis"]
    else:
        chain_defs = []
        roots = []
    return sorted(set(roots + [bone for _chain, start, end in chain_defs for bone in (start, end)]))


def make_ik_rig(name, mesh, retarget_root, chains, log):
    asset_path = IK_DIR + "/" + name
    safe_delete_asset(asset_path, log)
    rig = unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(IK_DIR, name)
    if not rig:
        raise RuntimeError("Could not create IK Rig: " + asset_path)
    controller = unreal.IKRigController.get_controller(rig)
    controller.set_skeletal_mesh(mesh)
    controller.set_retarget_root(retarget_root)
    try:
        controller.set_root_motion_bone(retarget_root)
    except Exception as exc:
        log.append({"set_root_motion_bone_warning": repr(exc), "rig": name})
    created_chains = []
    for chain_name, start, end in chains:
        created = controller.add_retarget_chain(
            unreal.Name(chain_name),
            unreal.Name(start),
            unreal.Name(end),
            unreal.Name("None"),
        )
        created_chains.append(str(created))
    unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=False)
    log.append(
        {
            "ik_rig": asset_path,
            "root": retarget_root,
            "chains": created_chains,
            "asset": rig.get_path_name(),
        }
    )
    return rig


def make_retargeter(source_ik, target_ik, source_mesh, target_mesh, log):
    safe_delete_asset(RETARGETER_PATH, log)
    factory = unreal.IKRetargetFactory()
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    retargeter = tools.create_asset(
        "RTG_SMPL_to_Manny",
        IK_DIR,
        unreal.IKRetargeter,
        factory,
        overwrite_existing=True,
    )
    if not retargeter:
        raise RuntimeError("Could not create IK Retargeter: " + RETARGETER_PATH)

    controller = unreal.IKRetargeterController.get_controller(retargeter)
    controller.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, source_ik)
    controller.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, target_ik)
    controller.set_preview_mesh(unreal.RetargetSourceOrTarget.SOURCE, source_mesh)
    controller.set_preview_mesh(unreal.RetargetSourceOrTarget.TARGET, target_mesh)
    controller.add_default_ops()
    op_count = controller.get_num_retarget_ops()
    configure_pelvis_motion_scale(controller, log)

    mappings = {}
    for chain_name, _start, _end in TARGET_CHAINS:
        ok = controller.set_source_chain(
            unreal.Name(chain_name),
            unreal.Name(chain_name),
        )
        mappings[chain_name] = bool(ok)

    try:
        controller.auto_align_all_bones(
            unreal.RetargetSourceOrTarget.TARGET,
            unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN,
        )
        log.append({"auto_align_target": True})
    except Exception as exc:
        log.append({"auto_align_target_warning": repr(exc)})

    unreal.EditorAssetLibrary.save_asset(RETARGETER_PATH, only_if_is_dirty=False)
    log.append(
        {
            "retargeter": RETARGETER_PATH,
            "ops": op_count,
            "mappings": mappings,
            "asset": retargeter.get_path_name(),
        }
    )
    return retargeter


def configure_pelvis_motion_scale(controller, log):
    for index in range(controller.get_num_retarget_ops()):
        if str(controller.get_op_name(index)) != "Pelvis Motion":
            continue
        op_controller = controller.get_op_controller(index)
        settings = op_controller.get_settings()
        settings.scale_horizontal = 0.01
        settings.scale_vertical = 0.01
        op_controller.set_settings(settings)
        log.append(
            {
                "pelvis_motion_scale": {
                    "op_index": index,
                    "scale_horizontal": settings.scale_horizontal,
                    "scale_vertical": settings.scale_vertical,
                }
            }
        )
        return
    log.append({"pelvis_motion_scale_warning": "Pelvis Motion op not found"})


def retarget_animation(source_mesh, target_mesh, retargeter, log):
    unreal.EditorAssetLibrary.make_directory(RETARGET_DIR)
    safe_delete_asset(RETARGETED_ANIM_PATH, log)

    asset_data = unreal.EditorAssetLibrary.find_asset_data(SOURCE_ANIM_PATH)
    inputs = unreal.IKRetargetBatchOperationInputs(
        assets_to_retarget=[asset_data],
        source_mesh=source_mesh,
        target_mesh=target_mesh,
        ik_retarget_asset=retargeter,
        prefix="MannyFull_",
        target_path=RETARGET_DIR,
        use_source_path=False,
        include_referenced_assets=False,
        overwrite_existing_files=True,
    )
    created = unreal.IKRetargetBatchOperation.run_batch_retarget(inputs)
    created_paths = [data.get_full_name() for data in created]
    log.append({"retarget_created": created_paths})
    if not created_paths:
        raise RuntimeError("Batch retarget returned no created assets")
    unreal.EditorAssetLibrary.save_directory(RETARGET_DIR, only_if_is_dirty=False, recursive=True)
    return created


def first_created_anim(created):
    for data in created:
        try:
            asset = data.get_asset()
        except Exception:
            asset = None
        if asset and asset.get_class().get_name() == "AnimSequence":
            return asset
    asset = unreal.load_asset(object_path(RETARGETED_ANIM_PATH))
    if asset:
        return asset
    raise RuntimeError("Could not locate retargeted AnimSequence")


def set_actor_animation(comp, anim):
    comp.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    if hasattr(comp, "override_animation_data"):
        comp.override_animation_data(anim, True, True, 0.0, 1.0)
    elif hasattr(comp, "set_animation"):
        comp.set_animation(anim)
    else:
        comp.set_editor_property("animation_data", anim)
    try:
        comp.play(True)
    except Exception:
        pass


def spawn_manny_preview(target_mesh, anim, log):
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in actor_subsystem.get_all_level_actors():
        if actor.get_actor_label() == MANNY_ACTOR_LABEL:
            actor_subsystem.destroy_actor(actor)

    actor = actor_subsystem.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(180.0, 0.0, 92.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if actor is None:
        raise RuntimeError("Could not spawn Manny preview actor")
    actor.set_actor_label(MANNY_ACTOR_LABEL)
    actor.set_actor_rotation(unreal.Rotator(0.0, 0.0, 0.0), False)
    comp = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if hasattr(comp, "set_skeletal_mesh_asset"):
        comp.set_skeletal_mesh_asset(target_mesh)
    else:
        comp.set_editor_property("skeletal_mesh", target_mesh)
    set_actor_animation(comp, anim)
    origin, extent = actor.get_actor_bounds(False, False)
    log.append(
        {
            "manny_actor": actor.get_actor_label(),
            "location": [actor.get_actor_location().x, actor.get_actor_location().y, actor.get_actor_location().z],
            "bounds_origin": [origin.x, origin.y, origin.z],
            "bounds_extent": [extent.x, extent.y, extent.z],
            "anim": anim.get_path_name(),
        }
    )
    return actor


def main():
    log = []
    result = {"ok": False, "log": log}
    try:
        level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        try:
            unreal.EditorLevelLibrary.editor_end_play()
            level_subsystem.editor_request_end_play()
            time.sleep(1.0)
        except Exception:
            pass
        if level_subsystem.is_in_play_in_editor():
            raise RuntimeError("Editor is still in Play In Editor mode")
        level_subsystem.load_level(UE_PREVIEW_LEVEL)

        registry = unreal.AssetRegistryHelpers.get_asset_registry()
        registry.scan_paths_synchronous(["/Game/GVHMRPreview", "/Game/Mannequins"], True)
        unreal.EditorAssetLibrary.make_directory(IK_DIR)

        source_mesh = load_asset(SOURCE_MESH_PATH)
        target_mesh = load_asset(TARGET_MESH_PATH)
        source_anim = load_asset(SOURCE_ANIM_PATH)

        source_bones = get_bones_from_mesh(source_mesh)
        target_bones = get_bones_from_mesh(target_mesh)
        verify_chain_bones(SOURCE_CHAINS, source_bones, "source")
        verify_chain_bones(TARGET_CHAINS, target_bones, "target")
        log.append(
            {
                "source_bone_count": len(source_bones),
                "target_bone_count": len(target_bones),
                "source_anim_length": source_anim.get_play_length(),
                "source_anim_frames": source_anim.get_editor_property("number_of_sampled_frames"),
            }
        )

        source_ik = make_ik_rig("IK_SMPL_GVHMR", source_mesh, "pelvis", SOURCE_CHAINS, log)
        target_ik = make_ik_rig("IK_Manny_Simple", target_mesh, "pelvis", TARGET_CHAINS, log)
        retargeter = make_retargeter(source_ik, target_ik, source_mesh, target_mesh, log)
        created = retarget_animation(source_mesh, target_mesh, retargeter, log)
        anim = first_created_anim(created)
        spawn_manny_preview(target_mesh, anim, log)
        unreal.EditorLevelLibrary.save_current_level()

        result["ok"] = True
        result["retargeted_anim"] = anim.get_path_name()
    except Exception:
        result["error"] = traceback.format_exc()
    try:
        RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
        RESULT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        result["result_write_error"] = repr(exc)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


RESULT = main()
