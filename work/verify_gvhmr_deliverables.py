from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "outputs" / "gvhmr_dance_capture"


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify collected GVHMR video and SMPL deliverables.")
    parser.add_argument("--dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--expected-frames", type=int, default=None)
    args = parser.parse_args()

    for name in [
        "0_input_video.mp4",
        "1_incam_overlay.mp4",
        "2_global_motion.mp4",
        "3_incam_global_compare.mp4",
    ]:
        path = args.dir / name
        require(path.exists() and path.stat().st_size > 0, f"missing or empty: {name}")
        describe_video(path)

    pt = args.dir / "hmr4d_results.pt"
    require(pt.exists() and pt.stat().st_size > 0, "missing or empty: hmr4d_results.pt")
    print(f"data hmr4d_results.pt: bytes={pt.stat().st_size}")

    npz_path = args.dir / "smpl_motion_params.npz"
    require(npz_path.exists() and npz_path.stat().st_size > 0, "missing or empty: smpl_motion_params.npz")
    npz = np.load(npz_path)
    required_keys = {
        "smpl_params_global/body_pose": 2,
        "smpl_params_global/global_orient": 2,
        "smpl_params_global/transl": 2,
        "smpl_params_incam/body_pose": 2,
        "K_fullimg": 3,
        "fps": 1,
        "frame_count": 1,
    }
    for key, ndim in required_keys.items():
        require(key in npz.files, f"missing npz key: {key}")
        require(npz[key].ndim == ndim, f"{key} ndim={npz[key].ndim}, expected={ndim}")

    frame_count = int(np.asarray(npz["frame_count"]).reshape(-1)[0])
    if args.expected_frames is not None:
        require(frame_count == args.expected_frames, f"expected {args.expected_frames} frames, got {frame_count}")
    for key in [
        "smpl_params_global/body_pose",
        "smpl_params_global/global_orient",
        "smpl_params_global/transl",
        "smpl_params_incam/body_pose",
        "K_fullimg",
    ]:
        require(npz[key].shape[0] == frame_count, f"{key} frame count mismatch: {npz[key].shape[0]} != {frame_count}")
        print(f"npz {key}: shape={npz[key].shape}")
    print(f"npz fps={float(np.asarray(npz['fps']).reshape(-1)[0]):g}")
    print(f"npz frame_count={frame_count}")
    print(f"npz smpl_motion_params.npz: bytes={npz_path.stat().st_size}")
    print("verification=passed")
    return 0


def describe_video(path: Path) -> None:
    try:
        import imageio.v3 as iio
    except ModuleNotFoundError:
        print(f"video {path.name}: bytes={path.stat().st_size} metadata=not_checked")
        return

    props = iio.improps(path, plugin="pyav")
    frames, height, width, channels = props.shape
    require(frames > 0 and width > 0 and height > 0 and channels == 3, f"invalid video shape: {path.name}")
    print(f"video {path.name}: frames={frames} size={width}x{height} bytes={path.stat().st_size}")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"verification failed: {message}")


if __name__ == "__main__":
    raise SystemExit(main())
