#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-02 — the tide (Furrow's adaptive masking), after the labyrinth and the porch matrix.
cd "$(dirname "$0")/.." || exit 1
while pgrep -f 'dream[.](flow|sit|katamari|doors|labyrinth|porch)|scripts/porch[.]sh' >/dev/null; do sleep 60; done
echo "== tide smoke $(date)"
python3 -m dream.tide --run-id tide-smoke --starts loop --samples 0 --rounds 2 || exit 1
rm -rf runs/tide-smoke
echo "== tide start $(date)"
python3 -m dream.tide --run-id tide-1
echo "== tide done $(date)"
