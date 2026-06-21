from __future__ import annotations

import argparse
import json
from pathlib import Path

import bpy
import mathutils


def main() -> int:
    args = parse_args()
    clear_scene()
    bpy.ops.import_scene.fbx(filepath=str(args.fbx))

    scene = bpy.context.scene
    armatures = [obj for obj in scene.objects if obj.type == "ARMATURE"]
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    if not armatures:
        raise SystemExit("no armature imported")
    if not meshes:
        raise SystemExit("no mesh imported")

    action = armatures[0].animation_data.action if armatures[0].animation_data else None
    frame_start, frame_end = tuple(action.frame_range) if action else (scene.frame_start, scene.frame_end)

    sampled_frames = sorted({int(frame_start), int((frame_start + frame_end) / 2), int(frame_end)})
    result = {
        "fbx": str(args.fbx),
        "armatures": [obj.name for obj in armatures],
        "meshes": [obj.name for obj in meshes],
        "bones": len(armatures[0].data.bones),
        "frame_start": frame_start,
        "frame_end": frame_end,
        "sampled_mesh_bounds": {},
        "sampled_bone_bounds": {},
    }

    for frame in sampled_frames:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        result["sampled_mesh_bounds"][str(frame)] = bounds_for_objects(meshes)
        result["sampled_bone_bounds"][str(frame)] = bounds_for_pose_bones(armatures[0])

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")

    if args.render:
        render_preview(meshes, args.render)

    print(json.dumps(result, indent=2))
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fbx", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--render", type=Path)
    return parser.parse_args(args_after_blender_separator())


def args_after_blender_separator() -> list[str]:
    import sys

    if "--" not in sys.argv:
        return []
    return sys.argv[sys.argv.index("--") + 1 :]


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def bounds_for_objects(objects: list[bpy.types.Object]) -> dict[str, list[float]]:
    corners: list[mathutils.Vector] = []
    for obj in objects:
        corners.extend(obj.matrix_world @ mathutils.Vector(corner) for corner in obj.bound_box)
    return bounds_from_points(corners)


def bounds_for_pose_bones(armature: bpy.types.Object) -> dict[str, list[float]]:
    points: list[mathutils.Vector] = []
    for bone in armature.pose.bones:
        points.append(armature.matrix_world @ bone.head)
        points.append(armature.matrix_world @ bone.tail)
    return bounds_from_points(points)


def bounds_from_points(points: list[mathutils.Vector]) -> dict[str, list[float]]:
    mins = mathutils.Vector((min(point.x for point in points), min(point.y for point in points), min(point.z for point in points)))
    maxs = mathutils.Vector((max(point.x for point in points), max(point.y for point in points), max(point.z for point in points)))
    center = (mins + maxs) * 0.5
    extent = (maxs - mins) * 0.5
    return {
        "min": list(mins),
        "max": list(maxs),
        "center": list(center),
        "extent": list(extent),
    }


def render_preview(meshes: list[bpy.types.Object], output: Path) -> None:
    bpy.ops.object.light_add(type="AREA", location=(-250.0, -300.0, 320.0))
    light = bpy.context.object
    light.name = "Debug_AreaLight"
    light.data.energy = 500.0
    light.data.size = 350.0

    center, extent = scene_bounds_center_extent(meshes)
    distance = max(extent.x, extent.y, extent.z) * 3.0
    camera_location = center + mathutils.Vector((distance, -distance, max(distance * 0.45, 120.0)))
    bpy.ops.object.camera_add(location=camera_location)
    camera = bpy.context.object
    direction = center - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 35
    bpy.context.scene.camera = camera

    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.resolution_x = 1600
    bpy.context.scene.render.resolution_y = 900
    bpy.context.scene.render.filepath = str(output)
    bpy.ops.render.opengl(write_still=True, view_context=False)


def scene_bounds_center_extent(objects: list[bpy.types.Object]) -> tuple[mathutils.Vector, mathutils.Vector]:
    bounds = bounds_for_objects(objects)
    return mathutils.Vector(bounds["center"]), mathutils.Vector(bounds["extent"])


if __name__ == "__main__":
    raise SystemExit(main())
