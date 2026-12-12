"""Agent: Plover (Claude Code) · 2026-12-12 · writes only to runs/

A Schrödinger bridge between two poems, with LLaDA's own erase-and-refill step as the reference process
(docs/transport.html, Algorithm 1). Josh, 2026-12-12: "try implementing a schrodinger bridge".

Reference. The erase-and-refill kernel K_r masks each position with probability r and refills from LLaDA. Its dominant
term masks exactly the positions D where x and x' differ, and the context outside D is shared, so (Prop. 1 of the note)

    c(x, x') = -log K_r(x, x')  ≈  λ_r |D|  -  Σ_{i∈D} log p_θ(x'_i | x_D̄)  + const,      λ_r = log((1 - r) / r).

One forward pass with D masked gives both directions, c(x, x') and c(x', x).

Bridge. Paths x_0 = A, ..., x_N = B with law Q(path) ∝ Π_k K_r(x_k, x_{k+1}): the reference chain conditioned on its two
ends. Given its neighbours a node has the conditional π(x_k) ∝ K_r(x_{k-1}, x_k) K_r(x_k, x_{k+1}): easy to reach from the
left, easy to leave toward the right. It is sampled by Metropolis-Hastings in red-black sweeps:
  proposal  erase m = --m-frac·L positions of x_k (half of them, where possible, among positions where x_k disagrees with
            a neighbour, the rest anywhere) and refill them with LLaDA, unguided, one token at a time;
  accept    with probability min(1, [π(x') q(x'→x) / (π(x) q(x→x'))]^(1/ε)); by the same dominant-term approximation
            q(x'→x) / q(x→x') = Π_{i∈D} p_θ(x_i | ctx) / p_θ(x'_i | ctx), D the positions the proposal changed;
  ε         anneals from --eps-hi to 1 within each level, so each level ends sampling the bridge itself.
--paths independent paths run side by side in one batch. Each is its own sample of the bridge, so node k's marginal is
the ensemble of their k-th texts. Coarse to fine with the nested coupling, N = 3, 6, 12, 25, 50: a node inserted at
fractional position w between two settled nodes takes each position where they differ from the right one when that
position's draw (one per position per interval, shared by every node inserted there) is below w.

Smoke test (same day): with refill proposals alone the sampler froze at its nested-crossfade start (0% accepted after the
first sweep). This follows from the cost: every changed token pays λ_r ≈ 1.1 nats plus LLaDA's surprise, so the
cheapest paths change each position where A and B differ exactly once, from A's token to B's. They are crossfades, and
only the ORDER of the switches is free. An unguided refill writes tokens that match neither neighbour and is almost
always rejected. So a second move samples what the bridge actually puts its mass on:
  switch    at up to --switch-k positions where the two neighbours disagree, set x_k to the other neighbour's token
            (symmetric, so q-ratio 1); LLaDA's surprise then decides which orders of switching are fluent.
Each node gets a switch proposal with probability --p-switch, else a refill. Under this kernel the bridge cannot invent
a word that is in neither poem unless it pays for the detour; a midpoint with new meaning needs an alignment of the two
poems (an order-preserving transport plan between their tokens) and insert/delete moves, which this version does not have.

Approximations, stated: only the dominant mask (costs are upper bounds on -log K_r); the refill scored as a product of
marginals given the shared context (mean field); the proposal's choice of positions is not symmetric, which the q-ratio
ignores. This samples an approximation of the bridge, not the bridge itself.

Logged every sweep: each path's action S = Σ_k c(x_k, x_{k+1}) (constant dropped), the mean number of tokens changed
per step, acceptance, and every text. At the end of each level: Qwen2.5-7B perplexity of every node (held out) and the
pooled layer-24 path energy N·Σ|ΔE|², per path and for the path of ensemble means.

Predictions (2026-12-12, before the first run; the note's T2-T4):
  S1  it samples rather than freezes: in the last two sweeps of the finest level (ε = 1) between 5% and 60% of
      proposals are accepted
  S2  (T4) fluency without a tuned weight: the median Qwen perplexity of the final 49 nodes, over all paths, is no
      worse than the before-fix harmonic chain's at its last logged sweep
  S3  (T2) single paths stay rough: each path's pooled energy grows with slope at least 0.8 between N = 12 and N = 50
  S4  (T3) the ensemble is smoother: the path of ensemble means (E averaged over the paths at each node) grows with
      slope below 0.5 between N = 12 and N = 50
  S5  more than one bridge: at the middle node the paths' texts differ pairwise in at least half their tokens

  python3 -m dream.bridge --run-id bridge-1 --pair nursery --paths 4
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

from dream.bvp import PAIRS
from dream.latent import Latent
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--pair", default="nursery", choices=list(PAIRS))
    ap.add_argument("--paths", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--levels", default="3,6,12,25,50")
    ap.add_argument("--sweeps", default="6,6,8,10,16")
    ap.add_argument("--r", type=float, default=0.25, help="mask rate of the reference erase-and-refill step")
    ap.add_argument("--m-frac", type=float, default=0.15, help="share of positions a proposal erases")
    ap.add_argument("--eps-hi", type=float, default=2.0, help="temperature at the start of each level (1 = the bridge)")
    ap.add_argument("--p-switch", type=float, default=0.7, help="chance a node gets a switch proposal instead of a refill")
    ap.add_argument("--switch-k", type=int, default=3, help="positions a switch proposal flips")
    ap.add_argument("--batch", type=int, default=50)
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)
    levels = [int(s) for s in a.levels.split(",")]
    sweeps = [int(s) for s in a.sweeps.split(",")]
    assert len(levels) == len(sweeps)
    lam = math.log((1 - a.r) / a.r)

    import torch
    F = torch.nn.functional
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    from dream.overseer import Overseer
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
    model = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    bos = tok(tok.bos_token or "", add_special_tokens=False).input_ids
    banned = sorted(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    enc = lambda s: tok(s, add_special_tokens=False).input_ids
    judge = Overseer("watch")
    P = len(bos)

    (nameA, textA), (nameB, textB) = PAIRS[a.pair]
    A, B = enc(textA), enc(textB)
    L = max(len(A), len(B))
    nl = enc("\n")[0]
    A, B = A + [nl] * (L - len(A)), B + [nl] * (L - len(B))
    dec = lambda ids: tok.decode(ids).rstrip()
    gen = torch.Generator().manual_seed(a.seed)
    torch.manual_seed(a.seed)

    def pair_logp(xs, ys):
        """For each pair (x, y): mask D = {i: x_i != y_i} in the shared context; return
        (Σ_{i∈D} log p(y_i), Σ_{i∈D} log p(x_i), |D|) as three lists."""
        lpy, lpx, nd = [], [], []
        for i in range(0, len(xs), a.batch):
            X = torch.tensor([bos + c for c in xs[i:i + a.batch]], device=dev)
            Y = torch.tensor([bos + c for c in ys[i:i + a.batch]], device=dev)
            D = X != Y
            sy = torch.zeros(X.shape[0], device=dev)
            sx = torch.zeros(X.shape[0], device=dev)
            if D.any():
                Xm = X.clone()
                Xm[D] = MASK_ID
                with torch.no_grad():
                    ld = torch.log_softmax(model(Xm).logits[D].float(), -1)
                rows = D.nonzero()[:, 0]
                sy.index_add_(0, rows, ld.gather(-1, Y[D][:, None])[:, 0])
                sx.index_add_(0, rows, ld.gather(-1, X[D][:, None])[:, 0])
            lpy += sy.tolist(); lpx += sx.tolist(); nd += D.sum(1).tolist()
        return lpy, lpx, nd

    def cost(xs, ys):
        """c(x→y) and c(y→x) for each pair, constant dropped; and |D|."""
        lpy, lpx, nd = pair_logp(xs, ys)
        return [lam * d - v for d, v in zip(nd, lpy)], [lam * d - v for d, v in zip(nd, lpx)], nd

    def propose(rows, lefts, rights, block=32):
        """Erase m positions of each row (half among its disagreements with a neighbour) and refill them, unguided."""
        m = max(1, int(round(a.m_frac * L)))
        X = torch.tensor([bos + c for c in rows], device=dev)
        n, T = X.shape
        for j, (c, lft, rgt) in enumerate(zip(rows, lefts, rights)):
            dis = [i for i in range(L) if c[i] != lft[i] or c[i] != rgt[i]]
            k1 = min(len(dis), (m + 1) // 2)
            pick = [dis[int(t)] for t in torch.randperm(len(dis), generator=gen)[:k1]] if k1 else []
            rest = [i for i in range(L) if i not in set(pick)]
            pick += [rest[int(t)] for t in torch.randperm(len(rest), generator=gen)[:m - k1]]
            X[j, [P + i for i in pick]] = MASK_ID
        ar = torch.arange(n, device=dev)
        pos = torch.arange(T, device=dev)[None]
        while (X == MASK_ID).any():
            masked = X == MASK_ID
            with torch.no_grad():
                lm = model(X).logits[masked].float()
            lm[:, banned] = float("-inf")
            u = torch.rand(lm.shape, generator=gen).to(dev).clamp(1e-10, 1)
            x0 = (lm - torch.log(-torch.log(u))).argmax(-1)
            conf = torch.softmax(lm, -1).gather(-1, x0[:, None])[:, 0]
            C = torch.full(masked.shape, -1e9, device=dev)
            C[masked] = conf
            X0 = torch.zeros_like(X)
            X0[masked] = x0
            first = masked.float().argmax(1)
            lo = P + ((first - P) // block) * block
            elig = masked & (pos >= lo[:, None]) & (pos < lo[:, None] + block)
            i = torch.where(elig, C, torch.full_like(C, -1e9)).argmax(1)
            has = masked.any(1)
            r = ar[has]
            X[r, i[has]] = X0[r, i[has]]
        return [row[P:] for row in X.tolist()]

    def refine(path, n_new):
        """Nested resampling of a path at n_new intervals: one draw per position per old interval."""
        n_old = len(path) - 1
        draws = [torch.rand(L, generator=gen).tolist() for _ in range(n_old)]
        new = [list(path[0])]
        for j in range(1, n_new):
            t = j / n_new * n_old
            i, w = int(t), t - int(t)
            if w < 1e-9:
                new.append(list(path[i]))
                continue
            lft, rgt, u = path[i], path[i + 1], draws[i]
            new.append([rgt[p] if (lft[p] != rgt[p] and u[p] < w) else lft[p] for p in range(L)])
        new.append(list(path[-1]))
        return new

    def E(chain):
        out = []
        for i in range(0, len(chain), a.batch):
            x = torch.tensor([bos + c for c in chain[i:i + a.batch]], device=dev)
            with torch.no_grad():
                h = lat.capture(model, wte[x], 24, embeds=True)[:, P:].float().mean(1)
            out.append(F.normalize(h, dim=-1))
        return torch.cat(out)

    def actions(paths):
        xs = [p[k] for p in paths for k in range(len(p) - 1)]
        ys = [p[k + 1] for p in paths for k in range(len(p) - 1)]
        c, _, nd = cost(xs, ys)
        n = len(paths[0]) - 1
        return [sum(c[j * n:(j + 1) * n]) for j in range(len(paths))], sum(nd) / len(nd)

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "L": L, "pair": a.pair, "names": [nameA, nameB],
                                                     "A": dec(A), "B": dec(B), "lambda": lam,
                                                     "started": time.strftime("%FT%T%z")}, indent=1, ensure_ascii=False))
    f = (out / f"bridge-s{a.seed}.jsonl").open("w")
    t0 = time.time()
    paths = [[A, B] for _ in range(a.paths)]
    g = 0
    for n_int, n_sw in zip(levels, sweeps):
        paths = [refine(p, n_int) for p in paths]
        S, dmean = actions(paths)
        f.write(json.dumps({"level": n_int, "sweep": 0, "global": g, "eps": None, "acc": None, "action": S, "d_mean": dmean,
                            "texts": [[dec(c) for c in p[1:-1]] for p in paths]}, ensure_ascii=False) + "\n"); f.flush()
        for s in range(1, n_sw + 1):
            eps = a.eps_hi + (1 - a.eps_hi) * (s - 1) / max(1, n_sw - 1)
            acc = tried = 0
            for colour in (1, 0):
                nodes = [(j, k) for j in range(a.paths) for k in range(1, n_int) if k % 2 == colour]
                if not nodes:
                    continue
                cur = [paths[j][k] for j, k in nodes]
                lft = [paths[j][k - 1] for j, k in nodes]
                rgt = [paths[j][k + 1] for j, k in nodes]
                kind = [float(torch.rand(1, generator=gen)) < a.p_switch for _ in nodes]
                prop = [None] * len(nodes)
                for i, sw in enumerate(kind):
                    if sw:
                        dis = [p_ for p_ in range(L) if lft[i][p_] != rgt[i][p_]]
                        new = list(cur[i])
                        for t_ in torch.randperm(len(dis), generator=gen)[:a.switch_k].tolist() if dis else []:
                            p_ = dis[t_]
                            new[p_] = rgt[i][p_] if cur[i][p_] == lft[i][p_] else lft[i][p_]
                        prop[i] = new
                ri = [i for i, sw in enumerate(kind) if not sw]
                for b0 in range(0, len(ri), a.batch):
                    idx = ri[b0:b0 + a.batch]
                    for i, x_ in zip(idx, propose([cur[i] for i in idx], [lft[i] for i in idx], [rgt[i] for i in idx])):
                        prop[i] = x_
                cL_old, _, _ = cost(lft, cur)
                cR_old, _, _ = cost(cur, rgt)
                cL_new, _, _ = cost(lft, prop)
                cR_new, _, _ = cost(prop, rgt)
                lp_prop, lp_cur, _ = pair_logp(cur, prop)          # q(cur→prop) ∝ p(prop_D), q(prop→cur) ∝ p(cur_D)
                for i, (j, k) in enumerate(nodes):
                    tried += 1
                    if prop[i] == cur[i]:
                        continue
                    qr = 0.0 if kind[i] else (lp_cur[i] - lp_prop[i])   # switch moves are symmetric
                    la = ((cL_old[i] + cR_old[i]) - (cL_new[i] + cR_new[i]) + qr) / eps
                    if math.log(max(1e-300, float(torch.rand(1, generator=gen)))) < la:
                        paths[j][k] = prop[i]
                        acc += 1
            g += 1
            S, dmean = actions(paths)
            row = {"level": n_int, "sweep": s, "global": g, "eps": round(eps, 3), "acc": acc / max(1, tried), "action": S,
                   "d_mean": dmean, "texts": [[dec(c) for c in p[1:-1]] for p in paths]}
            if s == n_sw:
                row["ppl"] = [[round(judge.ppl(dec(c)), 2) for c in p[1:-1]] for p in paths]
                Es = [E(p) for p in paths]
                en = lambda e: float(n_int * (e[1:] - e[:-1]).pow(2).sum())
                row["energy"] = [en(e) for e in Es]
                row["energy_mean_path"] = en(torch.stack(Es).mean(0))
            f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
            print(f"  N={n_int} sweep {s}/{n_sw} eps={eps:.2f} acc={row['acc']:.2f} action={sum(S) / len(S):.1f} "
                  f"|D|={dmean:.2f} {time.time() - t0:.0f}s", flush=True)
    f.write(json.dumps({"final": True, "secs": round(time.time() - t0)}) + "\n")
    f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
