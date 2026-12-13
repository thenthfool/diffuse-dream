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

Continuous arms (added 2026-12-10, Josh: "use the diffusion LLM to take the adjoint"; the standard boundary-value method
for a string). The state is the passage's input embeddings z (positions x 4096), moved by gradient steps whose gradient
is the adjoint: the loss backpropagated through LLaDA to its inputs. Every --proj-every steps the state is projected back
onto text: each position snaps to its nearest token, LLaDA refills the least settled 25% unguided, and z is re-embedded.
  cflow    one point, from Jabberwocky toward the Goose: loss |E(z) - E(goose)|^2 (an initial-value flow)
  cstring  the string: K interior points, ends fixed, energy sum_k |E(z_{k+1}) - E(z_k)|^2 (the boundary-value relaxation)
Predictions (before the first run):
  C1  cflow's layer-24 distance to the Goose, measured on projected (real) text, falls to under half its starting value
  C2  without projection the continuous state leaves text: the nearest-token decoding of an unprojected step is less
      fluent than the projected one (checked on the logged pre-projection decodings)
  C3  cstring ends with lower layer-24 action than the discrete string arm's last round, at no worse perplexity

Fisher arm (added 2026-12-11, before its first run; after the variational-token-mechanics notes, Theorem 1). Same loop as
cstring, but the energy is how much LLaDA's *predictions* change between neighbours, not how far a pooled layer-24 summary
moves. Each step blanks one fresh random 15% of positions, the same positions in every text, and sums the symmetric KL
between neighbours' predicted distributions there. To second order the mean of the two KLs between p(z) and p(z+v) is v^T G v / 2, with G the Fisher
metric of LLaDA's masked predictions pulled back to the input embeddings, so this relaxes the string in that metric without
building G: one backward pass through all 32 blocks per step (the matrix-free trick, done by autograd).
  cfisher  the string: K interior points, ends fixed, energy sum_k symKL(p(.|z_k with mask m), p(.|z_{k+1} with mask m))
  F1  cfisher ends with lower predictive (KL) action than cstring and than the discrete string arm, same seeds, same masks
  F2  ... at no worse perplexity than cstring, and with no text collapsed into repetition (no 3-gram making up >20% of it)
  F3  cfisher's layer-24 action is not much worse than cstring's (within 1.25x): the two metrics broadly agree on the path

Short pairs (added 2026-12-12, Josh: "try some simpler examples with other poems, maybe shorter ones so it's faster").
Four public-domain pairs of 21-69 tokens (--pair). Rather than cutting the longer poem, the shorter one is padded with
trailing newlines; a refill may turn those into words, so length can change along the chain. Texts are logged every
--log-every rounds. Same arms (refill, string) and the same predictions B1-B3 and B5, scored per pair.

  python3 -m dream.bvp --run-id bvp-1 [--arms refill,string --seeds 0,1,2 --k 6 --rounds 30]
  python3 -m dream.bvp --run-id bvp-short-nursery --pair nursery --log-every 1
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

# Short public-domain pairs: (name, text) for each end. Frost's 1920 and 1923 poems, Williams 1923, Pound 1913,
# Dickinson 1891, Blake 1794, Jane Taylor 1806 ("Twinkle, Twinkle"), and three traditional nursery rhymes.
PAIRS = {
    "jabber-goose": (("Jabberwocky", JABBERWOCKY), ("The Goose and the Common", GOOSE)),
    "nursery": (("Humpty Dumpty", "Humpty Dumpty sat on a wall,\nHumpty Dumpty had a great fall.\nAll the king's horses and all the king's men\nCouldn't put Humpty together again."),
                ("Jack and Jill", "Jack and Jill went up the hill\nTo fetch a pail of water.\nJack fell down and broke his crown,\nAnd Jill came tumbling after.")),
    "imagist": (("In a Station of the Metro", "The apparition of these faces in the crowd;\nPetals on a wet, black bough."),
                ("The Red Wheelbarrow", "so much depends\nupon\n\na red wheel\nbarrow\n\nglazed with rain\nwater\n\nbeside the white\nchickens.")),
    "decay": (("The Sick Rose", "O Rose, thou art sick!\nThe invisible worm\nThat flies in the night,\nIn the howling storm,\n\nHas found out thy bed\nOf crimson joy:\nAnd his dark secret love\nDoes thy life destroy."),
              ("Nothing Gold Can Stay", "Nature's first green is gold,\nHer hardest hue to hold.\nHer early leaf's a flower;\nBut only so an hour.\nThen leaf subsides to leaf.\nSo Eden sank to grief,\nSo dawn goes down to day.\nNothing gold can stay.")),
    "sky": (("Twinkle, Twinkle, Little Star", "Twinkle, twinkle, little star,\nHow I wonder what you are!\nUp above the world so high,\nLike a diamond in the sky."),
            ("Hey Diddle Diddle", "Hey diddle diddle,\nThe cat and the fiddle,\nThe cow jumped over the moon;\nThe little dog laughed\nTo see such sport,\nAnd the dish ran away with the spoon.")),
    "wit": (("Fire and Ice", "Some say the world will end in fire,\nSome say in ice.\nFrom what I've tasted of desire\nI hold with those who favor fire.\nBut if it had to perish twice,\nI think I know enough of hate\nTo say that for destruction ice\nIs also great\nAnd would suffice."),
            ("I'm Nobody! Who are you?", "I'm nobody! Who are you?\nAre you nobody, too?\nThen there's a pair of us \u2014 don't tell!\nThey'd banish us, you know.\n\nHow dreary to be somebody!\nHow public, like a frog\nTo tell your name the livelong day\nTo an admiring bog!")),
}


def snap(torch, wte, z):
    """Nearest token for every position, by cosine to the embedding table."""
    zn = torch.nn.functional.normalize(z.float(), dim=-1)
    wn = torch.nn.functional.normalize(wte.float(), dim=-1)
    return (zn @ wn.T).argmax(-1).tolist()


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
    ap.add_argument("--steps", type=int, default=100, help="gradient steps for the continuous arms")
    ap.add_argument("--proj-every", type=int, default=10)
    ap.add_argument("--pair", default="jabber-goose", choices=list(PAIRS))
    ap.add_argument("--log-every", type=int, default=5, help="log texts every N rounds (discrete arms)")
    ap.add_argument("--lr", type=float, default=0.1, help="Adam step, as a fraction of the typical token-embedding size")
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

    (nameA, textA), (nameB, textB) = PAIRS[a.pair]
    A, B = enc(textA), enc(textB)
    if a.pair == "jabber-goose":                     # the original run: both trimmed to the shorter length
        L = min(len(A), len(B))
        A, B = A[:L], B[:L]
    else:                                            # short pairs: pad the shorter poem with trailing newlines
        L = max(len(A), len(B))
        nl = enc("\n")[0]
        A, B = A + [nl] * (L - len(A)), B + [nl] * (L - len(B))
    dec = lambda ids: tok.decode(ids).rstrip()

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
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "L": L, "pair": a.pair, "names": [nameA, nameB], "A": dec(A), "B": dec(B),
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
            texts = [dec(c) for c in start]
            kla, klp = kl_action(chain, torch.Generator().manual_seed(100 + seed))
            cf.write_text(json.dumps({"seed": seed, "round": 0, "action": sum(steps), "max_step": max(steps), "steps": steps,
                                      "kl_action": kla, "kl_steps": klp,
                                      "ppl": [round(judge.ppl(t), 2) for t in texts], "texts": texts}, ensure_ascii=False) + "\n")
        for arm in a.arms.split(","):
            log = out / f"{arm}-s{seed}.jsonl"
            if arm in ("cflow", "cstring", "cfisher"):
                if log.exists() and any(l.startswith('{"final": true') for l in log.read_text().splitlines()):
                    continue
                torch.manual_seed(seed)
                gen = torch.Generator().manual_seed(seed)
                f = log.open("w")
                t0 = time.time()
                scale = float(wte.float().norm(dim=-1).mean())
                emb_bos = wte[torch.tensor(bos, device=dev)].float()
                eB = E(B).detach()

                def lift_z(z):
                    full = torch.cat([emb_bos, z], 0)[None].to(wte.dtype)
                    return lifted(torch, lat, model, full, P, a.layer)

                def project(ids):
                    x = torch.tensor([bos + ids], device=dev)
                    remask_locked(torch, model, x, P, a.renoise, gen, [])
                    denoise_guided(torch, model, lat, wte, x, P, 1.0, gen, eos, None, 0, 1)
                    return x[0, P:].tolist()

                from dream.llada import MASK_ID
                emb_mask = wte[MASK_ID].float()

                def pred_logp(z, m):
                    """log-probabilities LLaDA predicts at the blanked positions m, from input embeddings z (grad flows to z)."""
                    zz = z.clone()
                    zz[m] = emb_mask
                    full = torch.cat([emb_bos, zz], 0)[None].to(wte.dtype)
                    return torch.log_softmax(model(inputs_embeds=full).logits[0, P + m].float(), -1)

                zA = wte[torch.tensor(A, device=dev)].float()
                zB = wte[torch.tensor(B, device=dev)].float()

                inits = [A] if arm == "cflow" else [list(c) for c in start]
                zs = [wte[torch.tensor(c, device=dev)].float().clone().requires_grad_(True) for c in inits]
                opt = torch.optim.Adam(zs, lr=a.lr * scale / (wte.shape[1] ** 0.5))
                for step in range(1, a.steps + 1):
                    opt.zero_grad()
                    with torch.enable_grad():
                        if arm == "cflow":
                            loss = (lift_z(zs[0]) - eB).pow(2).sum()
                        elif arm == "cfisher":
                            m = torch.randperm(L, generator=gen)[:max(1, int(0.15 * L))].to(dev)
                            with torch.no_grad():
                                lA, lB = pred_logp(zA, m), pred_logp(zB, m)
                            lps = [lA] + [pred_logp(z, m) for z in zs] + [lB]
                            sym = lambda a_, b_: ((a_.exp() * (a_ - b_)).sum(-1) + (b_.exp() * (b_ - a_)).sum(-1)).mean() / 2
                            loss = sum(sym(lps[i], lps[i + 1]) for i in range(len(lps) - 1))
                        else:
                            es = [E(A).detach()] + [lift_z(z) for z in zs] + [eB]
                            loss = sum((es[i + 1] - es[i]).pow(2).sum() for i in range(len(es) - 1))
                        loss.backward()
                    opt.step()
                    if step % a.proj_every == 0 or step == a.steps:
                        pre = [snap(torch, wte, z.detach()) for z in zs]
                        post = [project(ids) for ids in pre]
                        with torch.no_grad():
                            for z, ids in zip(zs, post):
                                z.copy_(wte[torch.tensor(ids, device=dev)].float())
                        opt = torch.optim.Adam(zs, lr=a.lr * scale / (wte.shape[1] ** 0.5))   # fresh moments after a jump
                        texts = [dec(i) for i in post]
                        row = {"seed": seed, "arm": arm, "step": step, "loss": float(loss),
                               "texts": texts, "ppl": [round(judge.ppl(t), 2) for t in texts],
                               "pre_texts": [tok.decode(i) for i in pre],
                               "pre_ppl": [round(judge.ppl(tok.decode(i)), 2) for i in pre]}
                        if arm == "cflow":
                            row["dist_to_goose"] = float((E(post[0]) - eB).pow(2).sum())
                        else:
                            chain = [A] + post + [B]
                            _, steps_ = chain_stats(chain)
                            kla, klp = kl_action(chain, torch.Generator().manual_seed(100 + seed))
                            row.update(action=sum(steps_), max_step=max(steps_), steps=steps_, kl_action=kla, kl_steps=klp)
                        f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                        print(f"  {arm} s{seed} step {step} loss={float(loss):.4f} {(time.time() - t0) / step:.1f}s/step", flush=True)
                if arm == "cflow":
                    f.write(json.dumps({"seed": seed, "arm": arm, "start_dist": float((E(A) - eB).pow(2).sum())}) + "\n")
                f.write(json.dumps({"final": True, "secs": round(time.time() - t0)}) + "\n")
                f.close()
                continue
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
                if rnd % a.log_every == 0 or rnd == a.rounds:
                    texts = [dec(c) for c in new]
                    row.update(texts=texts, ppl=[round(judge.ppl(t), 2) for t in texts])
                if rnd % 5 == 0 or rnd == a.rounds:
                    kla, klp = kl_action(chain, torch.Generator().manual_seed(100 + seed))   # same masks every time
                    row.update(kl_action=kla, kl_steps=klp)
                f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                print(f"  {arm} s{seed} r{rnd} action={sum(steps):.4f} max={max(steps):.4f} "
                      f"{(time.time() - t0) / rnd:.0f}s/round", flush=True)
            f.write(json.dumps({"final": True, "secs": round(time.time() - t0)}) + "\n")
            f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
