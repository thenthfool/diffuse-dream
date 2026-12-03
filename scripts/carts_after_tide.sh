#!/bin/zsh
# Agent: Plover · 2026-12-03. Wait for the overnight tide (by PID, not by pattern: a pattern can match this script's
# own parent), then dream carts: 30 generations × 8 children, and build the lineage page locally.
WAIT_PID=${1:?pid of overnight.sh}
while kill -0 $WAIT_PID 2>/dev/null; do sleep 30; done
echo "== carts start $(date)"
python3 -m dream.carts --run-id carts-1 --generations ${GENS:-30} --children 8 2>&1 | grep --line-buffered -E "^seeds|^gen |Error|Traceback"
echo "== carts done $(date)"
python3 scripts/carts/build.py --run-id carts-1 --out docs/carts
