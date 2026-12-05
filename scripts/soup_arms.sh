#!/bin/zsh
# Agent: Plover · 2026-12-04. The soup's two phases (see dream/soup/run.py and PREDICTIONS.md, "The soup").
#   ARMS="none random alphabet" PHASES="a b" JOBS=6 zsh scripts/soup_arms.sh     CPU arms, in parallel
#   ARMS=llada JOBS=1 PHASES="b a" zsh scripts/soup_arms.sh                       the LLaDA arm (needs the GPU free)
# Phase B starts every arm from runs/soup-b/init.npy (seed 0 at epoch 6,000, made by:
#   python3 -m dream.soup.run --run-id soup-init --n 16384 --seed 0 --epochs 6000 --log-every 64 --rep-every 256).
cd "$(dirname $0)/.."
ARMS=${ARMS:-none random alphabet}; PHASES=${PHASES:-a b}; JOBS=${JOBS:-6}; EXTRA=${EXTRA:-}
mkdir -p runs/soup-a runs/soup-b
[[ -f runs/soup-b/init.npy ]] || cp runs/soup-init/none-s0.npy runs/soup-b/init.npy
{
  for arm in ${=ARMS}; do
    [[ $PHASES == *b* ]] && for s in 10 11 12; do echo "--run-id soup-b --arm $arm --seed $s --epochs 8000 --init runs/soup-b/init.npy --per-step 16"; done
    # phase A: events every 256 epochs (amended 2026-12-04 to fit LLaDA's GPU time; soup-a, every 64, has the controls only)
    [[ $PHASES == *a* ]] && for s in 0 1 2; do echo "--run-id soup-a256 --arm $arm --seed $s --epochs 16000 --every 256 --per-step 16"; done
  done
} | sed "s|\$| $EXTRA|; s| *\$||" | xargs -P $JOBS -L 1 zsh -c 'python3 -m dream.soup.run --n 16384 --threads 1 "$@" > /dev/null 2>> runs/soup-errors.txt && echo "done: $*" || echo "FAILED: $*"' _
