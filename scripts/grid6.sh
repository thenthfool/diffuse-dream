#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-11-30 — grid 6: flow a thought stream toward Dzogchen (dream/flow.py)
cd "$(dirname "$0")/.." || exit 1
for si in 0 1 2; do
  python3 -m dream.flow --run-id flow-dz-gate --seed-index $si --arms toward,away,none --gate 1 --lam 4 --rounds 8 --seeds 0,1,2
  python3 -m dream.flow --run-id flow-dz-open --seed-index $si --arms toward --gate 0 --lam 4 --rounds 8 --seeds 0,1,2
done
