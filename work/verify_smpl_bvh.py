from __future__ import annotations

import argparse
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BVH = ROOT / "outputs" / "gvhmr_dance_capture" / "smpl_dance_animation_only.bvh"


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify an exported SMPL animation-only BVH file.")
    parser.add_argument("--bvh", type=Path, default=DEFAULT_BVH)
    parser.add_argument("--expected-frames", type=int, default=125)
    parser.add_argument("--expected-fps", type=float, default=25.0)
    parser.add_argument("--expected-joints", type=int, default=22)
    args = parser.parse_args()

    text = args.bvh.read_text(encoding="utf-8")
    require(text.startswith("HIERARCHY\n"), "missing HIERARCHY header")
    require("\nMOTION\n" in text, "missing MOTION section")

    frame_match = re.search(r"^Frames:\s+(\d+)$", text, re.MULTILINE)
    require(frame_match is not None, "missing Frames line")
    frame_count = int(frame_match.group(1))
    require(frame_count == args.expected_frames, f"expected {args.expected_frames} frames, got {frame_count}")

    frame_time_match = re.search(r"^Frame Time:\s+([0-9.]+)$", text, re.MULTILINE)
    require(frame_time_match is not None, "missing Frame Time line")
    frame_time = float(frame_time_match.group(1))
    expected_frame_time = 1.0 / args.expected_fps
    require(
        math.isclose(frame_time, expected_frame_time, abs_tol=1e-6),
        f"expected frame time {expected_frame_time:.6f}, got {frame_time:.6f}",
    )

    root_count = len(re.findall(r"^ROOT\s+", text, re.MULTILINE))
    joint_count = len(re.findall(r"^\s*JOINT\s+", text, re.MULTILINE))
    require(root_count == 1, f"expected 1 root, got {root_count}")
    require(
        root_count + joint_count == args.expected_joints,
        f"expected {args.expected_joints} joints, got {root_count + joint_count}",
    )

    motion_lines = text.split(frame_time_match.group(0), 1)[1].strip().splitlines()
    require(len(motion_lines) == frame_count, f"expected {frame_count} motion lines, got {len(motion_lines)}")

    expected_channels = 6 + (args.expected_joints - 1) * 3
    parsed_lines = [[float(value) for value in line.split()] for line in motion_lines]
    bad_line = next(
        (index for index, values in enumerate(parsed_lines, start=1) if len(values) != expected_channels),
        None,
    )
    require(bad_line is None, f"motion line {bad_line} does not have {expected_channels} channels")

    max_root_translation = max(abs(value) for values in parsed_lines for value in values[:3])
    require(max_root_translation > 0.0, "root translation is all zero")

    print(f"verified={args.bvh}")
    print(f"frames={frame_count}")
    print(f"frame_time={frame_time:.6f}")
    print(f"joints={root_count + joint_count}")
    print(f"channels_per_frame={expected_channels}")
    print(f"max_root_translation={max_root_translation:.6f}")
    return 0


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"verification failed: {message}")


if __name__ == "__main__":
    raise SystemExit(main())
