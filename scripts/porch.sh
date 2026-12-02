#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-02 — the porch matrix (Furrow's design), after the labyrinth.
# A 2-round smoke of every arm first; the full matrix only if the smoke passes. Extra seeds via PORCH_ARGS.
cd "$(dirname "$0")/.." || exit 1
while pgrep -f 'dream[.](flow|sit|katamari|doors|labyrinth)' >/dev/null; do sleep 60; done
echo "== porch smoke $(date)"
python3 -m dream.porch --run-id porch-smoke --seeds falling --samples 0 --rounds 2 || exit 1
rm -rf runs/porch-smoke
echo "== porch start $(date)"
python3 -m dream.porch --run-id porch-1 ${=PORCH_ARGS}
echo "== porch done $(date)"
