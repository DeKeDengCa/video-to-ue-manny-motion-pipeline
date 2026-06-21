from __future__ import annotations

import math
import pickle
import importlib.util
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np


SMPL_JOINT_NAMES = [
    "pelvis",
    "left_hip",
    "right_hip",
    "spine1",
    "left_knee",
    "right_knee",
    "spine2",
    "left_ankle",
    "right_ankle",
    "spine3",
    "left_foot",
    "right_foot",
    "neck",
    "left_collar",
    "right_collar",
    "head",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_hand",
    "right_hand",
]


@dataclass(frozen=True)
class Joint:
    name: str
    parent: int
    offset: np.ndarray


@dataclass(frozen=True)
class MotionData:
    rotations: np.ndarray
    translations: np.ndarray
    fps: float

    @property
    def frame_count(self) -> int:
        return int(self.rotations.shape[0])


def load_gvhmr_npz_motion(path: str | Path, *, space: str = "global") -> MotionData:
    source = Path(path)
    data = np.load(source)
    prefix = f"smpl_params_{space}"

    body_pose = np.asarray(data[f"{prefix}/body_pose"], dtype=np.float32)
    global_orient = np.asarray(data[f"{prefix}/global_orient"], dtype=np.float32)
    translations = np.asarray(data[f"{prefix}/transl"], dtype=np.float32)
    fps = float(np.asarray(data["fps"]).reshape(-1)[0])

    if body_pose.ndim != 2 or body_pose.shape[1] % 3 != 0:
        raise ValueError(f"Expected body pose shape (frames, joints*3), got {body_pose.shape}")
    if global_orient.shape != (body_pose.shape[0], 3):
        raise ValueError(
            f"Expected global orient shape ({body_pose.shape[0]}, 3), got {global_orient.shape}"
        )
    if translations.shape != (body_pose.shape[0], 3):
        raise ValueError(
            f"Expected translation shape ({body_pose.shape[0]}, 3), got {translations.shape}"
        )

    body_rotations = body_pose.reshape(body_pose.shape[0], -1, 3)
    rotations = np.concatenate([global_orient[:, None, :], body_rotations], axis=1)
    return MotionData(rotations=rotations, translations=translations, fps=fps)


def load_smpl_skeleton(path: str | Path, *, joint_count: int = 22) -> list[Joint]:
    model_path = Path(path)
    model = _load_body_model(model_path)

    joint_regressor = _as_array(model["J_regressor"])
    template_vertices = _as_array(model["v_template"])
    kintree_table = _as_array(model["kintree_table"]).astype(np.int64)

    joints = np.asarray(joint_regressor.dot(template_vertices), dtype=np.float64)
    parent_by_joint = _parents_from_kintree(kintree_table)

    skeleton: list[Joint] = []
    for index in range(joint_count):
        parent = int(parent_by_joint[index])
        offset = np.zeros(3, dtype=np.float64)
        if parent >= 0:
            offset = joints[index] - joints[parent]
        skeleton.append(
            Joint(
                name=SMPL_JOINT_NAMES[index],
                parent=parent,
                offset=np.asarray(offset, dtype=np.float64),
            )
        )
    return skeleton


def _load_body_model(model_path: Path) -> dict[str, np.ndarray]:
    if model_path.suffix.lower() == ".npz":
        with np.load(model_path, allow_pickle=True) as data:
            return {key: np.asarray(data[key]) for key in data.files}

    if importlib.util.find_spec("chumpy") is None:
        smplx_path = model_path.parent.parent / "smplx" / "SMPLX_NEUTRAL.npz"
        if smplx_path.exists():
            with np.load(smplx_path, allow_pickle=True) as data:
                return {key: np.asarray(data[key]) for key in data.files}

    try:
        with model_path.open("rb") as handle:
            return pickle.load(handle, encoding="latin1")
    except ModuleNotFoundError as exc:
        if exc.name != "chumpy":
            raise
        smplx_path = model_path.parent.parent / "smplx" / "SMPLX_NEUTRAL.npz"
        if not smplx_path.exists():
            raise
        with np.load(smplx_path, allow_pickle=True) as data:
            return {key: np.asarray(data[key]) for key in data.files}


def build_bvh_text(
    skeleton: list[Joint],
    rotations: np.ndarray,
    translations: np.ndarray,
    *,
    fps: float,
    position_scale: float = 1.0,
) -> str:
    _validate_motion_inputs(skeleton, rotations, translations, fps)
    children = _children_by_parent(skeleton)
    lines: list[str] = ["HIERARCHY"]
    _append_joint_hierarchy(
        lines,
        skeleton,
        children,
        joint_index=0,
        indent=0,
        position_scale=position_scale,
        is_root=True,
    )

    lines.append("MOTION")
    lines.append(f"Frames: {rotations.shape[0]}")
    lines.append(f"Frame Time: {1.0 / fps:.6f}")

    traversal = _preorder_joint_indices(children, 0)
    for frame_index in range(rotations.shape[0]):
        channels: list[float] = []
        root_translation = translations[frame_index] * position_scale
        channels.extend(float(value) for value in root_translation)
        for joint_index in traversal:
            channels.extend(axis_angle_to_euler_zxy_degrees(rotations[frame_index, joint_index]))
        lines.append(" ".join(f"{value:.6f}" for value in channels))

    return "\n".join(lines) + "\n"


def axis_angle_to_euler_zxy_degrees(axis_angle: Iterable[float]) -> tuple[float, float, float]:
    matrix = axis_angle_to_matrix(np.asarray(axis_angle, dtype=np.float64))
    return matrix_to_euler_zxy_degrees(matrix)


def axis_angle_to_matrix(axis_angle: np.ndarray) -> np.ndarray:
    theta = float(np.linalg.norm(axis_angle))
    if theta < 1e-12:
        return np.eye(3, dtype=np.float64)

    axis = axis_angle / theta
    x, y, z = axis
    skew = np.array(
        [
            [0.0, -z, y],
            [z, 0.0, -x],
            [-y, x, 0.0],
        ],
        dtype=np.float64,
    )
    return np.eye(3, dtype=np.float64) + math.sin(theta) * skew + (1.0 - math.cos(theta)) * (
        skew @ skew
    )


def matrix_to_euler_zxy_degrees(matrix: np.ndarray) -> tuple[float, float, float]:
    value = float(np.clip(matrix[2, 1], -1.0, 1.0))
    x = math.asin(value)
    cos_x = math.cos(x)

    if abs(cos_x) > 1e-8:
        y = math.atan2(-float(matrix[2, 0]), float(matrix[2, 2]))
        z = math.atan2(-float(matrix[0, 1]), float(matrix[1, 1]))
    else:
        y = 0.0
        z = math.atan2(float(matrix[1, 0]), float(matrix[0, 0]))

    return (math.degrees(z), math.degrees(x), math.degrees(y))


def _as_array(value) -> np.ndarray:
    if hasattr(value, "toarray"):
        value = value.toarray()
    if hasattr(value, "r"):
        value = value.r
    return np.asarray(value)


def _parents_from_kintree(kintree_table: np.ndarray) -> np.ndarray:
    if kintree_table.shape[0] != 2:
        raise ValueError(f"Expected kintree table shape (2, joints), got {kintree_table.shape}")
    parents = np.asarray(kintree_table[0], dtype=np.int64).copy()
    joint_ids = np.asarray(kintree_table[1], dtype=np.int64)
    id_to_index = {int(joint_id): index for index, joint_id in enumerate(joint_ids)}
    parent_indices = np.full_like(parents, fill_value=-1)

    for index, parent_id in enumerate(parents):
        if index == 0 or int(parent_id) not in id_to_index:
            parent_indices[index] = -1
        else:
            parent_indices[index] = id_to_index[int(parent_id)]
    return parent_indices


def _children_by_parent(skeleton: list[Joint]) -> dict[int, list[int]]:
    children: dict[int, list[int]] = {index: [] for index in range(len(skeleton))}
    for index, joint in enumerate(skeleton):
        if joint.parent >= 0:
            children[joint.parent].append(index)
    return children


def _append_joint_hierarchy(
    lines: list[str],
    skeleton: list[Joint],
    children: dict[int, list[int]],
    *,
    joint_index: int,
    indent: int,
    position_scale: float,
    is_root: bool,
) -> None:
    joint = skeleton[joint_index]
    pad = "\t" * indent
    node_type = "ROOT" if is_root else "JOINT"
    lines.append(f"{pad}{node_type} {joint.name}")
    lines.append(f"{pad}{{")

    offset = joint.offset * position_scale
    lines.append(f"{pad}\tOFFSET {offset[0]:.6f} {offset[1]:.6f} {offset[2]:.6f}")
    if is_root:
        lines.append(
            f"{pad}\tCHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation"
        )
    else:
        lines.append(f"{pad}\tCHANNELS 3 Zrotation Xrotation Yrotation")

    child_indices = children[joint_index]
    if child_indices:
        for child_index in child_indices:
            _append_joint_hierarchy(
                lines,
                skeleton,
                children,
                joint_index=child_index,
                indent=indent + 1,
                position_scale=position_scale,
                is_root=False,
            )
    else:
        lines.append(f"{pad}\tEnd Site")
        lines.append(f"{pad}\t{{")
        lines.append(f"{pad}\t\tOFFSET 0.000000 {0.050000 * position_scale:.6f} 0.000000")
        lines.append(f"{pad}\t}}")

    lines.append(f"{pad}}}")


def _preorder_joint_indices(children: dict[int, list[int]], root_index: int) -> list[int]:
    result = [root_index]
    for child_index in children[root_index]:
        result.extend(_preorder_joint_indices(children, child_index))
    return result


def _validate_motion_inputs(
    skeleton: list[Joint],
    rotations: np.ndarray,
    translations: np.ndarray,
    fps: float,
) -> None:
    if not skeleton:
        raise ValueError("Skeleton must contain at least one joint")
    if skeleton[0].parent != -1:
        raise ValueError("Skeleton root must have parent -1")
    rotations = np.asarray(rotations)
    translations = np.asarray(translations)
    if rotations.ndim != 3 or rotations.shape[1] != len(skeleton) or rotations.shape[2] != 3:
        raise ValueError(
            "Expected rotations shape "
            f"(frames, {len(skeleton)}, 3), got {rotations.shape}"
        )
    if translations.shape != (rotations.shape[0], 3):
        raise ValueError(
            f"Expected translations shape ({rotations.shape[0]}, 3), got {translations.shape}"
        )
    if fps <= 0:
        raise ValueError(f"FPS must be positive, got {fps}")
