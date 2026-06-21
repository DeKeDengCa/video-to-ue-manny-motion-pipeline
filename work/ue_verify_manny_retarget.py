from __future__ import annotations

import json
import sys
from pathlib import Path

import unreal


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_preview_paths import UE_PREVIEW_DIR, UE_PREVIEW_LEVEL


MANNY_ACTOR_LABEL = "Manny_RetargetPreview_Actor"
TARGET_MESH_PATH = "/MoverTests/Characters/Mannequins/Meshes/SKM_Manny.SKM_Manny"
RETARGETED_ANIM_PATH = "/Game/GVHMRPreview/MannyRetarget/MannyFull_smpl_dance_preview_mesh_anim_Anim"


def main() -> None:
    result = verify()
    (UE_PREVIEW_DIR / "ue_manny_retarget_verification.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


def verify() -> dict:
    target_mesh = load_asset(TARGET_MESH_PATH)
    retargeted_anim = load_asset(RETARGETED_ANIM_PATH)
    require(isinstance(retargeted_anim, unreal.AnimSequence), "retargeted asset is not an AnimSequence")

    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    require(level_subsystem.load_level(UE_PREVIEW_LEVEL), f"could not load level: {UE_PREVIEW_LEVEL}")
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = [
        actor
        for actor in actor_subsystem.get_all_level_actors()
        if actor.get_actor_label() == MANNY_ACTOR_LABEL
    ]
    require(len(actors) == 1, f"expected one Manny actor, got {len(actors)}")

    actor = actors[0]
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    require(component is not None, "Manny actor has no SkeletalMeshComponent")
    component_mesh = get_component_mesh(component)
    require(component_mesh is not None, "Manny actor has no skeletal mesh")
    require(component_mesh.get_path_name() == target_mesh.get_path_name(), "Manny actor mesh mismatch")

    animation_data = component.get_editor_property("animation_data")
    anim_to_play = animation_data.get_editor_property("anim_to_play")
    require(anim_to_play is not None, "Manny actor has no assigned animation")
    require(anim_to_play.get_path_name() == retargeted_anim.get_path_name(), "Manny actor animation mismatch")

    origin, extent = actor.get_actor_bounds(False, False)
    require(max(abs(extent.x), abs(extent.y), abs(extent.z)) > 1.0, "Manny actor bounds are empty")

    return {
        "verified": True,
        "level": UE_PREVIEW_LEVEL,
        "actor": MANNY_ACTOR_LABEL,
        "mesh": component_mesh.get_path_name(),
        "animation": retargeted_anim.get_path_name(),
        "animation_length": float(retargeted_anim.get_play_length()),
        "animation_frames": int(retargeted_anim.get_editor_property("number_of_sampled_frames")),
        "bounds_origin": vector_tuple(origin),
        "bounds_extent": vector_tuple(extent),
        "pelvis_location": socket_location(component, "pelvis"),
        "head_location": socket_location(component, "head"),
    }


def load_asset(path: str):
    asset = unreal.load_asset(path)
    require(asset is not None, f"could not load asset: {path}")
    return asset


def get_component_mesh(component: unreal.SkeletalMeshComponent):
    if hasattr(component, "get_skeletal_mesh_asset"):
        return component.get_skeletal_mesh_asset()
    if hasattr(component, "get_skinned_asset"):
        return component.get_skinned_asset()
    return component.skeletal_mesh


def socket_location(component: unreal.SkeletalMeshComponent, bone_name: str) -> tuple[float, float, float]:
    return vector_tuple(component.get_socket_location(bone_name))


def vector_tuple(vector: unreal.Vector) -> tuple[float, float, float]:
    return (float(vector.x), float(vector.y), float(vector.z))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(f"verification failed: {message}")


if __name__ == "__main__":
    main()
