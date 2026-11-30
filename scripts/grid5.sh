#!/bin/zsh
B=GSAI-ML/LLaDA-8B-Base
K="The kitchen was quiet. My mother was cutting onions at the counter and the radio was"
KG="the deep ocean, salt water, tides, drowned bells, whales singing in the dark"
M="The meeting was scheduled for 9 a.m. in conference room B. The agenda included"
MG="a forest at night, owls, moss, roots, the smell of rain on bark"
F="falling, falling endlessly through the dark, the ground rushing up, the stomach dropping, no floor"
for ov in watch coherence meaning; do
  c=(--model $B --gen-len 64 --rounds 10 --seeds 0,1,2 --overseer $ov --min-same 0.3 --ppl-ratio 2.0)
  python3 -m dream.latent $c --run-id ov-kitchen-$ov --objective guide --seed-text "$K" --guide-text "$KG"
  python3 -m dream.latent $c --run-id ov-meeting-$ov --objective guide --seed-text "$M" --guide-text "$MG"
  python3 -m dream.latent $c --run-id ov-falling-$ov --objective away --seed-text "I dreamed I was $F." --guide-text "$F"
done
