from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "outputs" / "gvhmr_dance_capture" / "hmr4d_results.pt"
DEFAULT_TARGET = ROOT / "outputs" / "gvhmr_dance_capture" / "smpl_motion_params.npz"


def main() -> int:
    parser = argparse.ArgumentParser(description="Export GVHMR hmr4d_results.pt to compact SMPL NPZ.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_TARGET)
    parser.add_argument(
        "--fps",
        type=float,
        default=25.0,
        help="FPS to write when the GVHMR result does not contain an explicit fps field.",
    )
    args = parser.parse_args()

    if not args.source.exists():
        raise SystemExit(f"source does not exist: {args.source}")

    data = torch.load(args.source, map_location="cpu")

    payload = {}
    for space_key in ["smpl_params_global", "smpl_params_incam"]:
        if space_key not in data:
            raise SystemExit(f"missing GVHMR key: {space_key}")
        for key, value in data[space_key].items():
            payload[f"{space_key}/{key}"] = value.detach().cpu().numpy()
    if "K_fullimg" not in data:
        raise SystemExit("missing GVHMR key: K_fullimg")

    payload["K_fullimg"] = data["K_fullimg"].detach().cpu().numpy()
    payload["fps"] = np.array([float(data.get("fps", args.fps))], dtype=np.float32)
    payload["frame_count"] = np.array([data["K_fullimg"].shape[0]], dtype=np.int32)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.output, **payload)
    print(f"wrote={args.output}")
    for key, value in payload.items():
        print(f"{key}: shape={value.shape} dtype={value.dtype}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
