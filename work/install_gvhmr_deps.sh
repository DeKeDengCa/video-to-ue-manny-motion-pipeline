#!/usr/bin/env bash
set -euo pipefail

ROOT="/mnt/c/Users/Deke Deng/Documents/Codex/2026-06-20/superpowers-plugin-superpowers-openai-curated-remote-2"
ENV_PREFIX="/var/tmp/codex_gvhmr/env"
cd "$ROOT"

mkdir -p work/pip_cache work/tmp

PIP_CACHE_DIR="$ROOT/work/pip_cache" \
TMPDIR="$ROOT/work/tmp" \
work/tools/micromamba/bin/micromamba run -p "$ENV_PREFIX" \
  python -m pip install --progress-bar off --no-build-isolation --root-user-action ignore \
  -r work/repos/GVHMR/requirements.txt
