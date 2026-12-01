#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-01 — grid 10: DeepDream proper on LLaDA.
# Change the tokens so a chosen block's activations grow (as image DeepDream changed pixels),
# with the top-64 prior that kept the embed pull in real language. Blocks 8, 16, 24, 30 vs no pull.
cd "$(dirname "$0")/.." || exit 1
common=(--goal scenes --objective amplify --seed-index 0,1,2 --gen-len 64 --gate 0 --guide-every 1
        --renoise 0.5 --rounds 8 --seeds 0 --grad-space embed --embed-topk 64 --lam 8)
python3 -m dream.flow --run-id g10-none --arms none --amp-layer 16 $common
for L in 8 16 24 30; do
  python3 -m dream.flow --run-id g10-L$L --arms amplify --amp-layer $L $common
done
