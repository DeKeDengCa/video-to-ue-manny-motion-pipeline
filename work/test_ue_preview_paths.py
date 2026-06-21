import unittest
from pathlib import Path

from ue_preview_paths import (
    ROOT,
    SOURCE_BVH,
    UE_PREVIEW_DIR,
    UE_PROJECT_FILE,
    PREVIEW_FBX,
)


class UePreviewPathTests(unittest.TestCase):
    def test_preview_paths_stay_inside_workspace_outputs(self):
        self.assertTrue((ROOT / "outputs").exists())
        self.assertEqual(SOURCE_BVH.name, "smpl_dance_animation_only.bvh")
        self.assertEqual(PREVIEW_FBX.name, "smpl_dance_preview_mesh_anim.fbx")
        self.assertEqual(UE_PROJECT_FILE.name, "GVHMRPreview.uproject")
        self.assertTrue(str(UE_PREVIEW_DIR).startswith(str(ROOT / "outputs")))
        self.assertTrue(str(PREVIEW_FBX).startswith(str(UE_PREVIEW_DIR)))


if __name__ == "__main__":
    unittest.main()
