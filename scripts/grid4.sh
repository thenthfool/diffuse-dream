#!/bin/zsh
B=GSAI-ML/LLaDA-8B-Base
typeset -A G
G[falling]="falling, falling endlessly through the dark, the ground rushing up, the stomach dropping, no floor"
G[chased]="being chased, footsteps behind me, running but my legs are heavy, it is getting closer, nowhere to hide"
G[teeth]="my teeth are loose, crumbling, falling out into my hands, I keep spitting out pieces of teeth"
G[rooms]="I find a door I never noticed, behind it new rooms in my own house, endless hallways, rooms I had forgotten"
child="Once upon a time there was a little rabbit who lived at the edge of the meadow. Every morning she"
for d in falling chased teeth rooms; do
  python3 -m dream.latent --model $B --gen-len 64 --rounds 8 --seeds 1,2,3,4 --run-id g4-$d-child \
    --objective match,none --seed-text "$child" --guide-text "${G[$d]}"
  python3 -m dream.latent --model $B --gen-len 64 --rounds 8 --seeds 1,2,3,4 --run-id g4-$d-self \
    --objective away,none --seed-text "I dreamed I was ${G[$d]}." --guide-text "${G[$d]}"
done
