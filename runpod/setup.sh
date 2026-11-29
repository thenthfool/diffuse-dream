#!/bin/bash
# Fresh-pod setup: venv on the volume, temp and HF cache on the volume (root disk is small).
set -euo pipefail
cd /workspace
python3 -m venv dream_venv && source dream_venv/bin/activate
export TMPDIR=/workspace/tmp HF_HOME=/workspace/hf && mkdir -p "$TMPDIR" "$HF_HOME"
pip install --no-cache-dir torch transformers accelerate
python3 -c "import torch; print('cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"
