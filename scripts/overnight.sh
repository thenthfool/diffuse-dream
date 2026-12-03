#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-02 — the porch matrix, then the tide, one after the other (no process waits:
# a wait loop on pgrep can match its own parent's command line).
cd "$(dirname "$0")/.." || exit 1
echo "== porch smoke $(date)"
python3 -m dream.porch --run-id porch-smoke --seeds falling --samples 0 --rounds 2 || exit 1
rm -rf runs/porch-smoke
echo "== porch start $(date)"
python3 -m dream.porch --run-id porch-1 ${=PORCH_ARGS}
echo "== porch done $(date)"
echo "== tide smoke $(date)"
python3 -m dream.tide --run-id tide-smoke --starts loop --samples 0 --rounds 2 || exit 1
rm -rf runs/tide-smoke
echo "== tide start $(date)"
python3 -m dream.tide --run-id tide-1
echo "== tide done $(date)"
