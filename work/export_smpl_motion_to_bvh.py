from __future__ import annotations

import argparse
from pathlib import Path

from smpl_motion_exporter import build_bvh_text, load_gvhmr_npz_motion, load_smpl_skeleton


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MOTION = ROOT / "outputs" / "gvhmr_dance_capture" / "smpl_motion_params.npz"
DEFAULT_MODEL = (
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
DEFAULT_OUTPUT = ROOT / "outputs" / "gvhmr_dance_capture" / "smpl_dance_animation_only.bvh"


def main() -> int:
    parser = argparse.ArgumentParser(description="Export GVHMR SMPL motion as animation-only BVH.")
    parser.add_argument("--motion", type=Path, default=DEFAULT_MOTION)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--scale",
        type=float,
        default=100.0,
        help="Position scale for root translation and skeleton offsets. Use 100 for meters to cm.",
    )
    parser.add_argument("--space", choices=["global", "incam"], default="global")
    args = parser.parse_args()

    motion = load_gvhmr_npz_motion(args.motion, space=args.space)
    skeleton = load_smpl_skeleton(args.model, joint_count=motion.rotations.shape[1])
    bvh_text = build_bvh_text(
        skeleton,
        motion.rotations,
        motion.translations,
        fps=motion.fps,
        position_scale=args.scale,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(bvh_text, encoding="utf-8", newline="\n")

    print(f"wrote={args.output}")
    print(f"frames={motion.frame_count}")
    print(f"fps={motion.fps:g}")
    print(f"joints={len(skeleton)}")
    print(f"scale={args.scale:g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
