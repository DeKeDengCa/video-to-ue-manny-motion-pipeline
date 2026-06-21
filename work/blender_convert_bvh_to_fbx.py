from __future__ import annotations

import argparse
from pathlib import Path

import bpy


def main() -> int:
    args = parse_args()
    clear_scene()

    bpy.ops.import_anim.bvh(
        filepath=str(args.bvh),
        target="ARMATURE",
        global_scale=1.0,
        frame_start=1,
        use_fps_scale=False,
        update_scene_fps=True,
        update_scene_duration=True,
        axis_forward="-Z",
        axis_up="Y",
    )

    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise SystemExit(f"Expected exactly one imported armature, got {len(armatures)}")
    armature = armatures[0]
    armature.select_set(True)
    bpy.context.view_layer.objects.active = armature

    args.fbx.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=str(args.fbx),
        use_selection=True,
        object_types={"ARMATURE"},
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True,
        bake_anim_simplify_factor=0.0,
        primary_bone_axis="Y",
        secondary_bone_axis="X",
        armature_nodetype="NULL",
    )

    action = armature.animation_data.action if armature.animation_data else None
    frame_range = tuple(action.frame_range) if action else (None, None)
    print(f"fbx={args.fbx}")
    print(f"armature={armature.name}")
    print(f"bones={len(armature.data.bones)}")
    print(f"frame_start={frame_range[0]}")
    print(f"frame_end={frame_range[1]}")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert BVH animation-only motion to FBX.")
    parser.add_argument("--bvh", type=Path, required=True)
    parser.add_argument("--fbx", type=Path, required=True)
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
