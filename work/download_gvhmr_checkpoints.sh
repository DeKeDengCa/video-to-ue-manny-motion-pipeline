#!/usr/bin/env bash
set -euo pipefail

ROOT="/mnt/c/Users/Deke Deng/Documents/Codex/2026-06-20/superpowers-plugin-superpowers-openai-curated-remote-2"
ENV_PREFIX="/var/tmp/codex_gvhmr/env"
cd "$ROOT"

mkdir -p work/hf_cache

HF_HOME="$ROOT/work/hf_cache" \
work/tools/micromamba/bin/micromamba run -p "$ENV_PREFIX" \
  python work/download_gvhmr_checkpoints.py
