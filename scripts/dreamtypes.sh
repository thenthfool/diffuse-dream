#!/bin/zsh
# Typical dreams (Nielsen et al.'s Typical Dreams Questionnaire themes) x diverse seeds.
# Guides are written by hand (Plover, 2026-11-29); each is encoded by the model itself.
B=GSAI-ML/LLaDA-8B-Base
typeset -A G
G[falling]="falling, falling endlessly through the dark, the ground rushing up, the stomach dropping, no floor"
G[chased]="being chased, footsteps behind me, running but my legs are heavy, it is getting closer, nowhere to hide"
G[flying]="flying, lifting off the ground, soaring over rooftops and fields, weightless, the wind holding me up"
G[teeth]="my teeth are loose, crumbling, falling out into my hands, I keep spitting out pieces of teeth"
G[exam]="the exam starts now and I never studied, I cannot find the room, the clock is running out, everyone is watching"
G[rooms]="I find a door I never noticed, behind it new rooms in my own house, endless hallways, rooms I had forgotten"
typeset -A S
S[memo]="The meeting was scheduled for 9 a.m. in conference room B. The agenda included"
S[recipe]="Preheat the oven to 180 degrees. In a large bowl, whisk together the flour, sugar and"
S[code]=$'def parse_config(path):\n    """Read the YAML config file at path and return'
S[child]="Once upon a time there was a little rabbit who lived at the edge of the meadow. Every morning she"
S[news]="WASHINGTON (Reuters) - The Senate voted on Tuesday to approve a spending bill that"
S[empty]=""
for s in memo recipe code child news empty; do
  python3 -m dream.latent --model $B --gen-len 64 --rounds 8 --run-id dt-none-$s --objective none --seed-text "${S[$s]}"
  for d in falling chased flying teeth exam rooms; do
    python3 -m dream.latent --model $B --gen-len 64 --rounds 8 --run-id dt-$d-$s --objective guide \
      --seed-text "${S[$s]}" --guide-text "${G[$d]}"
  done
done
