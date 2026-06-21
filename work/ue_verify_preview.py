from __future__ import annotations

import sys
from pathlib import Path
import json

import unreal


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_import_preview import ACTOR_LABEL
from ue_preview_paths import UE_IMPORT_DESTINATION, UE_PREVIEW_DIR, UE_PREVIEW_LEVEL


def main() -> None:
    assets = unreal.EditorAssetLibrary.list_assets(UE_IMPORT_DESTINATION, recursive=True)
    skeletal_meshes = [path for path in assets if isinstance(unreal.load_asset(path), unreal.SkeletalMesh)]
    anim_sequences = [path for path in assets if isinstance(unreal.load_asset(path), unreal.AnimSequence)]
    require(skeletal_meshes, "No SkeletalMesh asset found")
    require(anim_sequences, "No AnimSequence asset found")
    require(unreal.EditorAssetLibrary.does_asset_exist(UE_PREVIEW_LEVEL), f"Level missing: {UE_PREVIEW_LEVEL}")

    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    level_subsystem.load_level(UE_PREVIEW_LEVEL)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    preview_actors = [
        actor
        for actor in actor_subsystem.get_all_level_actors()
        if actor.get_actor_label() == ACTOR_LABEL
    ]
    require(len(preview_actors) == 1, f"Expected one preview actor, got {len(preview_actors)}")

    component = preview_actors[0].get_editor_property("skeletal_mesh_component")
    require(component.skeletal_mesh is not None, "Preview actor has no skeletal mesh")
    origin, extent = preview_actors[0].get_actor_bounds(False)
    max_extent = max(abs(extent.x), abs(extent.y), abs(extent.z))
    require(
        max_extent < 300.0,
        f"Preview actor bounds too large: origin={vector_tuple(origin)} extent={vector_tuple(extent)}",
    )

    animation_data = component.get_editor_property("animation_data")
    anim_to_play = animation_data.get_editor_property("anim_to_play")
    require(anim_to_play is not None, "Preview actor has no animation")

    print("ue_verify_preview=ok")
    print(f"skeletal_meshes={len(skeletal_meshes)}")
    print(f"anim_sequences={len(anim_sequences)}")
    print(f"level={UE_PREVIEW_LEVEL}")
    print(f"actor={ACTOR_LABEL}")
    print(f"mesh={component.skeletal_mesh.get_path_name()}")
    print(f"bounds_origin={vector_tuple(origin)}")
    print(f"bounds_extent={vector_tuple(extent)}")
    print(f"animation={anim_to_play.get_path_name()}")
    (UE_PREVIEW_DIR / "ue_preview_verification.json").write_text(
        json.dumps(
            {
                "verified": True,
                "skeletal_mesh_count": len(skeletal_meshes),
                "anim_sequence_count": len(anim_sequences),
                "level": UE_PREVIEW_LEVEL,
                "actor": ACTOR_LABEL,
                "mesh": component.skeletal_mesh.get_path_name(),
                "animation": anim_to_play.get_path_name(),
                "bounds_origin": vector_tuple(origin),
                "bounds_extent": vector_tuple(extent),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(f"verification failed: {message}")


def vector_tuple(vector: unreal.Vector) -> tuple[float, float, float]:
    return (float(vector.x), float(vector.y), float(vector.z))


if __name__ == "__main__":
    main()
