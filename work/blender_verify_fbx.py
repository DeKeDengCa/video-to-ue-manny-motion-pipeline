from __future__ import annotations

import argparse
from pathlib import Path

import bpy


def main() -> int:
    args = parse_args()
    clear_scene()

    bpy.ops.import_scene.fbx(filepath=str(args.fbx))
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise SystemExit(f"verification failed: expected 1 armature, got {len(armatures)}")

    armature = armatures[0]
    bone_count = len(armature.data.bones)
    if bone_count != args.expected_bones:
        raise SystemExit(
            f"verification failed: expected {args.expected_bones} bones, got {bone_count}"
        )

    action = armature.animation_data.action if armature.animation_data else None
    if action is None:
        raise SystemExit("verification failed: imported armature has no action")

    frame_start, frame_end = action.frame_range
    expected_frame_end = float(args.expected_frames)
    if abs(frame_start - 1.0) > 1e-4 or abs(frame_end - expected_frame_end) > 1e-4:
        raise SystemExit(
            "verification failed: expected frame range "
            f"1..{expected_frame_end:g}, got {frame_start:g}..{frame_end:g}"
        )

    fcurve_count = len(action.fcurves)
    if fcurve_count == 0:
        raise SystemExit("verification failed: action has no fcurves")

    print(f"verified={args.fbx}")
    print(f"armature={armature.name}")
    print(f"bones={bone_count}")
    print(f"frame_start={frame_start:g}")
    print(f"frame_end={frame_end:g}")
    print(f"fcurves={fcurve_count}")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify a Blender-readable animation-only FBX.")
    parser.add_argument("--fbx", type=Path, required=True)
    parser.add_argument("--expected-frames", type=int, default=125)
    parser.add_argument("--expected-bones", type=int, default=22)
    return parser.parse_args(args_after_blender_separator())


def args_after_blender_separator() -> list[str]:
    import sys

    if "--" not in sys.argv:
        return []
    return sys.argv[sys.argv.index("--") + 1 :]


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


if __name__ == "__main__":
    raise SystemExit(main())
