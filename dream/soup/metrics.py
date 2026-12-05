"""Agent: Plover (Claude Code) · 2026-12-04 · what the soup logs

  unique      number of distinct tapes
  h0          Shannon entropy of the soup's byte histogram (bits per byte)
  kc          compressed size (brotli, quality 5) in bits per byte, an estimate of Kolmogorov complexity
  hoe         high-order entropy = h0 − kc, as in Computational Life: near 0 for random bytes, it jumps at the
              state transition, when copies of a few programs fill the soup
  ops         share of bytes that are BFF instructions
  replicators share of a random sample of tapes that copy themselves (see is_replicator)
  families    replicator families: replicating sample tapes clustered (single linkage) by edit distance between
              their instruction skeletons (the tape with every no-op byte removed; a skeleton and its reverse count as
              the same, since BFF copy loops often write their copy backwards); a family counts if it holds at
              least `min_members` of the sample. family_eff = exp(Shannon entropy of family sizes), the effective
              number of coexisting families
"""
from __future__ import annotations

import brotli
import numpy as np

from dream.soup.core import IS_OP, edit_matrix, run_pairs


def entropy_stats(tapes: np.ndarray) -> dict:
    flat = tapes.reshape(-1)
    p = np.bincount(flat, minlength=256) / flat.size
    nz = p[p > 0]
    h0 = float(-(nz * np.log2(nz)).sum())
    kc = 8 * len(brotli.compress(flat.tobytes(), quality=5)) / flat.size
    return {"h0": round(h0, 4), "kc": round(kc, 4), "hoe": round(h0 - kc, 4), "ops": round(float(IS_OP[flat].mean()), 4)}


def unique_count(tapes: np.ndarray) -> int:
    return int(np.unique(np.ascontiguousarray(tapes).view(f"V{tapes.shape[1]}").ravel()).size)


def copy_score(tapes: np.ndarray, rng: np.random.Generator, trials: int = 4, maxsteps: int = 8192,
               min_ops: int = 4) -> np.ndarray:
    """For each tape t, run t with fresh random partners in both orders (trials each) and measure the share of t's
    instruction bytes that the partner half now holds at the same position, read forwards or backwards (BFF copy
    loops such as [[{.>]-] write their copy in reverse). Bytes between the instructions are not compared: a copier
    often rewrites them as it runs. Returns the better order's mean share, per tape (0..1); 0 for tapes with fewer
    than min_ops instructions."""
    n, L = tapes.shape
    ops = IS_OP[tapes]
    nops = ops.sum(1)
    best = np.zeros(n)
    for first in (True, False):
        score = np.zeros(n)
        for _ in range(trials):
            r = rng.integers(0, 256, (n, L), dtype=np.uint8)
            if first:
                _, _, r2 = run_pairs(tapes.copy(), r, maxsteps, 4)
            else:
                _, r2, _ = run_pairs(r, tapes.copy(), maxsteps, 4)
            fwd = ((r2 == tapes) & ops).sum(1)
            rev = ((r2[:, ::-1] == tapes) & ops).sum(1)
            score += np.maximum(fwd, rev) / np.maximum(nops, 1)
        best = np.maximum(best, score / trials)
    best[nops < min_ops] = 0
    return best


def skeleton(tape: np.ndarray) -> bytes:
    return tape[IS_OP[tape]].tobytes()


def families(tapes: np.ndarray, thr: float = 0.3, min_members: int = 3) -> list[list[int]]:
    """Single-linkage clusters of tapes whose skeletons (or one's reverse) are within thr × the longer length."""
    sk = [skeleton(t) for t in tapes]
    n = len(sk)
    if n == 0:
        return []
    D = edit_matrix(sk + [s[::-1] for s in sk])       # a copier's copies alternate in orientation
    d = np.minimum(D[:n, :n], D[:n, n:])
    lens = np.array([len(s) for s in sk])
    lim = thr * np.maximum(lens[:, None], lens[None, :])
    adj = d <= lim
    seen, out = np.zeros(n, bool), []
    for i in range(n):
        if seen[i]:
            continue
        stack, comp = [i], []
        seen[i] = True
        while stack:
            j = stack.pop()
            comp.append(j)
            for k in np.nonzero(adj[j] & ~seen)[0]:
                seen[k] = True
                stack.append(k)
        if len(comp) >= min_members:
            out.append(sorted(comp))
    return sorted(out, key=len, reverse=True)


def replicator_stats(tapes: np.ndarray, rng: np.random.Generator, sample: int = 512, thr_copy: float = 0.75,
                     maxsteps: int = 8192) -> dict:
    idx = rng.choice(tapes.shape[0], min(sample, tapes.shape[0]), replace=False)
    s = tapes[idx]
    cs = copy_score(s, rng, maxsteps=maxsteps)
    rep = cs >= thr_copy
    fam = families(s[rep])
    reps = s[rep]
    sizes = [len(f) for f in fam]
    q = np.array(sizes, float) / max(1, sum(sizes))
    return {"replicators": round(float(rep.mean()), 4), "families": len(fam), "family_sizes": sizes[:12],
            "family_eff": round(float(np.exp(-(q * np.log(q)).sum())), 3) if sizes else 0.0,
            "family_heads": [skeleton(reps[f[0]]).decode("latin1") for f in fam[:6]]}
