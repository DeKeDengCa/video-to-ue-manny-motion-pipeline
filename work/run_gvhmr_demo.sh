#!/usr/bin/env bash
set -euo pipefail

ROOT="/mnt/c/Users/Deke Deng/Documents/Codex/2026-06-20/superpowers-plugin-superpowers-openai-curated-remote-2"
ENV_PREFIX="/var/tmp/codex_gvhmr/env"
REPO="$ROOT/work/repos/GVHMR"

cd "$REPO"
mkdir -p inputs/demo
cp "$ROOT/work/assets/pexels_woman_dancing_5s_720w.mp4" \
  "$REPO/inputs/demo/pexels_woman_dancing_5s_720w.mp4"

"$ROOT/work/tools/micromamba/bin/micromamba" run -p "$ENV_PREFIX" \
  python tools/demo/demo.py \
    --video=inputs/demo/pexels_woman_dancing_5s_720w.mp4 \
    --output_root=outputs/pexels_dance_5s_gvhmr \
    --static_cam
