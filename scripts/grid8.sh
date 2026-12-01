#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-01 — grid 8: does a top-k-limited embed pull move the stance, toward vs away?
# Embedding-space guidance limited to each position's top-64 tokens, lambda 8, ungated (judges score only).
cd "$(dirname "$0")/.." || exit 1
J="/Users/fool/Documents/summer 2026 code/freetimebench/judges"
common=(--goal dzogchen --seed-index 0,1,2 --gate 0 --guide-every 1 --renoise 0.5 --rounds 8 --seeds 0
        --judge "$J/yalom_ngondro.md,$J/ngondro_refuge.md")
python3 -m dream.flow --run-id g8-none --arms none $common
for arm in toward away; do
  python3 -m dream.flow --run-id g8-$arm --arms $arm --lam 8 --grad-space embed --embed-topk 64 $common
done
