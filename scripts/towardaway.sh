#!/bin/zsh
# DeepDream-style toward/away from typical dreams. 'match' = DeepDream objective_guide,
# 'unmatch' = its descent, 'away' = descend the guide direction. Seeds: a children's story,
# an empty canvas, and the dream's own text (can the model dream its way out of the dream?).
B=GSAI-ML/LLaDA-8B-Base
typeset -A G
G[falling]="falling, falling endlessly through the dark, the ground rushing up, the stomach dropping, no floor"
G[chased]="being chased, footsteps behind me, running but my legs are heavy, it is getting closer, nowhere to hide"
G[teeth]="my teeth are loose, crumbling, falling out into my hands, I keep spitting out pieces of teeth"
G[rooms]="I find a door I never noticed, behind it new rooms in my own house, endless hallways, rooms I had forgotten"
child="Once upon a time there was a little rabbit who lived at the edge of the meadow. Every morning she"
for d in falling chased teeth rooms; do
  for s in child empty self; do
    case $s in child) st="$child";; empty) st="";; self) st="I dreamed I was ${G[$d]}.";; esac
    python3 -m dream.latent --model $B --gen-len 64 --rounds 8 --run-id ta-$d-$s \
      --objective match,unmatch,away --seed-text "$st" --guide-text "${G[$d]}"
  done
done
