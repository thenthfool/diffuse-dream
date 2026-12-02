#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-01 — grid 11: DeepDream with z-scored channels, gentler pull.
# Grid 10's raw ||h||^2 was 44-84% three outlier channels; --amp-norm z scores each channel against
# neutral reference text first. λ3 (grids 8-10: λ8 broke text before it moved meaning).
cd "$(dirname "$0")/.." || exit 1
common=(--goal scenes --objective amplify --amp-norm z --seed-index 0,1,2 --gen-len 64 --gate 0 --guide-every 1
        --renoise 0.5 --rounds 8 --seeds 0 --grad-space embed --embed-topk 64 --lam 3)
python3 -m dream.flow --run-id g11-none --arms none --amp-layer 16 $common
for L in 8 16 24 30; do
  python3 -m dream.flow --run-id g11-L$L --arms amplify --amp-layer $L $common
done
