"""Agent: Plover (Claude Code) · 2026-12-10 · writes only to runs/

Steering as a boundary-value problem: the path between two fixed texts.

The pull (flow.py) is a gradient flow with one end fixed: it moves a text toward a target. Here both ends are fixed and
we ask for the path between them, in LLaDA's own layer-24 space. Endpoints: "Jabberwocky" (Carroll, 1871) and "The Goose
and the Common" (anonymous, attested 1810), both public domain and both in rhymed quatrains, so the path is mostly
about content: invented nonsense to a political epigram about enclosure. Each is trimmed to the same token length.

A chain of K intermediate texts x_1 .. x_K sits between x_0 (Jabberwocky) and x_{K+1} (the Goose), started as a
crossfade: position by position, x_k takes the Goose's token with probability k/(K+1), else Jabberwocky's. Three arms:
  crossfade  the start, untouched (reported once)
  refill     each round, forget the least settled 25% of every intermediate text and refill it, unguided
             (the fair baseline: both arms become fluent; only the pull differs)
  string     the same, but each refill is pulled toward the normalized average of its neighbours' layer-24 states
             (a string method / nudged elastic band run with erase-and-refill; endpoints never change)

Lift E(x) = unit mean of block 24's output over the passage (flow.lifted). Per round, for the whole chain: the action
sum_k |E(x_{k+1}) - E(x_k)|^2, the largest single step, the spacing, and every text's perplexity under a separate AR
model (Qwen2.5-7B, MLX). Pitfalls this design answers are in research_notes (free-time note 2).

Predictions (2026-12-10, before the first run):
  B1  the string arm lowers total action below the refill arm by at least 15% by the last round, in at least 2 of 3 seeds
  B2  ... and lowers the largest single step too (else the chain is cheating by collapsing onto the endpoints)
  B3  the string arm's mean perplexity is no worse than 1.2 x the refill arm's
  B4  in the string arm, a reader can order the intermediate texts: blind read later, against the chain order
  B5  (added before the first run, after Astra's suggestion of a Fisher pullback metric) the string arm also lowers the
      *predictive* action, sum over neighbours of the symmetric KL between LLaDA's predictions for the same blanked
      positions, below the refill arm. If layer-24 action falls but predictive action does not, the pull is straightening
      a pooled summary, not the texts as the model reads them.

  python3 -m dream.bvp --run-id bvp-1 [--arms refill,string --seeds 0,1,2 --k 6 --rounds 30]
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from dream.flow import denoise_guided, lifted, remask_locked
from dream.latent import Latent
from dream.llada import MODEL, find_blocks, patch_transformers

JABBERWOCKY = """'Twas brillig, and the slithy toves
Did gyre and gimble in the wabe:
All mimsy were the borogoves,
And the mome raths outgrabe.

"Beware the Jabberwock, my son!
The jaws that bite, the claws that catch!
Beware the Jubjub bird, and shun
The frumious Bandersnatch!"

He took his vorpal sword in hand;
Long time the manxome foe he sought,
So rested he by the Tumtum tree
And stood awhile in thought.

And, as in uffish thought he stood,
The Jabberwock, with eyes of flame,
Came whiffling through the tulgey wood,
And burbled as it came!"""

GOOSE = """The law locks up the man or woman
Who steals the goose from off the common
But leaves the greater villain loose
Who steals the common from the goose.

The law demands that we atone
When we take things we do not own
But leaves the lords and ladies fine
Who take things that are yours and mine.

The poor and wretched don't escape
If they conspire the law to break;
This must be so but they endure
Those who conspire to make the law.

The law locks up the man or woman
Who steals the goose from off the common
And geese will still a common lack
Till they go and steal it back."""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--arms", default="refill,string")
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--k", type=int, default=6, help="intermediate texts")
    ap.add_argument("--rounds", type=int, default=30)
    ap.add_argument("--renoise", type=float, default=0.25)
    ap.add_argument("--lam", type=float, default=2.0)
    ap.add_argument("--layer", type=int, default=24)
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    import torch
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
    eos = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    enc = lambda s: tok(s, add_special_tokens=False).input_ids
    judge = Overseer("watch")
    P = len(bos)

    A, B = enc(JABBERWOCKY), enc(GOOSE)
    L = min(len(A), len(B))
    A, B = A[:L], B[:L]

    def E(ids):
        with torch.no_grad():
            x = torch.tensor([bos + ids], device=dev)
            return lifted(torch, lat, model, wte[x], P, a.layer)

    def kl_action(chain, gen, n_masks=4, frac=0.15):
        """Predictive path energy: blank the same positions in every text, compare LLaDA's predictions for them."""
        from dream.llada import MASK_ID
        tot, per = 0.0, []
        masks = [torch.randperm(L, generator=gen)[:max(1, int(frac * L))] for _ in range(n_masks)]
        with torch.no_grad():
            preds = []
            for c in chain:
                lps = []
                for m in masks:
                    x = torch.tensor([bos + c], device=dev)
                    x[0, P + m.to(dev)] = MASK_ID
                    lps.append(torch.log_softmax(model(x).logits[0, P + m.to(dev)].float(), -1))
                preds.append(lps)
            for i in range(len(chain) - 1):
                d = 0.0
                for a_, b_ in zip(preds[i], preds[i + 1]):
                    pa, pb = a_.exp(), b_.exp()
                    d += float(((pa * (a_ - b_)).sum(-1) + (pb * (b_ - a_)).sum(-1)).mean()) / 2
                per.append(d / len(masks)); tot += per[-1]
        return tot, per

    def chain_stats(chain):
        es = [E(c) for c in chain]
        steps = [float((es[i + 1] - es[i]).pow(2).sum()) for i in range(len(es) - 1)]
        return es, steps

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "L": L, "A": tok.decode(A), "B": tok.decode(B),
                                                     "started": time.strftime("%FT%T%z")}, indent=1, ensure_ascii=False))

    for seed in [int(s) for s in a.seeds.split(",")]:
        g0 = torch.Generator().manual_seed(seed)
        start = []
        for k in range(1, a.k + 1):
            t = k / (a.k + 1)
            u = torch.rand(L, generator=g0)
            start.append([B[i] if u[i] < t else A[i] for i in range(L)])
        cf = out / f"crossfade-s{seed}.jsonl"
        if not cf.exists():
            chain = [A] + start + [B]
            _, steps = chain_stats(chain)
            texts = [tok.decode(c) for c in start]
            kla, klp = kl_action(chain, torch.Generator().manual_seed(100 + seed))
            cf.write_text(json.dumps({"seed": seed, "round": 0, "action": sum(steps), "max_step": max(steps), "steps": steps,
                                      "kl_action": kla, "kl_steps": klp,
                                      "ppl": [round(judge.ppl(t), 2) for t in texts], "texts": texts}, ensure_ascii=False) + "\n")
        for arm in a.arms.split(","):
            log = out / f"{arm}-s{seed}.jsonl"
            if log.exists() and any(l.startswith('{"final": true') for l in log.read_text().splitlines()):
                continue
            torch.manual_seed(seed)
            gen = torch.Generator().manual_seed(seed)
            chain = [A] + [list(c) for c in start] + [B]
            f = log.open("w")
            t0 = time.time()
            for rnd in range(1, a.rounds + 1):
                es = [E(c) for c in chain] if arm == "string" else None
                new = []
                for k in range(1, a.k + 1):
                    x = torch.tensor([bos + chain[k]], device=dev)
                    remask_locked(torch, model, x, P, a.renoise, gen, [])
                    guide = None
                    if arm == "string":
                        target = torch.nn.functional.normalize(es[k - 1] + es[k + 1], dim=0)   # midpoint on the sphere
                        guide = (target, 1.0, a.layer, "embed", 64)
                    denoise_guided(torch, model, lat, wte, x, P, 1.0, gen, eos, guide, a.lam if guide else 0, 1)
                    new.append(x[0, P:].tolist())
                chain = [A] + new + [B]                      # Jacobi update: every text saw the same neighbours
                _, steps = chain_stats(chain)
                row = {"seed": seed, "arm": arm, "round": rnd, "action": sum(steps), "max_step": max(steps), "steps": steps}
                if rnd % 5 == 0 or rnd == a.rounds:
                    texts = [tok.decode(c) for c in new]
                    kla, klp = kl_action(chain, torch.Generator().manual_seed(100 + seed))   # same masks every time
                    row.update(texts=texts, ppl=[round(judge.ppl(t), 2) for t in texts], kl_action=kla, kl_steps=klp)
                f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                print(f"  {arm} s{seed} r{rnd} action={sum(steps):.4f} max={max(steps):.4f} "
                      f"{(time.time() - t0) / rnd:.0f}s/round", flush=True)
            f.write(json.dumps({"final": True, "secs": round(time.time() - t0)}) + "\n")
            f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
