from __future__ import annotations

import math
import argparse
import sys
from pathlib import Path

import bpy
import mathutils


WORK_DIR = Path(__file__).resolve().parent
if str(WORK_DIR) not in sys.path:
    sys.path.insert(0, str(WORK_DIR))

from ue_preview_paths import PREVIEW_FBX, SOURCE_BVH


def main() -> int:
    args = parse_args()
    if not args.bvh.exists():
        raise SystemExit(f"Source BVH does not exist: {args.bvh}")

    clear_scene()
    import_bvh(args.bvh)
    armature = find_single_armature()
    mesh = create_preview_mesh(armature)
    export_preview_fbx(armature, mesh, args.output)

    action = armature.animation_data.action if armature.animation_data else None
    frame_range = tuple(action.frame_range) if action else (None, None)
    print(f"fbx={args.output}")
    print(f"armature={armature.name}")
    print(f"mesh={mesh.name}")
    print(f"bones={len(armature.data.bones)}")
    print(f"vertices={len(mesh.data.vertices)}")
    print(f"faces={len(mesh.data.polygons)}")
    print(f"frame_start={frame_range[0]}")
    print(f"frame_end={frame_range[1]}")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a UE-importable skeletal preview FBX from SMPL BVH.")
    parser.add_argument("--bvh", type=Path, default=SOURCE_BVH)
    parser.add_argument("--output", type=Path, default=PREVIEW_FBX)
    return parser.parse_args(args_after_blender_separator())


def args_after_blender_separator() -> list[str]:
    if "--" not in sys.argv:
        return []
    return sys.argv[sys.argv.index("--") + 1 :]


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def import_bvh(path: Path) -> None:
    bpy.ops.import_anim.bvh(
        filepath=str(path),
        target="ARMATURE",
        global_scale=1.0,
        frame_start=1,
        use_fps_scale=False,
        update_scene_fps=True,
        update_scene_duration=True,
        axis_forward="-Z",
        axis_up="Y",
    )


def find_single_armature() -> bpy.types.Object:
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise SystemExit(f"Expected one armature, got {len(armatures)}")
    armature = armatures[0]
    armature.name = "SK_SMPL_DancePreview_Rig"
    armature.data.name = "SK_SMPL_DancePreview_Skeleton"
    return armature


def create_preview_mesh(armature: bpy.types.Object) -> bpy.types.Object:
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    vertex_weights: list[tuple[str, list[int]]] = []

    for bone in armature.data.bones:
        start = bone.head_local.copy()
        end = bone.tail_local.copy()
        length = (end - start).length
        if length < 0.001:
            continue

        radius = max(1.4, min(4.0, length * 0.055))
        start_index = len(vertices)
        segment_vertices, segment_faces = make_cylinder_segment(start, end, radius, sides=8)
        vertices.extend(tuple(vertex) for vertex in segment_vertices)
        faces.extend(tuple(index + start_index for index in face) for face in segment_faces)
        vertex_weights.append((bone.name, list(range(start_index, start_index + len(segment_vertices)))))

    mesh_data = bpy.data.meshes.new("SMPL_DancePreview_Body")
    mesh_data.from_pydata(vertices, [], faces)
    mesh_data.update()

    mesh_obj = bpy.data.objects.new("SK_SMPL_DancePreview_Mesh", mesh_data)
    bpy.context.collection.objects.link(mesh_obj)

    for bone_name, indices in vertex_weights:
        group = mesh_obj.vertex_groups.new(name=bone_name)
        group.add(indices, 1.0, "ADD")

    modifier = mesh_obj.modifiers.new("SMPLPreviewArmature", "ARMATURE")
    modifier.object = armature
    mesh_obj.parent = armature

    material = bpy.data.materials.new("MI_SMPL_DancePreview")
    material.diffuse_color = (0.18, 0.52, 0.92, 1.0)
    mesh_obj.data.materials.append(material)
    return mesh_obj


def make_cylinder_segment(
    start: mathutils.Vector,
    end: mathutils.Vector,
    radius: float,
    *,
    sides: int,
) -> tuple[list[mathutils.Vector], list[tuple[int, ...]]]:
    axis = end - start
    length = axis.length
    direction = axis.normalized()
    basis_a = direction.cross(mathutils.Vector((0.0, 0.0, 1.0)))
    if basis_a.length < 0.001:
        basis_a = direction.cross(mathutils.Vector((0.0, 1.0, 0.0)))
    basis_a.normalize()
    basis_b = direction.cross(basis_a).normalized()

    verts: list[mathutils.Vector] = []
    for center in (start, end):
        for side in range(sides):
            angle = 2.0 * math.pi * side / sides
            offset = math.cos(angle) * basis_a * radius + math.sin(angle) * basis_b * radius
            verts.append(center + offset)

    faces: list[tuple[int, ...]] = []
    for side in range(sides):
        next_side = (side + 1) % sides
        faces.append((side, next_side, sides + next_side, sides + side))
    faces.append(tuple(range(sides - 1, -1, -1)))
    faces.append(tuple(range(sides, sides * 2)))
    return verts, faces


def export_preview_fbx(
    armature: bpy.types.Object,
    mesh: bpy.types.Object,
    output: Path,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    armature.select_set(True)
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = armature
    bpy.ops.export_scene.fbx(
        filepath=str(output),
        use_selection=True,
        global_scale=1.0,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True,
        bake_anim_simplify_factor=0.0,
        primary_bone_axis="Y",
        secondary_bone_axis="X",
        armature_nodetype="NULL",
        mesh_smooth_type="FACE",
    )


if __name__ == "__main__":
    raise SystemExit(main())
