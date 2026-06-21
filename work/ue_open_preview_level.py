from __future__ import annotations

import sys
from pathlib import Path

import unreal


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_preview_paths import UE_PREVIEW_LEVEL


level_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
level_subsystem.load_level(UE_PREVIEW_LEVEL)

camera_location = unreal.Vector(-360.0, -520.0, 260.0)
camera_rotation = unreal.Rotator(0.0, -8.0, 54.0)
for viewport_key in level_subsystem.get_viewport_config_keys():
    level_subsystem.set_level_viewport_camera_info(camera_location, camera_rotation, viewport_key)

print("ue_open_preview_level=ok")
