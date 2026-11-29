#!/bin/bash
# Usage: bash runpod/grid.sh RUN_ID [extra args, e.g. --model GSAI-ML/LLaDA-8B-Base --frame bos]
set -euo pipefail
source /workspace/dream_venv/bin/activate
export HF_HOME=/workspace/hf
cd "$(dirname "$0")/.." && mkdir -p runs
python3 -m dream.llada --run-id "$1" --frame chat --alphas 0,0.5,2 --directions feature,random \
  --seeds 0,1,2,3,4,5,6,7,8,9 --gen-len 64 --steps 64 "${@:2}" 2>&1 | tee "runs/$1.log"
