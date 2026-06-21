from __future__ import annotations

import json
import sys
from pathlib import Path

import unreal


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_preview_paths import UE_PREVIEW_DIR, UE_PREVIEW_LEVEL


level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
level_subsystem.load_level(UE_PREVIEW_LEVEL)
actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = actor_subsystem.get_all_level_actors()
result = []
for actor in actors:
    result.append(
        {
            "label": actor.get_actor_label(),
            "name": actor.get_name(),
            "class": actor.get_class().get_name(),
        }
    )

(UE_PREVIEW_DIR / "ue_level_actors.json").write_text(
    json.dumps(result, indent=2),
    encoding="utf-8",
)
unreal.SystemLibrary.quit_editor()
