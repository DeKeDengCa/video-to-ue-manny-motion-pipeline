from __future__ import annotations

import os
import shutil
from pathlib import Path

from huggingface_hub import hf_hub_download


ROOT = Path("/mnt/c/Users/Deke Deng/Documents/Codex/2026-06-20/superpowers-plugin-superpowers-openai-curated-remote-2")
REPO = ROOT / "work/repos/GVHMR"

FILES = [
    ("camenduru/SMPLer-X", "SMPL_NEUTRAL.pkl", "inputs/checkpoints/body_models/smpl/SMPL_NEUTRAL.pkl"),
    ("camenduru/SMPLer-X", "SMPLX_NEUTRAL.npz", "inputs/checkpoints/body_models/smplx/SMPLX_NEUTRAL.npz"),
    ("camenduru/GVHMR", "gvhmr/gvhmr_siga24_release.ckpt", "inputs/checkpoints/gvhmr/gvhmr_siga24_release.ckpt"),
    ("camenduru/GVHMR", "hmr2/epoch=10-step=25000.ckpt", "inputs/checkpoints/hmr2/epoch=10-step=25000.ckpt"),
    ("camenduru/GVHMR", "vitpose/vitpose-h-multi-coco.pth", "inputs/checkpoints/vitpose/vitpose-h-multi-coco.pth"),
    ("camenduru/GVHMR", "yolo/yolov8x.pt", "inputs/checkpoints/yolo/yolov8x.pt"),
]


def main() -> None:
    os.environ.setdefault("HF_HOME", str(ROOT / "work/hf_cache"))
    for repo_id, filename, destination in FILES:
        dst = REPO / destination
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() and dst.stat().st_size > 0:
            print(f"skip {destination} ({dst.stat().st_size} bytes)")
            continue

        print(f"download {repo_id}:{filename}")
        src = Path(hf_hub_download(repo_id=repo_id, filename=filename, repo_type="model"))
        shutil.copy2(src, dst)
        print(f"wrote {destination} ({dst.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
