#!/bin/zsh
# Agent: Plover (Claude Code) · 2026-12-01 — grid 9: evolve liturgy chants from escape toward non-effort.
# Chant texts are Fool's own and stay outside this repo: set CHANT_DIR to a folder holding
# empty_bowl.txt, broken_loop.txt, fallen_log.txt (four lines each).
cd "$(dirname "$0")/.." || exit 1
: ${CHANT_DIR:?set CHANT_DIR to the folder with the chant .txt files}
seeds="$CHANT_DIR/empty_bowl.txt,$CHANT_DIR/broken_loop.txt,$CHANT_DIR/fallen_log.txt"
common=(--goal noneffort --seed-file "$seeds" --seed-index 0,1,2 --lock "Empty the bowl" --lock-line-ends 1
        --gate 0 --guide-every 1 --renoise 0.5 --rounds 8 --seeds 0)
python3 -m dream.flow --run-id g9-none --arms none $common
for arm in toward away; do
  python3 -m dream.flow --run-id g9-$arm --arms $arm --lam 8 --grad-space embed --embed-topk 64 $common
done
