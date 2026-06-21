from __future__ import annotations

import argparse
from pathlib import Path

import bpy


def main() -> int:
    args = parse_args()
    clear_scene()
    bpy.ops.import_scene.fbx(filepath=str(args.fbx))

    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if len(armatures) != 1:
        raise SystemExit(f"verification failed: expected 1 armature, got {len(armatures)}")
    if len(meshes) < 1:
        raise SystemExit("verification failed: expected at least 1 mesh")

    armature = armatures[0]
    action = armature.animation_data.action if armature.animation_data else None
    if action is None:
        raise SystemExit("verification failed: imported armature has no action")

    frame_start, frame_end = action.frame_range
    if len(armature.data.bones) != args.expected_bones:
        raise SystemExit(
            f"verification failed: expected {args.expected_bones} bones, "
            f"got {len(armature.data.bones)}"
        )
    if abs(frame_start - 1.0) > 1e-4 or abs(frame_end - float(args.expected_frames)) > 1e-4:
        raise SystemExit(
            f"verification failed: expected frame range 1..{args.expected_frames}, "
            f"got {frame_start:g}..{frame_end:g}"
        )

    vertex_count = sum(len(mesh.data.vertices) for mesh in meshes)
    if vertex_count <= 0:
        raise SystemExit("verification failed: imported mesh has no vertices")

    print(f"verified={args.fbx}")
    print(f"armature={armature.name}")
    print(f"meshes={len(meshes)}")
    print(f"bones={len(armature.data.bones)}")
    print(f"vertices={vertex_count}")
    print(f"frame_start={frame_start:g}")
    print(f"frame_end={frame_end:g}")
    print(f"fcurves={len(action.fcurves)}")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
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
