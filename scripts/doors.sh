#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-02 — the katamari dreamer walks through doors (dream/doors.py).
#   scripts/doors.sh NAME WORLDS_DIR DAYS   (extra flags in DOORS_ARGS)
# Waits for anything else on the GPU. Worlds and the ball stay local.
cd "$(dirname "$0")/.." || exit 1
while pgrep -f 'dream[.]flow|dream[.]sit|dream[.]katamari|contrast_check|grid1[4]|katamari_day[s]' >/dev/null; do sleep 60; done
echo "== doors $1 start $(date)"
python3 -m dream.doors --name "$1" --worlds "$2" --days "${3:-6}" ${=DOORS_ARGS}
echo "== doors $1 done $(date)"
