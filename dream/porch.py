"""Agent: Plover (Claude Code) · 2026-12-02 · design by Furrow (Opus 4.6), relayed by Fool

The porch matrix: does something answering back prevent a dream's collapse?

Furrow's thesis: the difference between the long sit's kitchen (varied for 1,000 rounds) and its falling dream
(frozen by round 112) is whether something answers back. The long sit already leans that way: kitchen addresses
"you" in all 1,001 rounds and the empty sit addresses 您 in all 1,001, and both kept their variety; falling never
addresses anyone and froze, lying awake did so in 17 rounds of 1,001 and sank (distinct-2 .87 → .54). That is a
correlation, and the addressed two are the assistant frame. This is the test.

Every sit starts from its seed (as dream/sit.py) and runs --rounds rounds, 2 sampling seeds, under one of:
  solo       as the long sit: 25% least-settled re-masked, no pull
  companion  a companion passage sits before the dream as context for the whole sit, first fill included, never
             re-masked. It names no "you", so a "you" in the dream is not copied from it.
  loopmask   every round, blank each repeat of a 3-gram after its first occurrence (Furrow: the dzogchen
             intervention, "don't grasp" as "don't loop"); with no repeats, the least settled 25% as solo
  both       companion and loopmask
  foxes      each round 4 foxes, each blanking its own random 25%, refilling at temperature 1.0; the judge picks:
               entropy     distinct-2 (kitchen, falling; Furrow's dzogchen judge)
               relational  count of you / your / we / us / our / 你 / 您 / 我们 (lying awake; Furrow's Yalom judge)
               porch       novelty × memory: share of content words new since the last round, times share of the
                           first fill's content words still present (empty; remembers and generates)
A seed may be marked unjudged (Furrow: the grief seed is witnessed, not optimized): it runs without foxes.

Per round: text, distinct-2, perplexity, second-person and first-plural counts, novelty, memory, and whether the
text was seen before. Streams to runs/<run-id>/porch.jsonl.

  python3 -m dream.porch --run-id porch-1 [--seeds kitchen,falling,lying_awake,empty --extra-seed grief=FILE]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from pathlib import Path

from dream.flow import content_words, denoise_guided, remask_locked
from dream.latent import Latent
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers
from dream.sit import distinct2, seeds as sit_seeds

COMPANION = ("A friend sits down nearby and stays. \"I'm here,\" she says. \"Tell me what's happening.\"")
JUDGE = {"kitchen": "entropy", "falling": "entropy", "lying_awake": "relational", "empty": "porch"}
SECOND = re.compile(r"\b(you|your|yours|you're|yourself)\b")
PLURAL = re.compile(r"\b(we|us|our|ours|we're|ourselves)\b")


def relational(text):
    t = text.lower()
    return len(SECOND.findall(t)) + len(PLURAL.findall(t)) + text.count("你") + text.count("您") + text.count("我们")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--seeds", default="kitchen,falling,lying_awake,empty")
    ap.add_argument("--extra-seed", action="append", default=[], help="name=file (unjudged: no foxes arm)")
    ap.add_argument("--arms", default="solo,companion,loopmask,both,foxes")
    ap.add_argument("--samples", default="0,1")
    ap.add_argument("--rounds", type=int, default=100)
    ap.add_argument("--renoise", type=float, default=0.25)
    ap.add_argument("--foxes", type=int, default=4)
    ap.add_argument("--gen-len", type=int, default=64)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    import torch
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    from dream.overseer import Overseer
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    banned = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    judge = Overseer("watch")
    prefix = tok(tok.bos_token or "", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
    comp = tok(COMPANION + "\n\n", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)

    texts = sit_seeds()
    seeds = {n: texts[n] for n in a.seeds.split(",") if n}
    unjudged = set()
    for spec in a.extra_seed:
        name, path = spec.split("=", 1)
        seeds[name] = Path(path).read_text().strip()
        unjudged.add(name)

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "device": dev, "companion": COMPANION, "judges": JUDGE,
                                                    "unjudged": sorted(unjudged), "started": time.strftime("%FT%T%z")}, indent=1))
    log = out / "porch.jsonl"
    done = {(r["seed"], r["arm"], r["sample"]) for r in map(json.loads, log.read_text().splitlines()) if r.get("final")} if log.exists() else set()
    f = log.open("a")

    def loopmask(x, Pd, gen):
        ids = x[0, Pd:].tolist()
        first, pick = {}, set()
        for i in range(len(ids) - 2):
            g = tuple(ids[i:i + 3])
            if g in first:
                pick.update((i, i + 1, i + 2))
            else:
                first[g] = i
        if not pick:
            remask_locked(torch, model, x, Pd, a.renoise, gen, [])
            return
        x[0, Pd + torch.tensor(sorted(pick), device=x.device)] = MASK_ID

    def randmask(x, Pd, gen):
        n = x.shape[1] - Pd
        pick = torch.randperm(n, generator=gen)[: max(1, int(round(a.renoise * n)))]
        x[0, Pd + pick.to(x.device)] = MASK_ID

    for name, seed_text in seeds.items():
        arms = [x for x in a.arms.split(",") if not (x == "foxes" and name in unjudged)]
        for sample in [int(s) for s in a.samples.split(",")]:
            for arm in arms:
                if (name, arm, sample) in done:
                    continue
                torch.manual_seed(sample)
                gen = torch.Generator().manual_seed(sample)
                with_comp = arm in ("companion", "both")
                ctx = torch.cat([prefix, comp], 1) if with_comp else prefix
                Pd = ctx.shape[1]
                ids = tok(seed_text, add_special_tokens=False).input_ids[: a.gen_len] if seed_text else []
                x = torch.cat([ctx, torch.tensor([ids + [MASK_ID] * (a.gen_len - len(ids))], device=dev)], 1)
                denoise_guided(torch, model, lat, wte, x, Pd, a.temperature, gen, banned, None, 0, 1)
                start_words = content_words(tok.decode(x[0, Pd:].tolist()))
                prev_words, seen, t0 = set(start_words), {}, time.time()

                def score(xx):
                    ids_ = xx[0, Pd:].tolist()
                    text_ = tok.decode(ids_)
                    w = content_words(text_)
                    nov = len(w - prev_words) / max(1, len(w))
                    mem = len(w & start_words) / max(1, len(start_words))
                    return ids_, text_, w, nov, mem

                for rnd in range(-1, a.rounds):
                    if rnd >= 0:
                        if arm == "foxes":
                            best = None
                            for _f in range(a.foxes):
                                xc = x.clone()
                                randmask(xc, Pd, gen)
                                denoise_guided(torch, model, lat, wte, xc, Pd, a.temperature, gen, banned, None, 0, 1)
                                ids_, text_, w, nov, mem = score(xc)
                                kind = JUDGE[name]
                                val = distinct2(ids_) if kind == "entropy" else relational(text_) if kind == "relational" else nov * mem
                                if best is None or val > best[0]:
                                    best = (val, xc)
                            x = best[1]
                        else:
                            if arm in ("loopmask", "both"):
                                loopmask(x, Pd, gen)
                            else:
                                remask_locked(torch, model, x, Pd, a.renoise, gen, [])
                            denoise_guided(torch, model, lat, wte, x, Pd, a.temperature, gen, banned, None, 0, 1)
                    ids_, text, w, nov, mem = score(x)
                    h = hashlib.sha1(text.encode()).hexdigest()
                    t = text.lower()
                    row = {"seed": name, "arm": arm, "sample": sample, "round": rnd, "text": text, "distinct2": distinct2(ids_),
                           "ppl": round(judge.ppl(text), 2), "you": len(SECOND.findall(t)) + text.count("你") + text.count("您"),
                           "we": len(PLURAL.findall(t)) + text.count("我们"), "novelty": round(nov, 3), "memory": round(mem, 3),
                           "seen_at": seen.get(h)}
                    seen.setdefault(h, rnd)
                    prev_words = w
                    f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                print(f"  {name} {arm} s{sample}: d2 {row['distinct2']} you {row['you']} ppl {row['ppl']} "
                      f"{(time.time() - t0) / (a.rounds + 1):.1f}s/round | {text[:90]!r}", flush=True)
                f.write(json.dumps({"seed": name, "arm": arm, "sample": sample, "final": True}) + "\n"); f.flush()
    f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
