import re
import unittest
from pathlib import Path

import numpy as np

from smpl_motion_exporter import (
    Joint,
    build_bvh_text,
    load_gvhmr_npz_motion,
    load_smpl_skeleton,
)


ROOT = Path(__file__).resolve().parents[1]
MOTION_NPZ = ROOT / "outputs" / "gvhmr_dance_capture" / "smpl_motion_params.npz"
SMPL_MODEL = (
    ROOT
    / "work"
    / "repos"
    / "GVHMR"
    / "inputs"
    / "checkpoints"
    / "body_models"
    / "smpl"
    / "SMPL_NEUTRAL.pkl"
)


class SmplMotionExporterTests(unittest.TestCase):
    def test_build_bvh_text_writes_hierarchy_and_motion_frames(self):
        skeleton = [
            Joint(name="pelvis", parent=-1, offset=np.array([0.0, 0.0, 0.0])),
            Joint(name="spine1", parent=0, offset=np.array([0.0, 10.0, 0.0])),
        ]
        rotations = np.zeros((2, 2, 3), dtype=np.float32)
        translations = np.array(
            [[0.0, 0.0, 0.0], [1.25, 2.5, 3.75]],
            dtype=np.float32,
        )

        bvh = build_bvh_text(skeleton, rotations, translations, fps=25.0)

        self.assertIn("HIERARCHY", bvh)
        self.assertIn("ROOT pelvis", bvh)
        self.assertIn("JOINT spine1", bvh)
        self.assertIn("MOTION", bvh)
        self.assertIn("Frames: 2", bvh)
        self.assertIn("Frame Time: 0.040000", bvh)
        motion_lines = bvh.split("Frame Time: 0.040000", 1)[1].strip().splitlines()
        self.assertEqual(len(motion_lines), 2)
        self.assertRegex(motion_lines[1], r"^1\.250000 2\.500000 3\.750000 ")

    def test_load_gvhmr_npz_motion_reads_real_capture_shapes(self):
        motion = load_gvhmr_npz_motion(MOTION_NPZ)

        self.assertEqual(motion.frame_count, 125)
        self.assertEqual(motion.fps, 25.0)
        self.assertEqual(motion.rotations.shape, (125, 22, 3))
        self.assertEqual(motion.translations.shape, (125, 3))
        self.assertGreater(float(np.abs(motion.translations).max()), 0.0)

    def test_load_smpl_skeleton_uses_kinematic_tree(self):
        skeleton = load_smpl_skeleton(SMPL_MODEL, joint_count=22)

        self.assertEqual(len(skeleton), 22)
        self.assertEqual(skeleton[0].name, "pelvis")
        self.assertEqual(skeleton[0].parent, -1)
        self.assertEqual(skeleton[1].name, "left_hip")
        self.assertEqual(skeleton[1].parent, 0)
        self.assertTrue(np.isfinite(np.stack([joint.offset for joint in skeleton])).all())

    def test_real_capture_bvh_has_expected_frame_count_and_channels(self):
        motion = load_gvhmr_npz_motion(MOTION_NPZ)
        skeleton = load_smpl_skeleton(SMPL_MODEL, joint_count=22)

        bvh = build_bvh_text(skeleton, motion.rotations, motion.translations, fps=motion.fps)

        self.assertIn("Frames: 125", bvh)
        self.assertIn("Frame Time: 0.040000", bvh)
        self.assertEqual(len(re.findall(r"CHANNELS 3 Zrotation Xrotation Yrotation", bvh)), 21)
        self.assertEqual(len(re.findall(r"CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation", bvh)), 1)


if __name__ == "__main__":
    unittest.main()
