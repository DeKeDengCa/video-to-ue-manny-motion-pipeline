from __future__ import annotations

import json
import sys
from pathlib import Path

import unreal


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_preview_paths import UE_PREVIEW_DIR, UE_PREVIEW_LEVEL


SKY_LABELS = {"Preview_SkySphere", "Preview_SkyAtmosphere"}


def main() -> None:
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(UE_PREVIEW_LEVEL):
        if not level_subsystem.load_level(UE_PREVIEW_LEVEL):
            raise RuntimeError(f"Could not load level: {UE_PREVIEW_LEVEL}")
    else:
        if not level_subsystem.new_level(UE_PREVIEW_LEVEL):
            raise RuntimeError(f"Could not create level: {UE_PREVIEW_LEVEL}")

    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in actor_subsystem.get_all_level_actors():
        if actor.get_actor_label() in SKY_LABELS:
            actor_subsystem.destroy_actor(actor)

    created = []
    sky_actor = spawn_bp_sky_sphere(actor_subsystem)
    if sky_actor is None:
        sky_actor = spawn_static_sky_sphere(actor_subsystem)
    if sky_actor is not None:
        created.append(actor_summary(sky_actor))

    atmosphere = spawn_sky_atmosphere(actor_subsystem)
    if atmosphere is not None:
        created.append(actor_summary(atmosphere))

    level_subsystem.save_current_level()
    (UE_PREVIEW_DIR / "ue_sky_background_result.json").write_text(
        json.dumps({"created": created}, indent=2),
        encoding="utf-8",
    )
    print("ue_add_sky_background=ok")
    print(json.dumps({"created": created}, indent=2))
    unreal.SystemLibrary.quit_editor()


def spawn_bp_sky_sphere(actor_subsystem: unreal.EditorActorSubsystem) -> unreal.Actor | None:
    blueprint = unreal.load_asset("/Engine/EngineSky/BP_Sky_Sphere.BP_Sky_Sphere")
    if blueprint is None:
        return None
    try:
        sky_class = blueprint.get_editor_property("generated_class")
    except Exception:
        return None
    if sky_class is None:
        return None
    actor = actor_subsystem.spawn_actor_from_class(
        sky_class,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if actor is None:
        return None
    actor.set_actor_label("Preview_SkySphere")
    actor.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
    return actor


def spawn_static_sky_sphere(actor_subsystem: unreal.EditorActorSubsystem) -> unreal.Actor | None:
    sky_mesh = unreal.load_asset("/Engine/EngineSky/SM_SkySphere.SM_SkySphere")
    sky_material = unreal.load_asset("/Engine/EngineSky/M_Sky_Panning_Clouds2.M_Sky_Panning_Clouds2")
    if sky_mesh is None:
        return None
    actor = actor_subsystem.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if actor is None:
        return None
    actor.set_actor_label("Preview_SkySphere")
    actor.set_actor_scale3d(unreal.Vector(80.0, 80.0, 80.0))
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is not None:
        component.set_static_mesh(sky_mesh)
        if sky_material is not None:
            component.set_material(0, sky_material)
    return actor


def spawn_sky_atmosphere(actor_subsystem: unreal.EditorActorSubsystem) -> unreal.Actor | None:
    if not hasattr(unreal, "SkyAtmosphere"):
        return None
    actor = actor_subsystem.spawn_actor_from_class(
        unreal.SkyAtmosphere,
        unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if actor is None:
        return None
    actor.set_actor_label("Preview_SkyAtmosphere")
    return actor


def actor_summary(actor: unreal.Actor) -> dict[str, str]:
    return {
        "label": actor.get_actor_label(),
        "name": actor.get_name(),
        "class": actor.get_class().get_name(),
    }


if __name__ == "__main__":
    main()
