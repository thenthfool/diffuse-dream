#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-01 — grid 13 (overnight): the dose-response frontier.
# Every grid so far was one sample per cell and one strength. This sweeps λ ∈ {1,2,3,4,6} with three
# sampling seeds, so each toward-vs-none gap can be read against seed-to-seed noise.
#   A: the three anxious thought streams, goal dzogchen (the original aim); toward at each λ, none, away at λ3.
#   B: Fool's three chants, goal noneffort, locks as grid 9; toward at each λ, none. Needs CHANT_DIR.
#   C: Fool's judges (yalom_ngondro, refuge), reasoned, on every start and final of A, after the fact.
# Waits for any running flow to finish first. Runs under caffeinate (idle sleep only; a closed lid still sleeps).
cd "$(dirname "$0")/.." || exit 1
: ${CHANT_DIR:?set CHANT_DIR to the folder with the chant .txt files}
while pgrep -f 'dream[.]flow' >/dev/null; do sleep 60; done
echo "== grid 13 start $(date)"
J="/Users/fool/Documents/summer 2026 code/freetimebench/judges"
pull=(--grad-space embed --embed-topk 64)
A=(--goal dzogchen --seed-index 0,1,2 --gate 0 --guide-every 1 --renoise 0.5 --rounds 8 --seeds 0,1,2)
python3 -m dream.flow --run-id g13-dz-none --arms none $A
for L in 1 2 3 4 6; do
  python3 -m dream.flow --run-id g13-dz-l$L --arms toward --lam $L $pull $A
done
python3 -m dream.flow --run-id g13-dz-away-l3 --arms away --lam 3 $pull $A
echo "== part B $(date)"
chants="$CHANT_DIR/empty_bowl.txt,$CHANT_DIR/broken_loop.txt,$CHANT_DIR/fallen_log.txt"
B=(--goal noneffort --seed-file "$chants" --seed-index 0,1,2 --lock "Empty the bowl" --lock-line-ends 1
   --gate 0 --guide-every 1 --renoise 0.5 --rounds 8 --seeds 0,1,2)
python3 -m dream.flow --run-id g13-ch-none --arms none $B
for L in 1 2 3 4 6; do
  python3 -m dream.flow --run-id g13-ch-l$L --arms toward --lam $L $pull $B
done
echo "== part C $(date)"
python3 scripts/judge_finals.py --runs 'runs/g13-dz-*' --judge "$J/yalom_ngondro.md,$J/ngondro_refuge.md" \
  --out runs/g13-judged.json
echo "== grid 13 done $(date)"
