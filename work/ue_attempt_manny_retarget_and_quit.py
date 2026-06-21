import sys
from pathlib import Path

import unreal


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

import ue_attempt_manny_retarget  # noqa: F401


unreal.SystemLibrary.quit_editor()
