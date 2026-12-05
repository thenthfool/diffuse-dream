"""Agent: Plover (Claude Code) · 2026-12-04 · idea from the chat room: a BFF soup with LLaDA as a mutation operator

A primordial soup after the BFF setup of Computational Life (Agüera y Arcas et al. 2024; see core.py, bff.c), with one
extra, rare mutation every --every epochs ("an event"): take --k random tapes, mask a share --frac of their
instruction bytes (at least one, if a tape has any), and refill the masked bytes by one of four arms:

  none      no event (background mutation only)
  random    each masked byte becomes a uniformly random byte (the control the chat room proposed)
  alphabet  each masked byte becomes a random symbol from the same eleven LLaDA may write (< > { } - + . , [ ] and
            the no-op 0): separates "the model knows BFF" from "the model writes only instructions"
  llada     LLaDA-8B fills the masks, sampling restricted to those eleven symbols (informed.py)

The arms share their random streams: pairing and background mutation come from one generator, the choice of event
tapes and positions from a second, the metrics' samples from a third. So `none`, `random` and `alphabet` see the same
pairings and the same background mutations; they differ only in what the events write (and in everything that
follows from it).

Writes runs/<run-id>/<arm>-s<seed>.jsonl (one row per --log-every epochs: unique, h0, kc, hoe, ops, steps per pair,
and every --rep-every epochs the replicator share and families), events-<arm>-s<seed>.jsonl (per event: bytes
masked and written, and how many of the chosen tapes copied themselves before the fill and still do after it: the
fill's viability, measured on its own random stream so it does not move the others), and the final soup as
<arm>-s<seed>.npy. With --init, the soup starts from a saved soup (phase B: every arm from the same ecology).

  python3 -m dream.soup.run --run-id soup-1 --arm random --seed 0 --epochs 16000
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from dream.soup.core import IS_OP, Soup
from dream.soup.informed import render
from dream.soup.metrics import copy_score, entropy_stats, replicator_stats, unique_count

ALPHABET = np.frombuffer(b"<>{}-+.,[]\0", np.uint8)


def pick_masks(tapes: np.ndarray, k: int, frac: float, rng: np.random.Generator):
    """Choose k tapes and, in each, a share frac of its instruction bytes (≥ 1 if it has any). Returns (idx, masks)."""
    idx = rng.choice(tapes.shape[0], k, replace=False)
    masks = np.zeros((k, tapes.shape[1]), bool)
    for r, i in enumerate(idx):
        pos = np.nonzero(IS_OP[tapes[i]])[0]
        if len(pos):
            m = max(1, int(round(frac * len(pos))))
            masks[r, rng.choice(pos, m, replace=False)] = True
    return idx, masks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--arm", choices=["none", "random", "alphabet", "llada"], default="none")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=1 << 17, help="tapes in the soup")
    ap.add_argument("--L", type=int, default=64, help="bytes per tape")
    ap.add_argument("--epochs", type=int, default=16000)
    ap.add_argument("--init", default=None, help="start from this soup (.npy, n × L uint8) instead of random bytes")
    ap.add_argument("--mut", type=float, default=0.00024, help="background mutation, per byte per epoch")
    ap.add_argument("--maxsteps", type=int, default=8192)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--every", type=int, default=64, help="epochs between events")
    ap.add_argument("--k", type=int, default=32, help="tapes per event")
    ap.add_argument("--frac", type=float, default=0.5, help="share of a chosen tape's instruction bytes masked")
    ap.add_argument("--log-every", type=int, default=32)
    ap.add_argument("--rep-every", type=int, default=128)
    ap.add_argument("--rep-sample", type=int, default=512)
    ap.add_argument("--snap-every", type=int, default=0, help="also save the soup every this many epochs (0 = final only)")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--per-step", type=int, default=4, help="llada: masked bytes committed per denoising step, per tape")
    ap.add_argument("--fill-batch", type=int, default=1, help="llada: tapes per forward pass (on MPS, 1 is fastest per tape)")
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    tag = f"{a.arm}-s{a.seed}"
    log, ev = open(out / f"{tag}.jsonl", "w"), open(out / f"events-{tag}.jsonl", "w")
    (out / f"args-{tag}.json").write_text(json.dumps(vars(a), indent=1))
    soup = Soup(a.n, a.L, seed=a.seed, mut=a.mut, maxsteps=a.maxsteps, threads=a.threads)
    if a.init:
        soup.tapes = np.load(a.init)
        assert soup.tapes.shape == (a.n, a.L) and soup.tapes.dtype == np.uint8, soup.tapes.shape
    erng = np.random.default_rng([a.seed, 1])     # events: which tapes, which bytes, and the controls' new bytes
    mrng = np.random.default_rng([a.seed, 2])     # metrics: replicator samples and partners
    vrng = np.random.default_rng([a.seed, 3])     # events' viability check
    filler = None
    if a.arm == "llada":
        from dream.soup.informed import Filler
        filler = Filler(temperature=a.temperature, per_step=a.per_step, seed=a.seed, batch=a.fill_batch)
    t0, t_llada = time.time(), 0.0
    for e in range(1, a.epochs + 1):
        steps = soup.step()
        if a.arm != "none" and e % a.every == 0:
            idx, masks = pick_masks(soup.tapes, a.k, a.frac, erng)
            m = int(masks.sum())
            before = soup.tapes[idx].copy()
            new = before.copy()
            # every arm draws its random replacements, so the event stream stays aligned across arms
            rnd_bytes = erng.integers(0, 256, m, dtype=np.uint8)
            rnd_alpha = ALPHABET[erng.integers(0, len(ALPHABET), m)]
            if a.arm == "random":
                new[masks] = rnd_bytes
            elif a.arm == "alphabet":
                new[masks] = rnd_alpha
            elif a.arm == "llada" and m:
                t1 = time.time()
                new = filler.fill(before, masks)
                t_llada += time.time() - t1
            soup.tapes[idx] = new
            # viability: do the chosen tapes copy themselves before and after the fill? (own stream: vrng)
            cb, ca = copy_score(before, vrng, trials=2), copy_score(new, vrng, trials=2)
            was = cb >= 0.75
            ev.write(json.dumps({"epoch": e, "masked": m, "changed": int((new != before).sum()),
                                 "ops_before": int(IS_OP[before[masks]].sum()), "ops_after": int(IS_OP[new[masks]].sum()),
                                 "written": render(new[masks]), "rep_before": int(was.sum()),
                                 "rep_kept": int((was & (ca >= 0.75)).sum()), "rep_gained": int((~was & (ca >= 0.75)).sum()),
                                 **({"fills": [render(t) for t in new[:4]]} if filler else {})}) + "\n")
            ev.flush()
        if e % a.log_every == 0 or e == 1:
            row = {"epoch": e, "unique": unique_count(soup.tapes), "steps": round(steps / (a.n // 2), 1),
                   **entropy_stats(soup.tapes), "wall": round(time.time() - t0, 1), "llada_s": round(t_llada, 1)}
            if e % a.rep_every == 0:
                row.update(replicator_stats(soup.tapes, mrng, a.rep_sample, maxsteps=a.maxsteps))
            log.write(json.dumps(row) + "\n")
            log.flush()
            if e % (a.log_every * 16) == 0 or "replicators" in row and row["replicators"] > 0:
                print(tag, json.dumps({k: row[k] for k in row if k not in ("family_heads",)}), flush=True)
        if a.snap_every and e % a.snap_every == 0:
            np.save(out / f"{tag}-e{e}.npy", soup.tapes)
    np.save(out / f"{tag}.npy", soup.tapes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
