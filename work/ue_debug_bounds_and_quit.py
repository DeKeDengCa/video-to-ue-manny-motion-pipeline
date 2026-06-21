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


level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
level_subsystem.load_level(UE_PREVIEW_LEVEL)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

result = {"actors": []}
for actor in actor_subsystem.get_all_level_actors():
    origin, extent = actor.get_actor_bounds(False)
    entry = {
        "label": actor.get_actor_label(),
        "class": actor.get_class().get_name(),
        "location": list(actor.get_actor_location().to_tuple()),
        "bounds_origin": list(origin.to_tuple()),
        "bounds_extent": list(extent.to_tuple()),
    }
    if actor.get_actor_label() == ACTOR_LABEL:
        component = actor.get_editor_property("skeletal_mesh_component")
        entry["mesh"] = (
            component.get_skeletal_mesh_asset().get_path_name()
            if component.get_skeletal_mesh_asset()
            else None
        )
        entry["animation_data"] = str(component.get_editor_property("animation_data"))
    result["actors"].append(entry)

(UE_PREVIEW_DIR / "ue_bounds_debug.json").write_text(
    json.dumps(result, indent=2),
    encoding="utf-8",
)
unreal.SystemLibrary.quit_editor()
