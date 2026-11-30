#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-11-30 — grid 7: how strong must the pull be to move the stance?
# Ungated (judges score only), gradient refreshed every step, 50% re-masked per round.
cd "$(dirname "$0")/.." || exit 1
J="/Users/fool/Documents/summer 2026 code/freetimebench/judges"
common=(--goal dzogchen --seed-index 0,1 --gate 0 --guide-every 1 --renoise 0.5 --rounds 8 --seeds 0
        --judge "$J/yalom_ngondro.md,$J/ngondro_refuge.md")
python3 -m dream.flow --run-id g7-none --arms none $common
for lam in 8 16 32; do
  python3 -m dream.flow --run-id g7-lam$lam --arms toward --lam $lam $common
done
