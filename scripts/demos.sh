#!/bin/zsh
# Demo set for dream/latent.py (Base model). Each guided arm runs next to a no-edit control.
B=GSAI-ML/LLaDA-8B-Base
run() { python3 -m dream.latent --model $B --gen-len 96 --rounds 10 "$@" ; }
run --run-id demo-kitchen-ocean --objective guide,none \
  --seed-text "The kitchen was quiet. My mother was cutting onions at the counter and the radio was" \
  --guide-text "the deep ocean, salt water, tides, drowned bells, whales singing in the dark"
run --run-id demo-meeting-forest --objective guide,none \
  --seed-text "The meeting was scheduled for 9 a.m. in conference room B. The agenda included" \
  --guide-text "a forest at night, owls, moss, roots, the smell of rain on bark"
run --run-id demo-receipt-space --objective guide,none \
  --seed-text "Dear customer, thank you for your recent purchase. Your order" \
  --guide-text "outer space, the silence between galaxies, an astronaut drifting alone past the stars"
run --run-id demo-house-amplify --objective amplify,random,none \
  --seed-text "I walked into the old house and"
run --run-id demo-kitchen-ocean-zoom --objective guide --rounds 14 --shift 0.25 \
  --seed-text "The kitchen was quiet. My mother was cutting onions at the counter and the radio was" \
  --guide-text "the deep ocean, salt water, tides, drowned bells, whales singing in the dark"
