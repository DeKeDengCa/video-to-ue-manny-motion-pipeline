import sys
from pathlib import Path

import unreal

WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_import_preview import main


main()
unreal.SystemLibrary.quit_editor()
