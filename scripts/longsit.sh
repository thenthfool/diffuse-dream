#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-01 — the long sit: one dream, no pull, up to 1,000 rounds,
# from four seeds (kitchen, falling, lying awake, empty). Waits for grid 13's overnight script to finish.
# Runs under caffeinate when launched that way (idle sleep only; a closed lid still sleeps).
cd "$(dirname "$0")/.." || exit 1
while pgrep -f 'overnight1[3]' >/dev/null; do sleep 60; done
echo "== long sit start $(date)"
python3 -m dream.sit --run-id longsit-1 --rounds 1000 --renoise 0.25 --still 50
echo "== long sit done $(date)"
