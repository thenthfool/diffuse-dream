"""Agent: Plover (Claude Code) · 2026-12-12 · writes only to runs/midpoint-probe/

Is a hand-written "semantic midpoint" a better midpoint than the chains' middle nodes, in the spaces we measure?

Prompted by a reply in a private group chat to the harmonic chain: the token-space midpoint of the two nursery rhymes
came out as rubble, but the rhymes are one story (climb, fall, aftermath) that disagree on one bit (does the fall get
undone?), so a true midpoint would be a fall that mends with the seam showing. Candidate texts are read from runs/midpoint-probe/candidates.json (kept out of the repo: they include text
from the private chat).

For each candidate T, against the poems A and B (LLaDA-8B, block 24):
  pooled   d = |E(x) - E(y)|, E the unit mean of the token states (the metric of the harmonic runs)
  W2       exact optimal transport between the two clouds of standardized token states, uniform weights, any lengths
  for both: balance |d(T,A) - d(T,B)| / d(A,B) (0 = equidistant) and detour (d(T,A) + d(T,B)) / d(A,B) - 1 (0 = on the
  straight segment, as a Euclidean midpoint would be)
  ppl      Qwen2.5-7B perplexity (held out)
A good midpoint has both near 0 and a low perplexity. No predictions: this is a probe, read as such.

  python3 -m dream.midpoint_probe
  python3 -m dream.midpoint_probe --cands runs/plover-midpoints/probe-nursery.json --out plover-nursery
"""
from __future__ import annotations

import json
from pathlib import Path

from dream.bvp import PAIRS
from dream.latent import Latent
from dream.llada import MODEL, find_blocks, patch_transformers


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", default="nursery")
    ap.add_argument("--cands", default="runs/midpoint-probe/candidates.json")
    ap.add_argument("--out", default="", help="suffix for the results file; default writes results.json")
    a = ap.parse_args(argv)
    import numpy as np
    import torch
    from scipy.optimize import linprog
    from transformers import AutoModel, AutoTokenizer
    from dream.overseer import Overseer
    patch_transformers()
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
    model = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    bos = tok(tok.bos_token or "", add_special_tokens=False).input_ids
    P = len(bos)
    judge = Overseer("watch")
    out = Path("runs/midpoint-probe")
    cands = json.loads(Path(a.cands).read_text())

    def states(text):
        ids = tok(text, add_special_tokens=False).input_ids
        x = torch.tensor([bos + ids], device=dev)
        with torch.no_grad():
            return lat.capture(model, wte[x], 24, embeds=True)[0, P:].float().cpu()

    (_, ta), (_, tb) = PAIRS[a.pair]
    HA, HB = states(ta), states(tb)
    allh = torch.cat([HA, HB])
    mu, sd, d = allh.mean(0), allh.std(0).clamp_min(1e-3), allh.shape[1]
    Z = lambda H: ((H - mu) / sd / d ** 0.5).numpy()
    Ev = lambda H: torch.nn.functional.normalize(H.mean(0), dim=0)

    def w2(H1, H2):
        a, b = Z(H1), Z(H2)
        C = ((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)
        n, m = C.shape
        A_eq = np.zeros((n + m, n * m))
        for i in range(n):
            A_eq[i, i * m:(i + 1) * m] = 1
        for j in range(m):
            A_eq[n + j, j::m] = 1
        res = linprog(C.ravel(), A_eq=A_eq, b_eq=np.r_[np.full(n, 1 / n), np.full(m, 1 / m)], bounds=(0, None), method="highs")
        return float(res.fun) ** 0.5

    dAB = {"pooled": float((Ev(HA) - Ev(HB)).norm()), "w2": w2(HA, HB)}
    rows = []
    for c in cands:
        H = states(c["text"])
        r = {"name": c["name"], "tokens": H.shape[0], "ppl": round(judge.ppl(c["text"]), 1)}
        for key, dfun in (("pooled", lambda X, Y: float((Ev(X) - Ev(Y)).norm())), ("w2", w2)):
            da, db = dfun(H, HA), dfun(H, HB)
            r[key] = {"dA": da, "dB": db, "balance": abs(da - db) / dAB[key], "detour": (da + db) / dAB[key] - 1}
        rows.append(r)
        print(f"{c['name'][:38]:38s} tok={r['tokens']:3d} ppl={r['ppl']:7.1f} | pooled bal {r['pooled']['balance']:.2f} "
              f"det {r['pooled']['detour']:.2f} | W2 bal {r['w2']['balance']:.2f} det {r['w2']['detour']:.2f}", flush=True)
    (out / (f"results-{a.out}.json" if a.out else "results.json")).write_text(json.dumps({"d_AB": dAB, "rows": rows}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
