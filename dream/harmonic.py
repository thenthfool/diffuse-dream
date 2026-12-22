"""Agent: Plover (Claude Code) · 2026-12-12 · writes only to runs/

Harmonic paths between two poems. Josh, 2026-12-12: "sample more densely in latent space, but I want each node to be the
average of its neighbors, then in principle we should converge to a harmonic path, there might be multiple."

The string arm in bvp.py pulled each text toward its neighbours' midpoint but never settled: every round re-noised a quarter
of every text and kept whatever came back, so the chain kept wandering (its cost was lowest at round 2-6, then crept up).
Three changes turn it into a relaxation that must converge:

  1. Accept only improvements. A node's proposal (erase its least settled tokens, refill with LLaDA pulled toward the
     neighbours' midpoint m_k = (E_{k-1} + E_{k+1}) / 2 in layer 24) replaces it only if it lands closer to m_k. With the
     neighbours fixed, the Dirichlet energy D = sum_k |E_{k+1} - E_k|^2 equals 2 |E_k - m_k|^2 + const in E_k, so every
     accepted proposal lowers D, and D >= 0: the relaxation converges, to a local minimum. Discrete text can hold several,
     which is the "multiple harmonic paths" question.
  2. Red-black (Gauss-Seidel) sweeps: update the odd nodes against fixed even neighbours, then the even ones. Nodes of one
     colour do not interact, so each half sweep is one batch through LLaDA.
  3. Coarse to fine. Local averaging moves information about one node per sweep, so a flat chain of 49 nodes needs on the
     order of 49^2 sweeps. Instead relax at 3 intervals, then refine to 6, 12, 25, 50; each new node starts as a token-wise
     crossfade of the two converged nodes around it.

Smoke test (same day): with distance alone, no proposal was ever accepted. In pooled layer-24 space the token-salad crossfade
already sits almost on the straight line between the poems (the first run found the untouched crossfade had the lowest cost),
so the pure harmonic chain is word salad. The average has to be taken among fluent texts. So each node also pays a potential,
its mean surprise under LLaDA itself, V_k = mean -log p(token) over fixed blanked positions (the same masks for every
node; see the bug note below). Per level, the objective is

  J = sum_i |E_{i+1} - E_i|^2 / (2 s^2) + beta * sum_k V_k,     s^2 = mean squared step when the level starts,

so a node's share is |E_k - m_k|^2 / s^2 + beta V_k, and accepting a proposal only when that falls lowers J monotonically.
Dividing by s^2 measures distance in units of the current step, so beta (default 1: one nat of surprise per token is worth
one squared step) means the same thing at every level. The converged chain is a discrete harmonic map onto fluent text:
each node is as close to its neighbours' average as fluency allows. Perplexity under Qwen2.5-7B stays held out.

Bug fixed after the first nursery run (2026-12-12, Josh: "maybe it's the loss function that's bugged"): V used four
independent 20% masks, which overlap, so 18 of the nursery pair's 40 positions (18 of the imagist pair's 32) were never
scored and could turn to salad at no cost. V now uses five disjoint masks covering every position once. runs/harm-nursery
multigrid-s0 was made with the bug and is kept as the before-fix baseline.

Starting from a written path (added 2026-12-12; Josh: "we can use some llm just ask interpolation to initialize the
harmonic one?"): --init FILE:ARM:SAMPLE starts the chain from a path in a dream/vibes.py file (the two poems plus that
path's five written poems, a 6-step chain) instead of the crossfade; run it with --levels 6,12,25,50. Every text is
padded with newlines to the longest, so this run's L (and its pooled energies) differ slightly from a crossfade run's.
Refinement is unchanged (a fresh draw per new node), so the only difference from harm-nursery-v2 is the start.
Predictions for the written-path start (2026-12-12, before its run; compared with harm-nursery-v2, the crossfade start
with the same fixed fluency term):
  HV1  the final 50-step chain is more fluent: median perplexity of its 49 middle texts at most half of v2's
  HV2  the relaxation keeps what the written path had: the five written poems' positions (nodes 8, 17, 25, 33, 42 at
       N = 50, i.e. t = k/6) end with median perplexity no more than 3 times their starting median
  HV3  (a question) does relaxing a written path make it smoother than the written path itself? Compared by the share of
       steps that move toward B (word mix), at matched t
Thresholds, fixed before the written-path run finished (2026-12-12 21:40): harm-nursery-v2 ended (7.4 h) with median
perplexity 73.8 over its 49 middle texts (max 356; 98.4 at 25 steps), so HV1 needs at most 36.9. The written path's five
poems started at median 6.5, so HV2 needs at most 19.5.
Results (2026-12-12, harm-nursery-vibes, 5.7 h; median perplexity of the middle texts by level, written start vs v2:
6 steps 6.2 vs 97, 12: 12.9 vs 84, 25: 36.4 vs 98, 50: 32.4 vs 73.8):
  HV1  held, narrowly: 32.4 against the 36.9 limit (worst text 154 against v2's 356). Most of the gap opened at the
       start and refinement closed some of it: each new node starts as a crossfade of its neighbours.
  HV2  held, narrowly: the written poems' places end at median 18.2 against the 19.5 limit (1.9, 18.7, 18.2, 65.1, 5.7,
       from 1.9, 6.5, 14.4, 12.5, 5.6); the one at t = 4/6 got five times worse.
  HV3  smoother in spacing, not in count: at t = k/6 both paths move toward B at 5 of 6 steps, but the written path's
       progress jumps at t = 5/6 (-0.21 to +0.70) and the relaxed one spreads it (-0.10, +0.37, +0.74). Over all 50
       steps it reverses 13 times (v2: 19). The middle node is a new poem rather than a splice: "Jack on the wall, so
       high, / A pail of water he had to pay. / All the king's horses and all the king's men / Couldn't get Jack down
       that day!"

Bigger poems (2026-12-13, before the runs; Josh: "bigger poems?"): the same two starts on "The Sick Rose" → "Nothing
Gold Can Stay" (pair "decay": 49 and 58 tokens against the nursery pair's 40 and 33; two poems about beauty spoiling, so a
halfway poem has something to be). harm-decay starts from the crossfade (default levels); harm-decay-vibes from a
written path in runs/vibes-decay (dream/vibes.py --pair decay), chosen by a rule fixed now: the sequence sample with all
five poems parsed and the lowest median perplexity (ties to the lower sample number).
  HB1  the written start ends more fluent: its final median perplexity is at most half of the crossfade start's
  HB2  it keeps what the written path had: its written poems' places end within 3 times their starting median
  HB3  (a question) does refinement wear the advantage down on longer poems, as on the nursery pair (written/crossfade
       median 0.06 at 6 steps, 0.37 at 25, 0.44 at 50)? Read as the same ratio at 25 and 50 steps
Results (2026-12-13, scored at 25 steps on Josh's call: "Score at 25 steps"). Neither 50-step level finished.
  - The two run together needed about 49 GB each and thrashed swap; a sweep took about 2 h. I paused the crossfade chain
    (SIGSTOP) so the other could run alone, at 15 min a sweep.
  - Both then ended with exit 143: the written start at sweep 8 of 16 (just after a Metal "Internal Error" on the GPU),
    the crossfade start at sweep 4, five minutes after it was resumed. Their texts up to those sweeps are in the jsonl.
  - Median perplexity of the middle texts by level, written start vs crossfade: 6 steps 16.2 vs 279, 12: 176 vs 187,
    25: 191 vs 183. The written path's five poems started at 3.3, 4.1, 16.1, 108, 6.6 (median 6.6).
  HB1  not met: 191 against the 91.7 limit (half of 183). LLaDA's own mean surprise agrees: 2.05 vs 1.90 at the end of
       25 steps, and 1.92 (sweep 8) vs 1.77 (sweep 4) when the 50-step level stopped.
  HB2  not met: the written poems' places (nodes 4, 8, 12, 17, 21 at N = 25) end at median 225 against the 19.7 limit
       (107, 4.1, 271, 320, 225). The damage began before any refinement: in the six sweeps at 6 steps the third and
       fourth poems went from 16 and 108 to 167 and 213. Gemma's first three poems take 96-100% of their words from "The
       Sick Rose" and its fifth 95% from Frost, so the whole change sits in the fourth; evening out the steps rewrites
       the poems around it.
  HB3  yes, and much faster than on the nursery pair: written/crossfade 0.06 at 6 steps, 0.94 at 12, 1.04 at 25.
  Two cautions on the numbers:
  - The written chain keeps a run of exact copies of "The Sick Rose" (nodes 5-7 at 25 steps, 10-15 at the last 50-step
    sweep), which flatters its median; the crossfade chain has none.
  - Both chains pad the fixed 58 tokens with blank lines, and repetition scores well (the crossfade's "In love / In
    death" nodes sit near 30), so median perplexity is a weak judge on this pair.

Written midpoints during refinement (2026-12-14, before the runs; the report's roadmap: "replace token-crossfade
midpoints during refinement with a writer prompted on the two neighbouring poems"). On the longer pair the written start's
lead was gone after one refinement (HB3: 0.06 at 6 steps, 0.94 at 12), because every new node began as a token crossfade
of its neighbours and the relaxation could not repair it. --refine writer makes each new node a poem instead: Gemma-2-9B-it
(MLX, the writer of the written paths) is shown the two converged neighbours and asked for the poem halfway between them;
it writes --writer-k candidates, those that fit the chain's L tokens are padded with newlines as before, and the one with
the lowest node objective |E - m|^2 / s^2 + beta * V (m the neighbours' midpoint, s^2 the previous level's mean squared
step scaled to the new spacing) is kept. If none fits, the crossfade is used and the fallback logged. Levels double
(6, 12, 24, 48), so every new node sits exactly halfway and every old node is kept. Each candidate is logged in
writer-s<seed>.jsonl. Two arms per pair, both from the same written paths as harm-nursery-vibes and harm-decay-vibes:
  writer      written refinement, then the same LLaDA relaxation (sweeps 6, 8, 10, 16)
  subdivide   written refinement and nothing else (sweeps 0): the written path recursively subdivided by the writer
Comparisons: harm-nursery-vibes (written start, crossfade refinement; 50 steps: median perplexity 32.4) and harm-decay /
harm-decay-vibes (25 steps: 183 from the crossfade start, 191 from the written start).
  WR1  on the longer pair the lead survives refinement: the writer arm's median perplexity over its 23 middle texts at
       24 steps is at most 91.7, half the crossfade start's 183 (HB1's bar, missed by crossfade refinement at 191)
  WR2  on the nursery pair the writer arm ends more fluent than crossfade refinement did: median over its 47 middle
       texts at 48 steps at most 21.6, two thirds of harm-nursery-vibes' 32.4
  WR3  written chains are still rough (the transport note's claim, for a new kind of chain): in both subdivide arms N * D
       grows by at least 1.74x from the second-to-last level to the last (slope at least 0.8 per doubling)
  WR4  the writer does not just copy: fewer than a quarter of the kept written nodes repeat one of their two neighbours
       word for word (Gemma's one-prompt decay path copied "The Sick Rose" into three of its five poems)
  WR5  (a question) once the new nodes are written, does LLaDA's relaxation still help? writer against subdivide at the
       last level, by median perplexity and by N * D
  Results (runs finished 15 Dec 2026, scored 22 Dec, one seed per arm; median perplexity of the middle texts):
    WR1 not met: 164.3 at 24 steps. None of the four drafts fitted at 12 of the 18 new nodes, which fell back to the
        crossfade. The subdivide arm, without relaxation, is at 15.1.
    WR2 held: 7.0 at 48 steps (subdivide 7.8).
    WR3 held: N * D grew 2.36x (longer pair) and 3.10x (nursery) in the last doubling of the subdivide arms.
    WR4 held: 18 of 99 kept nodes are copies (per arm 2/17, 10/42, 1/6, 5/34).
    WR5 relaxation does not help: perplexity 7.8 -> 7.0 on the nursery pair and 15.1 -> 164.3 on the longer one, and
        N * D rises in both (18.2 -> 33.5, 10.9 -> 20.1).

  python3 -m dream.harmonic --run-id harm-decay-subdiv --pair decay --init runs/vibes-decay/paths.json:sequence:2 \
      --refine writer --levels 6,12,24 --sweeps 0,0,0
  python3 -m dream.harmonic --run-id harm-decay-writer --pair decay --init runs/vibes-decay/paths.json:sequence:2 \
      --refine writer --levels 6,12,24 --sweeps 6,8,10 --batch 12
  (nursery: --init runs/vibes-1/paths.json:sequence:3 --levels 6,12,24,48, sweeps 0,0,0,0 or 6,8,10,16)

Logged every sweep: N * D (for a path of length l sampled evenly N * D -> l^2, so it is comparable across levels), the path
length sum |dE|, the largest step, the harmonic residual sum_k |E_k - m_k|^2, the acceptance rate, the share of tokens that
changed, and every text. Perplexity (Qwen2.5-7B, MLX) of every node at the end of each level.

Arms: multigrid (above); flat (the crossfade at 50 intervals, relaxed with the same number of node updates) as the control.

Predictions (2026-12-12, before the first run):
  H1  multigrid settles: in the last two sweeps of the finest level fewer than 10% of proposals are accepted
  H2  multigrid ends with lower J (same beta, final level's s^2) than flat, in every seed
  H3  the converged multigrid chain is more fluent than the crossfade it started from (median Qwen perplexity at least 3x
      lower; Qwen never enters the objective)
  H4  (a question, scored either way) seeds find different paths: the mean layer-24 distance between same-position nodes of
      two seeds' final chains is larger than the mean step between neighbours within a chain

  python3 -m dream.harmonic --run-id harm-1 --pair nursery --seeds 0,1,2 --arms multigrid,flat [--beta 1]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from dream.bvp import PAIRS
from dream.latent import Latent
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers
from dream.vibes import clean as clean_poem

WRITER = "mlx-community/gemma-2-9b-it-4bit"


def writer_prompt(p, q, w):
    """Ask for the poem w of the way from p to q (w = 0.5 with doubling levels)."""
    n = max(len(p.splitlines()), len(q.splitlines()))
    where = ("halfway between them" if abs(w - 0.5) < 0.01 else
             f"about {round(100 * w)}% of the way from the first to the second")
    return (f"Here are two short poems that sit next to each other on a path that slowly turns one poem into another.\n\n"
            f"Poem 1:\n{p}\n\nPoem 2:\n{q}\n\nWrite the poem that sits {where}: keep what they share, and where they "
            f"differ, go between them (take some of each, or find a line that lies between). Keep it about {n} lines long. "
            "Reply with the poem only.")


def pick_written(cands, fits, scores):
    """Index of the kept candidate: the lowest score among those that fit, or None (use the crossfade)."""
    ok = [i for i, f in enumerate(fits) if f]
    return min(ok, key=lambda i: scores[i]) if ok else None


def same_words(a, b):
    """True if two texts are the same words in the same order (ignoring case, punctuation and line breaks)."""
    import re
    w = lambda s: re.findall(r"[a-z']+", s.lower())
    return w(a) == w(b)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--pair", default="nursery", choices=list(PAIRS))
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--arms", default="multigrid")
    ap.add_argument("--levels", default="3,6,12,25,50", help="intervals at each level; the last is the final chain")
    ap.add_argument("--sweeps", default="6,6,8,10,16", help="red-black sweeps at each level")
    ap.add_argument("--frac-hi", type=float, default=0.30, help="share of tokens re-noised at the start of a level")
    ap.add_argument("--frac-lo", type=float, default=0.08, help="... and at its end (linear in between)")
    ap.add_argument("--lam", type=float, default=2.0)
    ap.add_argument("--beta", type=float, default=1.0, help="weight of the fluency potential, per nat per squared step")
    ap.add_argument("--topk", type=int, default=64)
    ap.add_argument("--layer", type=int, default=24)
    ap.add_argument("--batch", type=int, default=25)
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--init", default="", help="FILE:ARM:SAMPLE, a path from a dream/vibes.py paths.json to start from")
    ap.add_argument("--refine", default="crossfade", choices=("crossfade", "writer"),
                    help="how a new node between two old ones is made when the chain is refined")
    ap.add_argument("--writer-k", type=int, default=4, help="candidates the writer drafts per new node")
    a = ap.parse_args(argv)
    levels = [int(s) for s in a.levels.split(",")]
    sweeps = [int(s) for s in a.sweeps.split(",")]
    assert len(levels) == len(sweeps)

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
    init = []
    if a.init:
        fpath, arm_, sample_ = a.init.split(":")
        P_ = next(p for p in json.loads(Path(fpath).read_text())["paths"] if p["arm"] == arm_ and p["sample"] == int(sample_))
        init = [enc(t) for t in P_["texts"]]
    L = max([len(A), len(B)] + [len(t) for t in init])
    nl = enc("\n")[0]
    A, B = A + [nl] * (L - len(A)), B + [nl] * (L - len(B))
    init = [t + [nl] * (L - len(t)) for t in init]
    dec = lambda ids: tok.decode(ids).rstrip()

    def E(chain):
        """Unit mean of block `layer`'s output over the passage, for a list of token lists; (n, d)."""
        out = []
        for i in range(0, len(chain), a.batch):
            x = torch.tensor([bos + c for c in chain[i:i + a.batch]], device=dev)
            with torch.no_grad():
                h = lat.capture(model, wte[x], a.layer, embeds=True)[:, P:].float().mean(1)
            out.append(F.normalize(h, dim=-1))
        return torch.cat(out)

    g_m = torch.Generator().manual_seed(77)
    perm = torch.randperm(L, generator=g_m)
    masks = [perm[i::5].to(dev) for i in range(5)]      # five disjoint 20% masks: every position scored exactly once

    def V(chain):
        """Mean surprise (nats per token) of LLaDA guessing the same blanked positions in every text; (n,)."""
        out = []
        for i in range(0, len(chain), a.batch):
            x = torch.tensor([bos + c for c in chain[i:i + a.batch]], device=dev)
            tot = torch.zeros(x.shape[0], device=dev)
            for m in masks:
                xm = x.clone()
                xm[:, P + m] = MASK_ID
                with torch.no_grad():
                    lp = torch.log_softmax(model(xm).logits[:, P + m].float(), -1)
                tot += -lp.gather(-1, x[:, P + m, None])[..., 0].mean(1)
            out.append(tot / len(masks))
        return torch.cat(out)

    def guide_step(x, logits, masked, targets):
        """Pull on the masked positions toward each row's target (soft tokens, embedding-space score, top-k)."""
        z = logits[masked].masked_fill(torch.isinf(logits[masked]), -1e4)
        soft = (torch.softmax(z, -1).to(wte.dtype) @ wte).detach().requires_grad_(True)
        with torch.enable_grad():
            emb = wte[x].clone()
            emb[masked] = soft
            e = F.normalize(lat.capture(model, emb, a.layer, embeds=True)[:, P:].float().mean(1), dim=-1)
            loss = (e - targets).pow(2).sum()
            (ge,) = torch.autograd.grad(loss, soft)
        g = (ge.to(wte.dtype) @ wte.T).float()
        keep = torch.zeros_like(g, dtype=torch.bool)
        keep.scatter_(1, z.topk(min(a.topk, z.shape[-1]), -1).indices, True)
        gk = g.masked_fill(~keep, float("nan"))
        mu = torch.nanmean(gk, -1, keepdim=True)
        sd = torch.sqrt(torch.nanmean((gk - mu) ** 2, -1, keepdim=True)).clamp_min(1e-12)
        return torch.where(keep, (g - mu) / sd, torch.zeros_like(g))

    def propose(rows, targets, frac, gen, block=32):
        """Erase each row's least settled tokens and refill them, one token per step, pulled toward its target."""
        x = torch.tensor([bos + c for c in rows], device=dev)
        n, T = x.shape
        ar = torch.arange(n, device=dev)
        with torch.no_grad():
            lp = torch.log_softmax(model(x).logits[:, P:].float(), -1)
        cur = lp.gather(-1, x[:, P:, None])[..., 0] + 0.5 * torch.rand((n, L), generator=gen).to(dev)
        del lp
        k = max(1, int(round(frac * L)))
        idx = cur.topk(k, dim=1, largest=False).indices
        x[ar[:, None], P + idx] = MASK_ID
        pos = torch.arange(T, device=dev)[None]
        while (x == MASK_ID).any():
            masked = x == MASK_ID
            with torch.no_grad():
                logits = model(x).logits.float()
            logits[..., banned] = float("-inf")
            lm = logits[masked]
            if a.lam > 0:
                lm = lm - a.lam * guide_step(x, logits, masked, targets)
            del logits
            u = torch.rand(lm.shape, generator=gen).to(dev).clamp(1e-10, 1)
            x0 = (lm - torch.log(-torch.log(u))).argmax(-1)
            conf = torch.softmax(lm, -1).gather(-1, x0[:, None])[:, 0]
            C = torch.full(masked.shape, -1e9, device=dev)
            C[masked] = conf
            X0 = torch.zeros_like(x)
            X0[masked] = x0
            first = masked.float().argmax(1)
            lo = P + ((first - P) // block) * block
            elig = masked & (pos >= lo[:, None]) & (pos < lo[:, None] + block)
            i = torch.where(elig, C, torch.full_like(C, -1e9)).argmax(1)
            has = masked.any(1)
            r = ar[has]
            x[r, i[has]] = X0[r, i[has]]
        return [row[P:] for row in x.tolist()]

    writer = None
    if a.refine == "writer":
        from mlx_lm import generate as mlx_generate, load as mlx_load
        from mlx_lm.sample_utils import make_sampler
        wm, wt = mlx_load(WRITER)
        writer = lambda msg: mlx_generate(wm, wt, prompt=wt.apply_chat_template([{"role": "user", "content": msg}],
                                                                               add_generation_prompt=True, tokenize=False),
                                          max_tokens=2 * L + 40, sampler=make_sampler(temp=0.8), verbose=False)
    wlog = None

    def written(p_ids, q_ids, w, Ep, Eq, s2_new, where):
        """The writer's node between p and q: k drafts, the fitting one with the lowest node objective; None if none fits."""
        p, q = dec(p_ids), dec(q_ids)
        drafts = [clean_poem(writer(writer_prompt(p, q, w))) for _ in range(a.writer_k)]
        ids = [enc(d) for d in drafts]
        fits = [0 < len(x) <= L for x in ids]
        rows = [x + [nl] * (L - len(x)) if f else list(p_ids) for x, f in zip(ids, fits)]
        Ec_, Vc_ = E(rows), V(rows)
        m = (1 - w) * Ep + w * Eq
        scores = [float((Ec_[i] - m).pow(2).sum() / s2_new + a.beta * Vc_[i]) if fits[i] else None for i in range(len(rows))]
        kept = pick_written(drafts, fits, scores)
        wlog.write(json.dumps({**where, "w": round(w, 4), "drafts": drafts, "tokens": [len(x) for x in ids], "fits": fits,
                               "scores": [round(s, 4) if s is not None else None for s in scores], "kept": kept,
                               "copy": (same_words(drafts[kept], p) or same_words(drafts[kept], q)) if kept is not None else None},
                              ensure_ascii=False) + "\n")
        wlog.flush()
        return rows[kept] if kept is not None else None

    def refine(chain, n_new, gen, Eold=None, s2old=None, where=None):
        """Resample the chain at n_new intervals; a node between two old nodes is their token-wise crossfade, or with
        --refine writer a poem the writer drafts between them (the crossfade if no draft fits)."""
        n_old = len(chain) - 1
        if n_new == n_old:
            return [list(c) for c in chain]
        new = [list(chain[0])]
        for j in range(1, n_new):
            t = j / n_new * n_old
            i, w = int(t), t - int(t)
            if w < 1e-9:
                new.append(list(chain[i]))
                continue
            u = torch.rand(L, generator=gen)
            node = None
            if writer is not None and Eold is not None:
                node = written(chain[i], chain[i + 1], w, Eold[i], Eold[i + 1], s2old * (n_old / n_new) ** 2,
                               {**(where or {}), "level": n_new, "node": j, "between": [i, i + 1]})
            new.append(node if node is not None else [chain[i + 1][p] if u[p] < w else chain[i][p] for p in range(L)])
        new.append(list(chain[-1]))
        return new

    def stats(Ec, Vc, s2):
        d = (Ec[1:] - Ec[:-1]).norm(dim=-1)
        m = (Ec[:-2] + Ec[2:]) / 2
        N = len(Ec) - 1
        return {"N": N, "J": float(d.pow(2).sum() / (2 * s2) + a.beta * Vc[1:-1].sum()), "s2": s2,
                "nll": [round(float(v), 3) for v in Vc[1:-1]], "nd": float(N * d.pow(2).sum()), "length": float(d.sum()), "max_step": float(d.pow(2).max()),
                "resid": float((Ec[1:-1] - m).pow(2).sum()), "steps": [round(float(s), 5) for s in d.pow(2)]}

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "L": L, "pair": a.pair, "names": [nameA, nameB], "init": a.init,
                                                     "A": dec(A), "B": dec(B), "started": time.strftime("%FT%T%z")},
                                                    indent=1, ensure_ascii=False))

    for seed in [int(s) for s in a.seeds.split(",")]:
        for arm in a.arms.split(","):
            log = out / f"{arm}-s{seed}.jsonl"
            if log.exists() and any(l.startswith('{"final": true') for l in log.read_text().splitlines()):
                continue
            torch.manual_seed(seed)
            gen = torch.Generator().manual_seed(seed)
            if arm == "multigrid":
                plan = list(zip(levels, sweeps))
            else:
                updates = sum((n - 1) * s for n, s in zip(levels, sweeps))       # same node updates as multigrid
                plan = [(levels[-1], max(1, round(updates / (levels[-1] - 1))))]
            f = log.open("w")
            if writer is not None:
                import mlx.core as mx
                mx.random.seed(seed)
                wlog = (out / f"writer-s{seed}.jsonl").open("w")
            t0 = time.time()
            chain = [A] + init + [B] if init else [A, B]
            sweep_no = 0
            Ec = s2 = None
            for n_int, n_sw in plan:
                chain = refine(chain, n_int, torch.Generator().manual_seed(1000 * seed + n_int), Ec, s2, {"seed": seed, "arm": arm})
                Ec, Vc = E(chain), V(chain)
                s2 = float((Ec[1:] - Ec[:-1]).pow(2).sum(-1).mean())
                texts = [dec(c) for c in chain[1:-1]]
                row = {"seed": seed, "arm": arm, "level": n_int, "sweep": 0, "global": sweep_no, "acc": None,
                       "changed": None, **stats(Ec, Vc, s2), "texts": texts}
                if n_int == plan[0][0] or n_sw == 0:
                    row["ppl"] = [round(judge.ppl(t), 2) for t in texts]
                f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                for s in range(1, n_sw + 1):
                    frac = a.frac_hi + (a.frac_lo - a.frac_hi) * (s - 1) / max(1, n_sw - 1)
                    acc = tried = changed = 0
                    for colour in (1, 0):
                        nodes = [k for k in range(1, n_int) if k % 2 == colour]
                        if not nodes:
                            continue
                        mids = torch.stack([(Ec[k - 1] + Ec[k + 1]) / 2 for k in nodes])
                        props = []
                        for i in range(0, len(nodes), a.batch):
                            sub = nodes[i:i + a.batch]
                            props += propose([chain[k] for k in sub], F.normalize(mids[i:i + a.batch], dim=-1), frac, gen)
                        Ep, Vp = E(props), V(props)
                        old = (Ec[nodes] - mids).pow(2).sum(-1) / s2 + a.beta * Vc[nodes]
                        new = (Ep - mids).pow(2).sum(-1) / s2 + a.beta * Vp
                        for j, k in enumerate(nodes):
                            tried += 1
                            if float(new[j]) < float(old[j]):
                                acc += 1
                                changed += sum(p != q for p, q in zip(props[j], chain[k]))
                                chain[k] = props[j]
                                Ec[k] = Ep[j]
                                Vc[k] = Vp[j]
                    sweep_no += 1
                    texts = [dec(c) for c in chain[1:-1]]
                    row = {"seed": seed, "arm": arm, "level": n_int, "sweep": s, "global": sweep_no, "frac": round(frac, 3),
                           "acc": acc / max(1, tried), "changed": changed / (max(1, n_int - 1) * L), **stats(Ec, Vc, s2), "texts": texts}
                    if s == n_sw:
                        row["ppl"] = [round(judge.ppl(t), 2) for t in texts]
                    f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                    print(f"  {arm} s{seed} N={n_int} sweep {s}/{n_sw} J={row['J']:.3f} N*D={row['nd']:.4f} nll={sum(row['nll']) / len(row['nll']):.2f} "
                          f"acc={row['acc']:.2f} {time.time() - t0:.0f}s", flush=True)
            f.write(json.dumps({"final": True, "secs": round(time.time() - t0)}) + "\n")
            f.close()
            if wlog is not None:
                wlog.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
