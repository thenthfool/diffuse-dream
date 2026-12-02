#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-02 — run a katamari dreamer through several days, one day file each,
# after any running grid, long sit or flow has finished.
#   scripts/katamari_days.sh NAME day1.txt day2.txt ...   (extra flags via KATAMARI_ARGS)
cd "$(dirname "$0")/.." || exit 1
name=$1; shift
for pat in 'overnight1[3]' 'longsi[t]' 'dream[.]flow' 'dream[.]sit'; do
  while pgrep -f "$pat" >/dev/null; do sleep 60; done
done
for f in "$@"; do
  echo "== $name: $(basename $f) $(date)"
  python3 -m dream.katamari --name "$name" --day-file "$f" ${=KATAMARI_ARGS}
done
echo "== $name done $(date)"
