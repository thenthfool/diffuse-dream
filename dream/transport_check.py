"""Agent: Plover (Claude Code) · 2026-12-12 · writes only to runs/transport-check/

A check of the central claim in docs/transport.html, on chains we already have.

Claim. With a mean-pooled feature E(x) (what every boundary-value run so far used), the feature of a token-wise crossfade
is close to the average of the two ends' features, so word salad lies on the straight line and the crossfade is (nearly) a
geodesic: its efficiency  W(A,B)^2 / (N * sum_k d_k^2)  is near 1 at any density N. Under the Wasserstein-2 distance between
the texts' clouds of contextual token states, a crossfade step swaps whole tokens, so each step costs about (share swapped)
x (distance between swapped tokens)^2, the path energy grows like N, and its efficiency falls like 1/N. Dense sampling
then penalizes salad by itself, which mean pooling never can.

Measured for each chain under both metrics: path energy N * sum d_k^2, path length sum d_k, and efficiency
d(A,B)^2 / (N * sum d_k^2), which is 1 exactly for an evenly spaced geodesic (Cauchy-Schwarz plus the triangle inequality).
  mean:  d(x, y) = | E(x) - E(y) |, E = unit mean of block 24's output (as in bvp.py and harmonic.py)
  W2:    d(x, y)^2 = min over permutations s of (1/L) sum_i | z_i(x) - z_s(i)(y) |^2, z = block-24 token states
         standardized per channel on the two poems' tokens and scaled by 1/sqrt(d); equal lengths, so exact (Hungarian)
First run (same day): the crossfade drew a fresh mask per node, so neighbours differ at about half their tokens at any N,
and both metrics' efficiencies fell like 1/N. That is a coupling, not a metric, effect, so the crossfade is now measured
both ways: independent (a fresh draw per node, as bvp.py and harmonic.py build it) and nested (one draw per position,
so node k+1 swaps a further 1/N of the tokens: the monotone coupling).
Chains: crossfades of the nursery and imagist pairs at N = 3, 6, 12, 25, 50; the imagist string, refill and crossfade
chains at round 15 (three seeds); the nursery harmonic chain at the end of each finished level.

  python3 -m dream.transport_check
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

from dream.bvp import PAIRS
from dream.latent import Latent
from dream.llada import MODEL, find_blocks, patch_transformers


def main() -> int:
    import numpy as np
    import torch
    from scipy.optimize import linear_sum_assignment
    from transformers import AutoModel, AutoTokenizer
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
    enc = lambda s: tok(s, add_special_tokens=False).input_ids
    nl = enc("\n")[0]
    out = Path("runs/transport-check")
    out.mkdir(parents=True, exist_ok=True)

    def states(chain):
        hs = []
        for i in range(0, len(chain), 16):
            x = torch.tensor([bos + c for c in chain[i:i + 16]], device=dev)
            with torch.no_grad():
                hs.append(lat.capture(model, wte[x], 24, embeds=True)[:, P:].float().cpu())
        return torch.cat(hs)                                   # (n, L, d)

    results = []
    for pair in ("nursery", "imagist"):
        (_, ta), (_, tb) = PAIRS[pair]
        A, B = enc(ta), enc(tb)
        L = max(len(A), len(B))
        A, B = A + [nl] * (L - len(A)), B + [nl] * (L - len(B))
        fit = lambda ids: (ids + [nl] * L)[:L]
        HAB = states([A, B])
        mu = HAB.reshape(-1, HAB.shape[-1]).mean(0)
        sd = HAB.reshape(-1, HAB.shape[-1]).std(0).clamp_min(1e-3)
        d = HAB.shape[-1]

        # the optimal token matching between the two poems themselves: does it keep word order?
        Zab = ((HAB - mu) / sd / d ** 0.5).numpy()
        C = ((Zab[0][:, None, :] - Zab[1][None, :, :]) ** 2).sum(-1)
        r_, c_ = linear_sum_assignment(C)
        rho = float(np.corrcoef(np.argsort(np.argsort(r_)), np.argsort(np.argsort(c_)))[0, 1])
        wa = {w.lower().strip(".,;:!?'\"") for w in ta.split()}
        wb = {w.lower().strip(".,;:!?'\"") for w in tb.split()}
        results.append({"pair": pair, "chain": "plan", "L": L, "order_rho": rho, "mean_shift": float(np.abs(r_ - c_).mean() / L),
                        "w2_ends": float(C[r_, c_].mean()), "shared_words": len(wa & wb) / len(wa | wb)})
        print(f"{pair:8s} plan: rank correlation of matched positions {rho:.2f}, mean shift {np.abs(r_ - c_).mean() / L:.2f} of the text, "
              f"shared words {len(wa & wb) / len(wa | wb):.2f}", flush=True)

        def metrics(chain, label, **meta):
            H = states(chain)
            E = torch.nn.functional.normalize(H.mean(1), dim=-1)
            Z = ((H - mu) / sd / d ** 0.5).numpy()
            dm2 = [float((E[k + 1] - E[k]).pow(2).sum()) for k in range(len(chain) - 1)]
            def w2(a, b):
                C = ((Z[a][:, None, :] - Z[b][None, :, :]) ** 2).sum(-1)
                r, c = linear_sum_assignment(C)
                return float(C[r, c].mean())
            dw2 = [w2(k, k + 1) for k in range(len(chain) - 1)]
            N = len(chain) - 1
            mAB, wAB = float((E[0] - E[-1]).pow(2).sum()), w2(0, len(chain) - 1)
            row = {"pair": pair, "chain": label, "N": N, **meta,
                   "mean": {"energy": N * sum(dm2), "length": sum(x ** 0.5 for x in dm2), "ends": mAB, "eff": mAB / (N * sum(dm2))},
                   "w2": {"energy": N * sum(dw2), "length": sum(x ** 0.5 for x in dw2), "ends": wAB, "eff": wAB / (N * sum(dw2))}}
            results.append(row)
            print(f"{pair:8s} {label:22s} N={N:2d}  mean eff {row['mean']['eff']:.2f}  W2 eff {row['w2']['eff']:.2f}  "
                  f"W2 energy {row['w2']['energy']:.3f}", flush=True)

        for N in (3, 6, 12, 25, 50):
            g = torch.Generator().manual_seed(0)
            chain = [A]
            for k in range(1, N):
                u = torch.rand(L, generator=g)                 # a fresh draw per node: the independent coupling
                chain.append([B[i] if u[i] < k / N else A[i] for i in range(L)])
            metrics(chain + [B], "crossfade, independent")
            u = torch.rand(L, generator=torch.Generator().manual_seed(1))   # one draw per position: the nested coupling
            metrics([[B[i] if u[i] < k / N else A[i] for i in range(L)] for k in range(N + 1)], "crossfade, nested")
        if pair == "imagist":
            for seed in range(3):
                for arm in ("crossfade", "refill", "string"):
                    f = Path(f"runs/bvp-short-imagist/{arm}-s{seed}.jsonl")
                    rows = [json.loads(l) for l in f.read_text().splitlines() if '"texts"' in l]
                    texts = rows[-1]["texts"]
                    metrics([A] + [fit(enc(t)) for t in texts] + [B], f"bvp {arm} (round {rows[-1].get('round', 0)})", seed=seed)
        if pair == "nursery":
            for f in sorted(glob.glob("runs/harm-nursery/multigrid-s*.jsonl")):
                rows = [json.loads(l) for l in open(f) if '"level"' in l]
                levels = sorted({r["level"] for r in rows})
                for lv in levels:
                    lr = [r for r in rows if r["level"] == lv]
                    if len(lr) < 2:
                        continue
                    r = lr[-1]
                    metrics([A] + [fit(enc(t)) for t in r["texts"]] + [B], f"harmonic (sweep {r['sweep']})",
                            seed=int(f.split("-s")[-1][:-6]))
    (out / "results.json").write_text(json.dumps(results, indent=1))
    print("wrote", out / "results.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
