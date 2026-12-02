#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-02 — grid 14: a goal that cancels topic.
# Grid 13: at its usable strength (λ2) a pull toward a point of calm exemplars lowered the goal loss while the
# finals left the worry (0/9 met it plainly in a blind reading, vs 4/9 with no guidance). Grid 14 uses paired
# exemplars (goals/plainly.json: the same worry written grasping and at rest) and compares, at λ2:
#   none      no pull
#   toward    the point: mean of the rest exemplars (topics: a car, a cat, taxes, a landlord, ...)
#   contrast  the direction: unit(mean rest − mean grasping), topic cancels within pairs
#   anchor    the dzogchen-style point pull held to the start's own vector (μ1), here with the plainly point
# First, scripts/contrast_check.py checks the direction on held-out pairs and projects grid 13's finals.
# Waits for anything else on the GPU. Optional: MARKS and KEY (blind reading files from grid 13).
cd "$(dirname "$0")/.." || exit 1
while pgrep -f 'dream[.]flow|dream[.]sit|dream[.]katamari|katamari_day[s]|longsi[t]|overnight1[3]' >/dev/null; do sleep 60; done
echo "== grid 14 start $(date)"
MK=(); [[ -n $MARKS && -n $KEY ]] && MK=(--marks "$MARKS" --key "$KEY")
python3 scripts/contrast_check.py --goal plainly $MK --out runs/contrast-check.json
A=(--goal plainly --seed-index 0,1,2 --gate 0 --guide-every 1 --renoise 0.5 --rounds 8 --seeds 0,1,2
   --grad-space embed --embed-topk 64 --lam 2)
for arm in none toward contrast anchor; do
  python3 -m dream.flow --run-id g14-$arm --arms $arm $A
done
echo "== grid 14 done $(date)"
