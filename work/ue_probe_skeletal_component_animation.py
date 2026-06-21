from __future__ import annotations

import json
import sys
from pathlib import Path

import unreal


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_import_preview import ACTOR_LABEL
from ue_preview_paths import UE_PREVIEW_DIR, UE_PREVIEW_LEVEL


def main() -> None:
    level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    level_subsystem.load_level(UE_PREVIEW_LEVEL)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = next(
        actor
        for actor in actor_subsystem.get_all_level_actors()
        if actor.get_actor_label() == ACTOR_LABEL
    )
    component = actor.get_editor_property("skeletal_mesh_component")
    names = sorted(name for name in dir(component) if "anim" in name.lower())
    properties = {}
    for name in names:
        try:
            value = component.get_editor_property(name)
        except Exception as exc:
            properties[name] = {"kind": "method_or_unreadable", "error": str(exc)}
        else:
            properties[name] = {"kind": "property", "value": str(value)}

    result = {
        "component_class": component.get_class().get_name(),
        "animation_mode": str(component.get_editor_property("animation_mode")),
        "animation_data": str(component.get_editor_property("animation_data")),
        "anim_names": names,
        "anim_properties": properties,
    }
    (UE_PREVIEW_DIR / "ue_skeletal_component_animation_probe.json").write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
