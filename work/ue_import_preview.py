from __future__ import annotations

import sys
from pathlib import Path
import json

import unreal


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_preview_paths import PREVIEW_FBX, UE_IMPORT_DESTINATION, UE_PREVIEW_DIR, UE_PREVIEW_LEVEL


ACTOR_LABEL = "SMPL_DancePreview_Actor"
IMPORTED_ASSET_PATHS = [
    f"{UE_IMPORT_DESTINATION}/smpl_dance_preview_mesh_anim_Anim",
    f"{UE_IMPORT_DESTINATION}/smpl_dance_preview_mesh_anim",
    f"{UE_IMPORT_DESTINATION}/smpl_dance_preview_mesh_anim_Skeleton",
]


def main() -> None:
    require(PREVIEW_FBX.exists(), f"Preview FBX does not exist: {PREVIEW_FBX}")
    ensure_directory(UE_IMPORT_DESTINATION)
    clear_preview_level_references()
    delete_existing_imported_assets()
    imported_paths = import_preview_fbx()
    assets = load_preview_assets(imported_paths)
    setup_preview_level(assets["skeletal_mesh"], assets["anim_sequence"])
    unreal.EditorAssetLibrary.save_directory(UE_IMPORT_DESTINATION, only_if_is_dirty=False, recursive=True)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    write_import_result(assets["skeletal_mesh"], assets["anim_sequence"])
    print("ue_import_preview=ok")
    print(f"skeletal_mesh={assets['skeletal_mesh'].get_path_name()}")
    print(f"anim_sequence={assets['anim_sequence'].get_path_name()}")
    print(f"level={UE_PREVIEW_LEVEL}")


def import_preview_fbx() -> list[str]:
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", as_ue_path(PREVIEW_FBX))
    task.set_editor_property("destination_path", UE_IMPORT_DESTINATION)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", True)
    task.set_editor_property("save", True)

    options = unreal.FbxImportUI()
    options.set_editor_property("automated_import_should_detect_type", False)
    options.set_editor_property("import_as_skeletal", True)
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_materials", True)
    options.set_editor_property("import_textures", False)
    options.set_editor_property("import_animations", True)
    options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)

    skeletal_mesh_data = options.get_editor_property("skeletal_mesh_import_data")
    skeletal_mesh_data.set_editor_property("import_morph_targets", False)
    skeletal_mesh_data.set_editor_property("update_skeleton_reference_pose", True)
    skeletal_mesh_data.set_editor_property("convert_scene", True)
    skeletal_mesh_data.set_editor_property("convert_scene_unit", False)
    skeletal_mesh_data.set_editor_property("import_uniform_scale", 0.01)

    anim_data = options.get_editor_property("anim_sequence_import_data")
    anim_data.set_editor_property("import_custom_attribute", False)
    anim_data.set_editor_property("remove_redundant_keys", False)
    anim_data.set_editor_property("import_uniform_scale", 0.01)

    task.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    imported_paths = list(task.get_editor_property("imported_object_paths"))
    require(imported_paths, "FBX import produced no assets")
    return imported_paths


def clear_preview_level_references() -> None:
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not unreal.EditorAssetLibrary.does_asset_exist(UE_PREVIEW_LEVEL):
        return

    require(level_subsystem.load_level(UE_PREVIEW_LEVEL), f"Could not load level {UE_PREVIEW_LEVEL}")
    for actor in actor_subsystem.get_all_level_actors():
        if actor.get_actor_label() == ACTOR_LABEL:
            actor_subsystem.destroy_actor(actor)


def delete_existing_imported_assets() -> None:
    for asset_path in IMPORTED_ASSET_PATHS:
        if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
            require(
                unreal.EditorAssetLibrary.delete_asset(asset_path),
                f"Could not delete existing imported asset {asset_path}",
            )


def load_preview_assets(imported_paths: list[str]) -> dict[str, object]:
    candidate_paths = set(imported_paths)
    candidate_paths.update(unreal.EditorAssetLibrary.list_assets(UE_IMPORT_DESTINATION, recursive=True))

    skeletal_mesh = None
    anim_sequence = None
    for asset_path in sorted(candidate_paths):
        asset = unreal.load_asset(asset_path)
        if asset is None:
            continue
        if isinstance(asset, unreal.SkeletalMesh):
            skeletal_mesh = asset
        elif isinstance(asset, unreal.AnimSequence):
            anim_sequence = asset

    require(skeletal_mesh is not None, "Could not find imported SkeletalMesh")
    require(anim_sequence is not None, "Could not find imported AnimSequence")
    return {"skeletal_mesh": skeletal_mesh, "anim_sequence": anim_sequence}


def setup_preview_level(skeletal_mesh: unreal.SkeletalMesh, anim_sequence: unreal.AnimSequence) -> None:
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(UE_PREVIEW_LEVEL):
        require(level_subsystem.load_level(UE_PREVIEW_LEVEL), f"Could not load level {UE_PREVIEW_LEVEL}")
    else:
        require(level_subsystem.new_level(UE_PREVIEW_LEVEL), f"Could not create level {UE_PREVIEW_LEVEL}")

    for actor in actor_subsystem.get_all_level_actors():
        actor_subsystem.destroy_actor(actor)

    preview_actor = actor_subsystem.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(0.0, 0.0, 90.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    preview_actor.set_actor_label(ACTOR_LABEL)
    component = preview_actor.get_editor_property("skeletal_mesh_component")
    component.set_skeletal_mesh_asset(skeletal_mesh)
    component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    component.override_animation_data(anim_sequence, True, True, 0.0, 1.0)
    component.set_update_animation_in_editor(True)

    add_floor(actor_subsystem)
    add_lighting(actor_subsystem)
    add_sky_background(actor_subsystem)
    add_camera(actor_subsystem)
    actor_subsystem.set_selected_level_actors([preview_actor])


def add_floor(actor_subsystem: unreal.EditorActorSubsystem) -> None:
    plane = unreal.load_asset("/Engine/BasicShapes/Plane.Plane")
    if plane is None:
        return
    floor = actor_subsystem.spawn_actor_from_object(
        plane,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    floor.set_actor_label("Preview_Floor")
    floor.set_actor_scale3d(unreal.Vector(8.0, 8.0, 1.0))


def add_lighting(actor_subsystem: unreal.EditorActorSubsystem) -> None:
    light = actor_subsystem.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(-200.0, -250.0, 500.0),
        unreal.Rotator(0.0, -45.0, -35.0),
    )
    light.set_actor_label("Preview_KeyLight")
    light_component = light.get_component_by_class(unreal.DirectionalLightComponent)
    if light_component:
        light_component.set_editor_property("intensity", 8.0)

    point = actor_subsystem.spawn_actor_from_class(
        unreal.PointLight,
        unreal.Vector(-180.0, -260.0, 280.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    point.set_actor_label("Preview_FillLight")
    point_component = point.get_component_by_class(unreal.PointLightComponent)
    if point_component:
        point_component.set_editor_property("intensity", 2200.0)
        point_component.set_editor_property("attenuation_radius", 900.0)

    if hasattr(unreal, "SkyLight"):
        sky = actor_subsystem.spawn_actor_from_class(
            unreal.SkyLight,
            unreal.Vector(0.0, 0.0, 320.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        sky.set_actor_label("Preview_SkyLight")
        sky_component = sky.get_component_by_class(unreal.SkyLightComponent)
        if sky_component:
            sky_component.set_editor_property("intensity", 2.0)


def add_sky_background(actor_subsystem: unreal.EditorActorSubsystem) -> None:
    if hasattr(unreal, "SkyAtmosphere"):
        atmosphere = actor_subsystem.spawn_actor_from_class(
            unreal.SkyAtmosphere,
            unreal.Vector(0.0, 0.0, 0.0),
            unreal.Rotator(0.0, 0.0, 0.0),
        )
        atmosphere.set_actor_label("Preview_SkyAtmosphere")


def add_camera(actor_subsystem: unreal.EditorActorSubsystem) -> None:
    camera_location = unreal.Vector(-260.0, -430.0, 210.0)
    camera_rotation = unreal.Rotator(0.0, -13.0, 59.0)
    camera = actor_subsystem.spawn_actor_from_class(
        unreal.CameraActor,
        camera_location,
        camera_rotation,
    )
    camera.set_actor_label("Preview_Camera")
    camera_component = camera.get_component_by_class(unreal.CameraComponent)
    if camera_component:
        camera_component.set_editor_property("field_of_view", 55.0)
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    for viewport_key in level_subsystem.get_viewport_config_keys():
        level_subsystem.set_level_viewport_camera_info(camera_location, camera_rotation, viewport_key)


def write_import_result(
    skeletal_mesh: unreal.SkeletalMesh,
    anim_sequence: unreal.AnimSequence,
) -> None:
    (UE_PREVIEW_DIR / "ue_import_result.json").write_text(
        json.dumps(
            {
                "imported": True,
                "level": UE_PREVIEW_LEVEL,
                "actor": ACTOR_LABEL,
                "skeletal_mesh": skeletal_mesh.get_path_name(),
                "anim_sequence": anim_sequence.get_path_name(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def ensure_directory(path: str) -> None:
    if not unreal.EditorAssetLibrary.does_directory_exist(path):
        unreal.EditorAssetLibrary.make_directory(path)


def as_ue_path(path: Path) -> str:
    return str(path.resolve()).replace("\\", "/")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


if __name__ == "__main__":
    main()
