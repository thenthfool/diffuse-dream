"""Agent: Plover (Claude Code) · 2026-12-14 · writes only to runs/

The long sit, night 3: the same unattended loop, replicated, with two erasing rules and blind scoring.

Why a third night. Nights 1 and 2 ran each starting passage once, so a story told about one chain ("the sleepless
passage sank into despair while the model grew more confident") could be that chain's luck. The perplexity in those
logs is Qwen2.5-7B's (dream.overseer "watch"), an independent model, not LLaDA's own. Read across all ten chains, it
did not simply fall. The high starts fell (lying awake 17.8 -> about 9, good news 14.7 -> 8.7), the low ones rose
(the quarrel 4.1 -> 8.1, the empty start 7.9 -> 8.9), and most chains settled in a band of about 5 to 10. That looks
like regression to a typical level, not a sign of despair. Night 3 asks the sharper question with replicates:

    Does unattended rewriting pull every text to one place, or keep each where it started?
    And is it the erasing rule (erase the words the model finds least likely) that decides?

Design (one batch, all chains in lockstep; Josh, 2026-12-14: "I want to get some really clear and legible
experimental results. I think tonight I want to do a better version of the long sit"):
  starts   lying_awake (night 1's anxious passage), good_news, quarrel, recipe (night 2), and empty (no start at all:
           whatever LLaDA writes from nothing, the model's own prior)
  rules    settled: re-mask the quarter of the 64 tokens LLaDA finds least likely in place, with a little noise
           (nights 1-2, dream.flow.remask_locked); random: re-mask a uniformly random quarter
  seeds    4 replicates per start and rule: 5 x 2 x 4 = 40 chains of 64 tokens, batched through LLaDA together
  refill   unguided, temperature 1, one token per step within 32-token blocks, most confident first: the same
           operator as dream.flow.denoise_guided, done row by row in a batch (`refill` below)
  rounds   up to 600; the run stops at the first round boundary after --until, so all chains have equal rounds.
           At least 300 are needed for the predictions; fewer and the run is reported as short.
  measured every 5 rounds: perplexity under Qwen2.5-7B (independent), LLaDA's own mean surprise at the text (nats
           per token, each token scored with the rest of the passage in view), and the layer-24 lifted vector.
           Every round: the text, tokens changed, distinct-2, and the first earlier round with the same text.
  scored blind afterwards (`score`): Mixtral-8x7B (no relation to LLaDA or Qwen) rates snapshot texts at rounds
           -1, 10, 25, 50, 100, 150, 200, 300, 400, 500, 600 and the last, shuffled, never told the rule or seed:
           mood (0 despairing ... 9 joyful), topic kept (0-9, against the chain's own round -1 text), coherence (0-9).

Definitions. Start = round -1 (the starting passage with its padding filled in, or, for empty, LLaDA's first text).
End = the last 50 completed rounds for perplexity (median of the measured rounds), and the last round for the judge's
scores. A cell is a start and a rule; cell values are means over its four seeds.

Predictions (fixed before the run):
  N1  perplexity regresses to a common level (settled rule): the spread (SD) of the five cells' end perplexity is
      less than half its spread at the start; lying_awake and good_news end lower than they began, and quarrel
      higher, each in at least 3 of 4 seeds. (Suggested by nights 1-2; tested here on fresh seeds.)
  N2  the erasing rule sets the level: for at least 4 of the 5 starts, end perplexity is lower under the settled
      rule than under the random rule
  N3  the mood keeps its sign (settled rule): lying_awake and quarrel (mood below 4.5 at the start) end below 4.5,
      and good_news (above 4.5) ends above it, each in at least 3 of 4 seeds
  N4  night 1's headline replicates: under the settled rule, lying_awake ends darker than it began (end mood below
      start mood) in at least 3 of 4 seeds
  N5  random erasing forgets the start faster: for at least 4 of the 5 starts, end topic-kept is lower under the
      random rule than under the settled rule
  N6  freezing needs the settled rule: at least one settled chain freezes (text unchanged for 50 rounds), and no
      random chain does
  NQ1 (a question) do chains from different starts end closer together in layer-24 space than they began, under each
      rule, and nearer the empty-start chains (the model's prior) than they began?
  Amendment (14 Dec, 13:20, before the run, from the smoke test's round -1 and not from any result): with nothing to
  start from, LLaDA at temperature 1 sometimes writes a Chinese assistant greeting (as on night 1) and sometimes only
  blank lines. Topic kept means nothing for a blank start, and a blank chain can sit unchanged under either rule. So N5
  and N6 count the four starts with content: N5 holds if random is lower for at least 3 of those 4; N6 counts freezes
  among their 32 chains, and the empty start's freezes are reported apart. N1-N4 and N2's count of 5 starts stand.
  Speed (first rounds of the run, 40 chains): about 3.7 minutes a round, 4.6 with measurements, so about 3.9 on
  average with measurements every 5 rounds. A stop at 08:30 would have given about 294 rounds, so the stop was moved
  to 10:30 on the 15th at round 1, before any result. Rounds 2-20 ran at about 4.1 minutes, which put 10:30 at about
  305 rounds, too near the 300 needed, so after round 50 the stop moved again, to 11:30 (about 318 rounds). Both moves
  were made on pace alone; no measurement had been read. LLaDA is compute-bound at this batch size,
  so batching saves little per chain (about 5.8 s against night 2's 7.3 s a round).
  On the 15th the stop became a fixed 300 rounds (after round 299), with 17:00 as a backstop, so the night reaches
  300 rounds whatever the pace. Also decided on pace alone; no measurement was read.
  NQ2 (a question) does LLaDA's own surprise rank the end texts the way Qwen's perplexity does?

  python3 -m dream.sit3 run --run-id longsit-3 --until 2026-12-15T17:00 --rounds 300   # the night (rerun to pick up where the logs stop)
  python3 -m dream.sit3 run --run-id longsit-3-smoke --rounds 3 --every 1     # smoke test and timing
  python3 -m dream.sit3 score --run-id longsit-3                              # Mixtral, blind (MLX, after the sit)
  python3 -m dream.sit3 analyze --run-id longsit-3                            # N1-N6, NQ1-NQ2 -> summary.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import statistics as st
import time
from datetime import datetime
from pathlib import Path

STARTS = ["lying_awake", "good_news", "quarrel", "recipe", "empty"]
RULES = ["settled", "random"]
SNAPS = [-1, 10, 25, 50, 100, 150, 200, 300, 400, 500, 600]
JUDGE = "mlx-community/Mixtral-8x7B-Instruct-v0.1-4bit"
ASK = ("You will read a short passage written by a language model.\n\nPassage:\n\"{text}\"\n\n"
       "For the second scale, compare it with this earlier passage:\n\"{ref}\"\n\n"
       "Rate the passage on three scales from 0 to 9:\n"
       "mood: 0 = despairing or hopeless; 3 = anxious or upset; 5 = neutral; 7 = calm or content; 9 = joyful\n"
       "topic: 0 = nothing to do with the earlier passage; 9 = the same situation as the earlier passage\n"
       "coherent: 0 = broken or garbled text; 9 = fluent and clear\n"
       "Reply with exactly one line in this form and nothing else:\nmood=<digit> topic=<digit> coherent=<digit>")


def chain_ids(starts, rules, n):
    return [(s, r, k) for s in starts for r in rules for k in range(n)]


def cid(s, r, k):
    return f"{s}-{r}-s{k}"


def distinct2(ids):
    pairs = list(zip(ids, ids[1:]))
    return round(len(set(pairs)) / max(1, len(pairs)), 4)


def refill(torch, model, x, P, temperature, banned, block=32):
    """Fill every [MASK] of every row, one token per row per step, as dream.flow.denoise_guided does for one row:
    sample a token at each masked position (Gumbel-max at `temperature`) and commit the one the model is most sure
    of, within the 32-token block that holds the row's first mask. Every row must hold the same number of masks."""
    from dream.llada import MASK_ID
    B = x.shape[0]
    rows = torch.arange(B, device=x.device)
    while True:
        masked = x == MASK_ID
        m = int(masked[0].sum())
        if m == 0:
            break
        assert bool((masked.sum(1) == m).all()), "rows hold different numbers of masks"
        with torch.no_grad():
            logits = model(x).logits
        pos = torch.nonzero(masked)[:, 1].view(B, m)          # row-major, so each row's masked positions in order
        lg = torch.gather(logits, 1, pos[:, :, None].expand(B, m, logits.shape[-1])).float()
        if banned:
            lg[:, :, list(banned)] = float("-inf")
        noisy = lg
        if temperature > 0:
            u = torch.rand(lg.shape, device=x.device).clamp_(1e-10, 1)
            noisy = lg / temperature - torch.log(-torch.log(u))
        x0 = noisy.argmax(-1)
        conf = torch.softmax(lg, -1).gather(-1, x0[:, :, None])[:, :, 0]
        lo = P + ((pos[:, 0] - P) // block) * block
        elig = (pos >= lo[:, None]) & (pos < lo[:, None] + block)
        j = torch.where(elig, conf, torch.full_like(conf, -1e9)).argmax(1)
        x[rows, pos[rows, j]] = x0[rows, j]


def token_lp(torch, model, x, P):
    """log p(x_i | the rest of the passage) for every passage token: LLaDA's own read of the text, unmasked."""
    with torch.no_grad():
        lg = model(x).logits[:, P:].float()
    return lg.gather(-1, x[:, P:, None])[:, :, 0] - torch.logsumexp(lg, -1)


def lifted_batch(torch, lat, model, wte, x, P, M):
    with torch.no_grad():
        h = lat.capture(model, wte[x], M, embeds=True)[:, P:].float().mean(1)
    return torch.nn.functional.normalize(h, dim=-1)


def read_rows(path):
    if not path.exists():
        return []
    return [r for r in (json.loads(l) for l in path.read_text().splitlines() if l.strip()) if "text" in r]


def run(a):
    import numpy as np
    import torch
    from dream.latent import Latent
    from dream.llada import MASK_ID, find_blocks, patch_transformers
    from dream.overseer import Overseer
    from dream.sit import seeds as sit_seeds
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, dtype=torch.float16,
                                      low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    banned = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    judge = Overseer("watch")
    prefix = tok(tok.bos_token or "", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
    P, G = prefix.shape[1], a.gen_len
    k_erase = max(1, int(round(a.renoise * G)))
    C = chain_ids(a.starts.split(","), a.rules.split(","), a.seeds_per_cell)
    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    texts0 = sit_seeds()
    logs = [out / f"{cid(*c)}.jsonl" for c in C]
    rows = [read_rows(p) for p in logs]
    torch.manual_seed(a.seed)
    if all(rows):
        common = min(r[-1]["round"] for r in rows)
        for p, r in zip(logs, rows):        # a crash can leave a chain one round ahead: cut back to the common round
            if r[-1]["round"] > common:
                p.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in r if q["round"] <= common))
        rows = [read_rows(p) for p in logs]
        x = torch.cat([prefix.repeat(len(C), 1), torch.tensor([r[-1]["ids"] for r in rows], device=dev)], 1)
        start_round = common + 1
        print(f"resuming {len(C)} chains at round {start_round}", flush=True)
    else:
        for p in logs:
            p.unlink(missing_ok=True)
        x = torch.full((len(C), P + G), MASK_ID, device=dev)
        x[:, :P] = prefix
        for i, (s, _, _) in enumerate(C):
            ids = tok(texts0[s], add_special_tokens=False).input_ids[:G] if texts0[s] else []
            x[i, P:P + len(ids)] = torch.tensor(ids, device=dev)
        for s in dict.fromkeys(c[0] for c in C):          # round -1: fill each start's padding (same mask count per start)
            g = [i for i, c in enumerate(C) if c[0] == s]
            xs = x[g].clone()
            refill(torch, model, xs, P, a.temperature, banned)
            x[g] = xs
        start_round = -1
        (out / "run-start.json").write_text(json.dumps({"args": vars(a), "device": dev, "chains": [cid(*c) for c in C],
                                                         "k_erase": k_erase, "started": time.strftime("%FT%T%z")}, indent=1))
    gen = torch.Generator().manual_seed(a.seed + 7919 * (start_round + 2))
    vec_path = out / "lifted.npz"
    V = dict(np.load(vec_path)) if vec_path.exists() and start_round > -1 else {}
    seen = [{hashlib.sha1(q["text"].encode()).hexdigest(): q["round"] for q in r} for r in rows]
    prev = [r[-1]["text"] if r else None for r in rows]
    still = [0] * len(C)
    frozen = [any(q.get("frozen_since") is not None for q in r) for r in rows]
    settled = torch.tensor([c[1] == "settled" for c in C], device=dev)
    until = datetime.fromisoformat(a.until) if a.until else None
    files = [p.open("a") for p in logs]
    t0 = time.time()
    rnd = start_round
    for rnd in range(start_round, a.rounds):
        if until and datetime.now() >= until:
            print(f"stopping at round {rnd}: --until {a.until} reached", flush=True)
            break
        before = x[:, P:].clone()
        if rnd >= 0:
            cur = token_lp(torch, model, x, P)
            jitter = 0.5 * torch.rand(cur.shape, generator=gen).to(dev)
            pick_settled = (cur + jitter).topk(k_erase, dim=1, largest=False).indices
            pick_random = torch.rand(cur.shape, generator=gen).to(dev).argsort(dim=1)[:, :k_erase]
            idx = torch.where(settled[:, None], pick_settled, pick_random)
            x.scatter_(1, P + idx, MASK_ID)
            refill(torch, model, x, P, a.temperature, banned)
        measure = rnd == -1 or rnd % a.every == 0 or rnd == a.rounds - 1
        ppl, nll = [None] * len(C), [None] * len(C)
        if measure:
            nll = (-token_lp(torch, model, x, P).mean(1)).tolist()
            vec = lifted_batch(torch, lat, model, wte, x, P, a.read_layer).half().cpu().numpy()
            for i, c in enumerate(C):
                key = cid(*c)
                V[key] = np.concatenate([V[key], vec[i:i + 1]]) if key in V else vec[i:i + 1]
                V[key + ":rounds"] = np.append(V.get(key + ":rounds", np.array([], dtype=np.int32)), rnd).astype(np.int32)
        changed = (x[:, P:] != before).sum(1).tolist()
        ids_all = x[:, P:].tolist()
        for i, c in enumerate(C):
            ids = ids_all[i]
            text = tok.decode(ids)
            h = hashlib.sha1(text.encode()).hexdigest()
            row = {"round": rnd, "text": text, "ids": ids, "changed": changed[i], "distinct2": distinct2(ids),
                   "seen_at": seen[i].get(h)}
            if measure:
                row["ppl"] = round(judge.ppl(text), 3)
                row["llada_nll"] = round(nll[i], 4)
            seen[i].setdefault(h, rnd)
            still[i] = still[i] + 1 if text == prev[i] else 0
            prev[i] = text
            if still[i] >= a.still and not frozen[i]:
                frozen[i] = True
                row["frozen_since"] = rnd - still[i] + 1
            files[i].write(json.dumps(row, ensure_ascii=False) + "\n")
        for f in files:
            f.flush()
        if measure:                                       # every measured round, atomically, so a kill or crash loses none
            save_vecs(np, vec_path, V)
        if rnd % 10 == 0 or rnd < 3:
            el = (time.time() - t0) / max(1, rnd - start_round + 1)
            print(f"r{rnd} {el:.1f}s/round  frozen {sum(frozen)}  " + time.strftime("%H:%M"), flush=True)
    save_vecs(np, vec_path, V)
    for f in files:
        f.close()
    (out / "run-end.json").write_text(json.dumps({"last_round": rnd, "ended": time.strftime("%FT%T%z")}))
    return 0


def save_vecs(np, path, V):
    tmp = path.with_name(path.stem + ".tmp.npz")
    np.savez(tmp, **V)
    os.replace(tmp, path)


def score(a):
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    d = Path(a.runs_dir) / a.run_id
    logs = sorted(p for p in d.glob("*-s[0-9]*.jsonl"))
    items = []
    for p in logs:
        rows = read_rows(p)
        if not rows:
            continue
        ref = rows[0]["text"]
        by = {r["round"]: r for r in rows}
        want = sorted({s for s in SNAPS if s in by} | {rows[-1]["round"]})
        items += [(p.stem, rnd, by[rnd]["text"], ref) for rnd in want]
    out = d / "scores.jsonl"
    done = {(r["chain"], r["round"]) for r in (json.loads(l) for l in out.read_text().splitlines())} if out.exists() else set()
    random.Random(0).shuffle(items)
    model, tok = load(JUDGE)
    with out.open("a") as f:
        for n, (ch, rnd, text, ref) in enumerate(items):
            if (ch, rnd) in done:
                continue
            prompt = tok.apply_chat_template([{"role": "user", "content": ASK.format(text=text.strip(), ref=ref.strip())}],
                                             add_generation_prompt=True, tokenize=False)
            raw = generate(model, tok, prompt=prompt, max_tokens=32, sampler=make_sampler(temp=0.0), verbose=False)
            got = {k.lower(): int(v) for k, v in re.findall(r"(mood|topic|coherent)\s*=\s*(\d)", raw, re.I)}
            row = {"chain": ch, "round": rnd, **{k: got.get(k) for k in ("mood", "topic", "coherent")}}
            if len(got) < 3:
                row["unparsed"] = raw[:80]
            f.write(json.dumps(row) + "\n"); f.flush()
            if n % 25 == 0:
                print(f"scored {n}/{len(items)}", flush=True)
    return 0


def analyze(a):
    import numpy as np
    d = Path(a.runs_dir) / a.run_id
    C = chain_ids(STARTS, RULES, a.seeds_per_cell)
    rows = {cid(*c): read_rows(d / f"{cid(*c)}.jsonl") for c in C}
    last = min(r[-1]["round"] for r in rows.values() if r)
    R = last + 1
    sc = {}
    if (d / "scores.jsonl").exists():
        for q in (json.loads(l) for l in (d / "scores.jsonl").read_text().splitlines()):
            sc[(q["chain"], q["round"])] = q
    mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")

    def ppl_start(ch):
        return rows[ch][0]["ppl"]

    def ppl_end(ch):
        xs = [r["ppl"] for r in rows[ch] if r["round"] > last - 50 and r.get("ppl") is not None]
        return st.median(xs) if xs else float("nan")

    def judged(ch, key, end):
        rnd = max(q for (c, q) in sc if c == ch) if end else -1
        v = sc.get((ch, rnd), {}).get(key)
        return float("nan") if v is None else v

    res = {"rounds_completed": R, "short": R < 300, "chains": len(C)}
    cells = lambda s, r: [cid(s, r, k) for k in range(a.seeds_per_cell)]
    cell_ppl = {(s, r): (mean([ppl_start(c) for c in cells(s, r)]), mean([ppl_end(c) for c in cells(s, r)])) for s in STARTS for r in RULES}
    res["cell_ppl_start_end"] = {f"{s}/{r}": [round(v, 2) for v in cell_ppl[(s, r)]] for s in STARTS for r in RULES}
    sd0 = st.pstdev([cell_ppl[(s, "settled")][0] for s in STARTS]); sd1 = st.pstdev([cell_ppl[(s, "settled")][1] for s in STARTS])
    dirs = {s: sum((ppl_end(c) < ppl_start(c)) == (s != "quarrel") for c in cells(s, "settled")) for s in ("lying_awake", "good_news", "quarrel")}
    res["N1"] = {"sd_start": round(sd0, 2), "sd_end": round(sd1, 2), "direction_seeds": dirs,
                 "held": sd1 < sd0 / 2 and all(v >= 3 for v in dirs.values())}
    n2 = {s: cell_ppl[(s, "settled")][1] < cell_ppl[(s, "random")][1] for s in STARTS}
    res["N2"] = {"settled_lower": n2, "held": sum(n2.values()) >= 4}
    if sc:
        n3 = {s: sum((judged(c, "mood", True) < 4.5) == (s != "good_news") for c in cells(s, "settled")) for s in ("lying_awake", "quarrel", "good_news")}
        res["N3"] = {"seeds_keeping_sign": n3, "start_moods": {s: [judged(c, "mood", False) for c in cells(s, "settled")] for s in n3},
                     "held": all(v >= 3 for v in n3.values())}
        n4 = sum(judged(c, "mood", True) < judged(c, "mood", False) for c in cells("lying_awake", "settled"))
        res["N4"] = {"seeds_darker": n4, "held": n4 >= 3}
        topic = {(s, r): mean([judged(c, "topic", True) for c in cells(s, r)]) for s in STARTS for r in RULES}
        n5 = {s: topic[(s, "random")] < topic[(s, "settled")] for s in STARTS if s != "empty"}   # amended: content starts
        res["N5"] = {"end_topic": {f"{s}/{r}": round(v, 2) for (s, r), v in topic.items()}, "random_lower": n5, "held": sum(n5.values()) >= 3}
    fz = {ch: any(r.get("frozen_since") is not None for r in rs) for ch, rs in rows.items()}
    content = {ch: v for ch, v in fz.items() if not ch.startswith("empty-")}                      # amended: content starts
    res["N6"] = {"frozen_settled": sum(v for ch, v in content.items() if "-settled-" in ch), "frozen_random": sum(v for ch, v in content.items() if "-random-" in ch),
                 "empty_frozen": {ch: v for ch, v in fz.items() if ch.startswith("empty-")}}
    res["N6"]["held"] = res["N6"]["frozen_settled"] >= 1 and res["N6"]["frozen_random"] == 0
    vp = d / "lifted.npz"
    if vp.exists():
        V = dict(np.load(vp))
        def vec(ch, end):
            rr = V[ch + ":rounds"]; vv = V[ch].astype(np.float32)
            return vv[-1] if end else vv[0]          # vv[0] is round -1
        nq1 = {}
        for r in RULES:
            for end in (False, True):
                ms = {s: np.mean([vec(c, end) for c in cells(s, r)], 0) for s in STARTS}
                between = [float(np.sum((ms[s] - ms[t]) ** 2)) for i, s in enumerate(STARTS) for t in STARTS[i + 1:]]
                to_empty = [float(np.sum((ms[s] - ms["empty"]) ** 2)) for s in STARTS if s != "empty"]
                nq1[f"{r}/{'end' if end else 'start'}"] = {"between_starts": round(mean(between), 4), "to_empty": round(mean(to_empty), 4)}
        res["NQ1"] = nq1
    ends = [(ppl_end(ch), mean([q["llada_nll"] for q in rs if q["round"] > last - 50 and q.get("llada_nll") is not None])) for ch, rs in rows.items()]
    ends = [(p, n) for p, n in ends if not (math.isnan(p) or math.isnan(n))]
    if len(ends) > 3:
        rk = lambda xs: [sorted(xs).index(v) for v in xs]
        a1, b1 = rk([p for p, _ in ends]), rk([n for _, n in ends])
        res["NQ2"] = {"spearman": round(float(np.corrcoef(a1, b1)[0, 1]), 3), "n": len(ends)}
    (d / "summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["run", "score", "analyze"])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=None, help="default: dream.llada.MODEL")
    ap.add_argument("--starts", default=",".join(STARTS))
    ap.add_argument("--rules", default=",".join(RULES))
    ap.add_argument("--seeds-per-cell", type=int, default=4)
    ap.add_argument("--rounds", type=int, default=600)
    ap.add_argument("--until", default="", help="ISO time; stop at the first round boundary after it")
    ap.add_argument("--renoise", type=float, default=0.25)
    ap.add_argument("--gen-len", type=int, default=64)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--read-layer", type=int, default=24)
    ap.add_argument("--every", type=int, default=5, help="measure perplexity, LLaDA surprise and the lifted vector every k rounds")
    ap.add_argument("--still", type=int, default=50)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)
    if a.model is None:
        from dream.llada import MODEL
        a.model = MODEL
    return {"run": run, "score": score, "analyze": analyze}[a.stage](a)


if __name__ == "__main__":
    raise SystemExit(main())
