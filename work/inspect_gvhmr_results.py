from pathlib import Path

import torch


ROOT = Path("/mnt/c/Users/Deke Deng/Documents/Codex/2026-06-20/superpowers-plugin-superpowers-openai-curated-remote-2")
path = ROOT / "outputs/gvhmr_dance_capture/hmr4d_results.pt"
data = torch.load(path, map_location="cpu")

print(f"file={path}")
print(f"top_keys={sorted(data.keys())}")
for key, value in data.items():
    if isinstance(value, torch.Tensor):
        print(f"{key}: tensor shape={tuple(value.shape)} dtype={value.dtype}")
    elif isinstance(value, dict):
        print(f"{key}: dict keys={sorted(value.keys())}")
        for sub_key, sub_value in value.items():
            if isinstance(sub_value, torch.Tensor):
                print(f"  {sub_key}: tensor shape={tuple(sub_value.shape)} dtype={sub_value.dtype}")
    else:
        print(f"{key}: {type(value).__name__}")
