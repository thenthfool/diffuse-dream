"""Agent: Plover (Claude Code) · 2026-12-03 · idea by Fool: a dreamer that dreams game code

LLaDA dreams the source of tiny games for our own fantasy console (carts/console.js: 64×64, 8 colours, 5 buttons).
Every cart has the same six functions over the same shared state, so a function from one game can be put into
another. One generation makes children from the archive by three operations:

  mutate     blank a span of one gene and let the model refill it: the whole body, one or more lines (--lines),
             or the small atoms (numbers and names, each with chance --atom-p). The blank is resized by a factor
             from --grow (default 0.7–1.4× the original length), so code can grow or shrink.
  cross      take each gene from one of two parents (the heads are merged), then smooth.
  dream      no new material: smooth only.
  smooth     (after every operation) re-mask the least-settled tokens of the whole cart, never the function
             signatures, and refill: the homogenizing pass that makes spliced parts agree.

Every child is judged headlessly (carts/run.js, in a vm context under node's permission model): it must compile
and run 600 frames under three input scripts. Playable = ok, the buttons change the picture (responds ≥ .3),
not frozen (no still stretch ≥ 120 frames), not blank. Playable children join the archive; parents are drawn
with weight on novelty (mean distance of the behaviour signature to its 5 nearest in the archive).

Speciation (after NEAT, Stanley & Miikkulainen 2002). Before each generation the archive is split into species by
code: the compatibility of two carts is the mean over the six functions of 1 − difflib ratio of the same function.
Each species keeps its founder as representative; a cart joins the nearest representative within the threshold or
founds a new species. The threshold moves by a small step each generation toward a target number of species. The
generation's children are shared out between species by mean member weight (NEAT's fitness sharing: the sum of
f / |species| is the mean, so a big species gets no more children for being big), parents come from inside the
species, and a cross takes its second parent from another species with probability --interspecies (always, for a
species of one). As in NEAT, a species that has added no playable member for --stagnation generations gets no
children (its founder never leaves the archive, so without this a species could not die out), and the threshold
tracks the number of active species. Per generation, runs/<run-id>/species.jsonl records the threshold, members and children.

Tuning (after Backprop NEAT: evolve the structure, then tune the weights). Before judging, each child's numbers
(speeds, sizes, spawn timers; not colours, kinds, indices or draw()) are tuned by carts/tune.js, a (1+1) evolution
strategy toward "eventful" play on two held-out seeds, kept only if it does not score lower on the judge's own seeds.
The tuned numbers are inherited (Lamarckian). The untuned child is kept as carts/<id>.pre.js.

Writes runs/<run-id>/: carts/<id>.js, carts/<id>.json (judge report with thumbnails), lineage.jsonl.

  python3 -m dream.carts --run-id carts-1 --generations 20 --children 8
"""
from __future__ import annotations

import argparse
import difflib
import json
import math
import random
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARTS = ROOT / "carts"
GENES = ["init", "move", "step", "hit", "spawn", "draw"]
SIG_RE = re.compile(r"^function\s+(init|move|step|hit|spawn|draw)\s*\(", re.M)

MANUAL = """// A cart for a tiny fantasy console: 64x64 pixels, 8 colours (0 black, 1 white, 2 red, 3 orange, 4 yellow,
// 5 green, 6 blue, 7 purple), 5 buttons (0 left, 1 right, 2 up, 3 down, 4 fire).
// Shared state (already declared): p = {x,y,vx,vy,w,h,c}; things = [{x,y,vx,vy,w,h,c,k}]; score; lives; t (frame).
// Each frame runs move(); step(); hit(); spawn(); draw(). init() runs once.
// API: cls(c) rect(x,y,w,h,c) pset(x,y,c) num(x,y,n,c) btn(i) rnd(n) near(a,b) clamp(v,lo,hi); W = H = 64.
"""


def fill_masks(model, x, *, gen, temperature, per_step, banned=(), allowed=None):
    """Fill every MASK in x (a LongTensor, batch × tokens) in place: each step samples every position (Gumbel-max at
    `temperature`) and commits, in each row, the `per_step` masked positions the model is most confident of. With
    `allowed` (a LongTensor of token ids), sampling is restricted to those ids (dream/soup uses it for the BFF
    symbols). Returns the number of steps. With one row and no `allowed` this is the carts sampler unchanged."""
    import torch
    from dream.llada import MASK_ID
    dev = x.device
    steps = 0
    while (x == MASK_ID).any():
        masked = x == MASK_ID
        with torch.no_grad():
            logits = model(x).logits
        if allowed is not None:
            logits = logits[..., allowed]
        logits = logits.float()
        if x.shape[0] == 1 and allowed is None:
            logits = logits[0]
        if allowed is None and len(banned):
            logits[..., banned] = float("-inf")
        u = torch.rand(logits.shape, generator=gen).to(dev).clamp(1e-10, 1)
        x0 = (logits / temperature - torch.log(-torch.log(u))).argmax(-1)
        conf = torch.softmax(logits, -1).gather(-1, x0[..., None])[..., 0]
        if allowed is not None:
            x0 = allowed[x0]
        x0, conf = x0.reshape(x.shape), conf.reshape(x.shape)
        conf = torch.where(masked, conf, torch.tensor(-1e9, device=dev))
        for b in range(x.shape[0]):
            k = min(per_step, int(masked[b].sum()))
            if k:
                pick = conf[b].topk(k).indices
                x[b, pick] = x0[b, pick]
        steps += 1
    return steps


def split_genes(src):
    marks = [(m.start(), m.group(1)) for m in SIG_RE.finditer(src)]
    out = {"head": src[: marks[0][0] if marks else len(src)]}
    for j, (i, g) in enumerate(marks):
        out[g] = src[i: marks[j + 1][0] if j + 1 < len(marks) else len(src)].rstrip() + "\n"
    return out


def join_genes(g):
    return g.get("head", "") + "".join(g.get(k, "") for k in GENES)


def merge_heads(a, b):
    """Union of two heads' lines, dropping a `let/const/var NAME` already declared."""
    seen, out = set(), []
    for line in (a + b).splitlines():
        m = re.match(r"\s*(?:let|const|var)\s+([A-Za-z_$][\w$]*)", line)
        if m:
            if m.group(1) in seen:
                continue
            seen.add(m.group(1))
        if line.strip() and line not in out:
            out.append(line)
    return "\n".join(out) + ("\n" if out else "")


def gene_span(src, gene):
    """(start, end) chars of a gene within src."""
    marks = [(m.start(), m.group(1)) for m in SIG_RE.finditer(src)]
    for j, (i, g) in enumerate(marks):
        if g == gene:
            return i, (marks[j + 1][0] if j + 1 < len(marks) else len(src))
    return None


def mutation_spans(src, gene, scale, rng, nlines=1, atom_p=0.35):
    """Char spans to blank inside one gene."""
    sp = gene_span(src, gene)
    if not sp:
        return []
    a, b = sp
    body = src[a:b]
    if scale == "body":
        lb, rb = body.find("{"), body.rstrip().rfind("}")
        return [(a + lb + 1, a + rb)] if 0 <= lb < rb else []
    if scale == "line":
        lines, pos, cands = body.split("\n"), a, []
        for ln in lines:
            if ln.strip() and not SIG_RE.match(ln) and ln.strip() != "}":
                ind = len(ln) - len(ln.lstrip())
                cands.append((pos + ind, pos + len(ln)))
            pos += len(ln) + 1
        if not cands:
            return []
        i = rng.randrange(len(cands))
        j = min(len(cands), i + rng.randint(1, max(1, nlines)))   # 1..nlines consecutive lines, as one blank
        return [(cands[i][0], cands[j - 1][1])]
    # atoms: numbers and names (not keywords or API), each with p = .35
    kw = {"function", "const", "let", "var", "for", "of", "if", "else", "return", "true", "false", "Math", "new"}
    spans = []
    for m in re.finditer(r"\b(?:\d+(?:\.\d+)?|[A-Za-z_]\w*)\b", body):
        if m.group(0) in kw or SIG_RE.match(body[max(0, m.start() - 9): m.end() + 1]):
            continue
        if m.start() < body.find("{"):
            continue
        if rng.random() < atom_p:
            spans.append((a + m.start(), a + m.end()))
    return spans


def signature_lock(src):
    spans = [(m.start(), m.end()) for m in SIG_RE.finditer(src)]
    spans += [(m.start(), m.end()) for m in re.finditer(r"^\}", src, re.M)]
    return spans


def clip_sig(sig):
    """Every signature term is meant to lie in [0, 1]. Reports written before the judge capped the mean-things term
    can hold values far above 1 (a cart that never removes its things), which would make one cart look 80× as
    novel as the rest, so the terms are clipped before any distance is taken."""
    return [min(1.0, max(0.0, float(v))) for v in sig]


def novelty(sig, others, k=5):
    if not others:
        return 1.0
    sig = clip_sig(sig)
    d = sorted(math.dist(sig, clip_sig(o)) for o in others)
    return sum(d[:k]) / min(k, len(d))


def compat(ga, gb):
    """Code distance between two carts (split into genes): mean over GENES of 1 − difflib ratio."""
    return sum(1 - difflib.SequenceMatcher(None, ga.get(k, ""), gb.get(k, ""), autojunk=False).ratio() for k in GENES) / len(GENES)


def speciate(ids, genes, reps, thr, dist=compat):
    """Assign ids (in archive order) to species. reps: founder ids of existing species, oldest first. A cart joins
    the nearest representative within thr, else founds a species. Returns {founder: [members]} with empty ones dropped."""
    reps = [r for r in reps if r in genes]
    out = {r: [] for r in reps}
    for i in ids:
        best = min(((dist(genes[i], genes[r]), r) for r in reps), default=(None, None))
        if best[1] is not None and best[0] <= thr:
            out[best[1]].append(i)
        else:
            reps.append(i); out[i] = [i]
    return {r: m for r, m in out.items() if m}


def share_out(n, scores, cap=None):
    """Split n children between species by score (largest remainder). scores: {name: score > 0}. With cap, no species
    gets more than cap children: the excess is shared out again among the rest."""
    fixed, rest = {}, dict(scores)
    while True:
        m = n - sum(fixed.values())
        tot = sum(rest.values()) or 1.0
        raw = {k: m * v / tot for k, v in rest.items()}
        over = [k for k, v in raw.items() if cap is not None and v > cap]
        if not over:
            break
        if len(rest) <= len(over):      # too few species for the cap to hold: share the rest without it
            cap = None; break
        for k in over:
            fixed[k] = cap; del rest[k]
    got = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - got[k], reverse=True)[: m - sum(got.values())]:
        got[k] += 1
    if cap is not None:
        got = {k: min(cap, v) for k, v in got.items()}
    return {**fixed, **got}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--generations", type=int, default=20)
    ap.add_argument("--children", type=int, default=8)
    ap.add_argument("--ops", default="mutate:5,cross:3,dream:1", help="op:weight,...")
    ap.add_argument("--scales", default="body:1,line:3,atoms:2")
    ap.add_argument("--lines", type=int, default=1, help="a line mutation blanks 1..lines consecutive lines")
    ap.add_argument("--atom-p", type=float, default=0.35, help="chance each name or number is blanked by an atoms mutation")
    ap.add_argument("--grow", type=lambda s: tuple(map(float, s.split(","))), default=(0.7, 1.4),
                    help="lo,hi: each blank is resized by a factor drawn from this range, so code can shrink or grow")
    ap.add_argument("--seed-dir", default=str(CARTS / "seeds"), help="the starting games")
    ap.add_argument("--smooth-frac", type=float, default=0.06, help="share of the cart re-masked by the smoothing pass")
    ap.add_argument("--smooth-rounds", type=int, default=1)
    ap.add_argument("--per-step", type=int, default=2, help="tokens committed per denoising step")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--species-target", type=int, default=5, help="the threshold moves toward this many species; 0 = no speciation")
    ap.add_argument("--species-thr", type=float, default=0.25, help="starting compatibility threshold")
    ap.add_argument("--species-step", type=float, default=0.02)
    ap.add_argument("--species-cap", type=float, default=0.0, help="most of a generation's children one species may get, as a share (0 = no cap)")
    ap.add_argument("--stagnation", type=int, default=6, help="generations without a new playable member before a species gets no children")
    ap.add_argument("--tune", type=int, default=20, help="tuning evaluations per child (carts/tune.js); 0 = no tuning")
    ap.add_argument("--tune-workers", type=int, default=4)
    ap.add_argument("--interspecies", type=float, default=0.2, help="chance a cross takes its second parent from another species")
    ap.add_argument("--runs-dir", default="runs")
    from dream.llada import MODEL
    ap.add_argument("--model", default=MODEL)
    a = ap.parse_args(argv)

    import torch
    from dream.llada import MASK_ID, patch_transformers
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    banned = [t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int)]
    prefix = tok((tok.bos_token or "") + MANUAL, add_special_tokens=False).input_ids
    P = len(prefix)
    rng = random.Random(a.seed)
    gen = torch.Generator().manual_seed(a.seed)

    def wpick(spec):
        items = [(k, float(w)) for k, w in (x.split(":") for x in spec.split(","))]
        return rng.choices([k for k, _ in items], [w for _, w in items])[0]

    def fill(ids):
        """Fill every MASK in ids (cart tokens), `per_step` most confident at a time."""
        x = torch.tensor([prefix + ids], device=dev)
        n = int((x[0] == MASK_ID).sum())
        steps = fill_masks(model, x, gen=gen, temperature=a.temperature, per_step=a.per_step, banned=banned)
        return x[0, P:].tolist(), n, steps

    def blank(src, spans):
        """Tokenize src, replace tokens overlapping spans by masks (each contiguous run re-sized 0.7–1.4×)."""
        enc = tok(src, add_special_tokens=False, return_offsets_mapping=True)
        hit = [any(s < e2 and e > s2 for s2, e2 in spans) for s, e in enc.offset_mapping]
        out, i = [], 0
        while i < len(hit):
            if hit[i]:
                j = i
                while j < len(hit) and hit[j]:
                    j += 1
                out += [MASK_ID] * max(1, round((j - i) * rng.uniform(*a.grow)))
                i = j
            else:
                out.append(enc.input_ids[i]); i += 1
        return out

    def smooth(src):
        for _ in range(a.smooth_rounds):
            enc = tok(src, add_special_tokens=False, return_offsets_mapping=True)
            lock = signature_lock(src)
            locked = [i for i, (s, e) in enumerate(enc.offset_mapping) if any(s < e2 and e > s2 for s2, e2 in lock)]
            x = torch.tensor([prefix + enc.input_ids], device=dev)
            with torch.no_grad():
                lp = torch.log_softmax(model(x).logits[0, P:].float(), -1)
            cur = lp.gather(-1, x[0, P:, None])[:, 0] + 0.5 * torch.rand(lp.shape[0], generator=gen).to(dev)
            if locked:
                cur[torch.tensor(locked, device=dev)] = float("inf")
            k = max(1, int(round(a.smooth_frac * (cur.numel() - len(locked)))))
            ids = list(enc.input_ids)
            for i in cur.topk(k, largest=False).indices.tolist():
                ids[i] = MASK_ID
            ids, _, _ = fill(ids)
            src = tok.decode(ids)
        return src

    out = Path(a.runs_dir) / a.run_id
    (out / "carts").mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "device": dev, "manual": MANUAL, "started": time.strftime("%FT%T%z")}, indent=1))
    lineage = out / "lineage.jsonl"

    def judge(paths):
        cmd = ["node", "--permission", f"--allow-fs-read={CARTS}/*", f"--allow-fs-read={(out / 'carts').resolve()}/*",
               str(CARTS / "run.js"), *map(str, paths)]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120 + 30 * len(paths))
        reps = [json.loads(l) for l in res.stdout.splitlines() if l.startswith("{")]
        if len(reps) != len(paths):
            return [{"ok": False, "error": {"message": "judge crashed: " + res.stderr[-300:]}} for _ in paths]
        return reps

    def tune(paths):
        seeds = [rng.randrange(1, 2**31) for _ in paths]

        def one(job):
            pth, sd = job
            cmd = ["node", "--permission", f"--allow-fs-read={CARTS}/*", f"--allow-fs-read={(out / 'carts').resolve()}/*",
                   str(CARTS / "tune.js"), str(pth), "--evals", str(a.tune), "--seed", str(sd)]
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=1200)
                return json.loads(next(l for l in res.stdout.splitlines() if l.startswith("{")))
            except Exception as e:
                return {"tuned": False, "error": str(e)[:200]}
        with ThreadPoolExecutor(a.tune_workers) as ex:
            return list(ex.map(one, zip(paths, seeds)))

    def playable(r):
        return r.get("ok") and r["responds"] >= 0.3 and r["still"] < 120 and r["blank"] < 0.5

    archive = {}          # id -> {"src", "sig", "gen"}
    rows = [json.loads(l) for l in lineage.read_text().splitlines()] if lineage.exists() else []
    for r in rows:
        if r.get("playable"):
            archive[r["id"]] = {"src": (out / "carts" / f"{r['id']}.js").read_text(), "sig": r["sig"], "gen": r["gen"]}
    start_gen = max([r["gen"] for r in rows], default=-1) + 1
    rng = random.Random(f"{a.seed}:{start_gen}")          # a resumed run does not replay the first run's draws
    gen = torch.Generator().manual_seed(a.seed * 1000 + start_gen)
    f = lineage.open("a")
    species_log = out / "species.jsonl"
    sp_rows = [json.loads(l) for l in species_log.read_text().splitlines() if l.strip()] if species_log.exists() else []
    sp_reps = list(sp_rows[-1]["species"]) if sp_rows else []
    thr = sp_rows[-1]["next_threshold"] if sp_rows else a.species_thr
    split_cache, dist_cache = {}, {}

    def cdist(i, j):
        if (i, j) not in dist_cache:
            for x in (i, j):
                if x not in split_cache:
                    split_cache[x] = split_genes(archive[x]["src"])
            dist_cache[(i, j)] = compat(split_cache[i], split_cache[j])
        return dist_cache[(i, j)]

    if start_gen == 0:
        seeds = sorted(Path(a.seed_dir).glob("*.js"))
        for s in seeds:
            (out / "carts" / f"{s.stem}.js").write_text(s.read_text())
        reps = judge([out / "carts" / f"{s.stem}.js" for s in seeds])
        for s, r in zip(seeds, reps):
            (out / "carts" / f"{s.stem}.json").write_text(json.dumps(r))
            row = {"id": s.stem, "gen": 0, "parents": [], "op": "seed", "playable": bool(playable(r)),
                   **{k: r.get(k) for k in ("ok", "alive", "still", "responds", "blank", "sig", "error")}}
            f.write(json.dumps(row) + "\n"); f.flush()
            if row["playable"]:
                archive[s.stem] = {"src": s.read_text(), "sig": r["sig"], "gen": 0}
        print(f"seeds: {len(archive)} playable of {len(seeds)}", flush=True)
        start_gen = 1

    for g in range(start_gen, start_gen + a.generations):
        ids_ = list(archive)
        nov = {i: novelty(archive[i]["sig"], [archive[j]["sig"] for j in ids_ if j != i]) for i in ids_}
        weights = [0.05 + nov[i] for i in ids_]
        wt = dict(zip(ids_, weights))
        if a.species_target > 0:
            species = speciate(ids_, {i: i for i in ids_}, sp_reps, thr, dist=cdist)
            sp_reps = list(species)
            # stagnation: a species with no new playable member for --stagnation generations gets no children
            # (its members can still be the second parent of an interspecies cross)
            active = [r for r, m in species.items() if max(archive[i]["gen"] for i in m) >= g - a.stagnation] or list(species)
            alloc = {r: 0 for r in species}
            alloc.update(share_out(a.children, {r: sum(wt[i] for i in species[r]) / len(species[r]) for r in active},
                                    cap=max(1, math.ceil(a.children * a.species_cap)) if a.species_cap else None))
            slots = [r for r in species for _ in range(alloc[r])]
            nxt = thr + a.species_step * ((len(active) > a.species_target) - (len(active) < a.species_target))
            nxt = round(min(0.9, max(0.05, nxt)), 3)
            print(f"species {g}: {len(active)} active of {len(species)} at threshold {thr} (next {nxt}) · " +
                  ", ".join(f"{r} {len(m)}→{alloc[r]}" for r, m in species.items()), flush=True)
            with species_log.open("a") as sf:
                sf.write(json.dumps({"gen": g, "threshold": thr, "next_threshold": nxt, "species": species,
                                     "active": active, "children": alloc}) + "\n")
            thr = nxt
        else:
            species, slots = {"all": ids_}, ["all"] * a.children
        kids = []
        for c in range(a.children):
            cid = f"g{g:02d}c{c:02d}"
            op = wpick(a.ops) if len(ids_) > 1 else "mutate"
            t0 = time.time()
            sp = slots[c]
            members = species[sp]
            pa = rng.choices(members, [wt[i] for i in members])[0]
            info = {"id": cid, "gen": g, "op": op, "parents": [pa]}
            if a.species_target > 0:
                info["species"] = sp
            src = archive[pa]["src"]
            if op == "cross":
                pool = [i for i in members if i != pa]
                if not pool or rng.random() < a.interspecies:
                    pool = [i for i in ids_ if i not in members] or [i for i in ids_ if i != pa]
                    info["xspecies"] = a.species_target > 0
                pb = rng.choices(pool, [wt[i] for i in pool])[0]
                ga, gb = split_genes(src), split_genes(archive[pb]["src"])
                take = {k: rng.choice("ab") for k in GENES}
                if len(set(take.values())) == 1:          # a real cross takes at least one function from each
                    take[rng.choice(GENES)] = "b" if take["init"] == "a" else "a"
                child = {"head": merge_heads(ga["head"], gb["head"])}
                for k in GENES:
                    child[k] = (ga if take[k] == "a" else gb).get(k) or (gb if take[k] == "a" else ga).get(k, "")
                src = join_genes(child)
                info.update(parents=[pa, pb], take="".join(take[k] for k in GENES))
            elif op == "mutate":
                gene, scale = rng.choice(GENES), wpick(a.scales)
                spans = mutation_spans(src, gene, scale, rng, a.lines, a.atom_p)
                info.update(gene=gene, scale=scale, blanked=sum(e - s for s, e in spans))
                if spans:
                    ids, n, steps = fill(blank(src, spans))
                    src = tok.decode(ids)
                    info.update(masks=n, steps=steps)
            src = smooth(src)
            info["secs"] = round(time.time() - t0, 1)
            (out / "carts" / f"{cid}.js").write_text(src)
            kids.append(info)
        if a.tune > 0:
            t1 = time.time()
            for k, tr in zip(kids, tune([out / "carts" / f"{k['id']}.js" for k in kids])):
                if tr.get("tuned"):
                    pth = out / "carts" / f"{k['id']}.js"
                    (out / "carts" / f"{k['id']}.pre.js").write_text(pth.read_text())
                    pth.write_text(tr["src"])
                k["tune"] = {x: tr[x] for x in ("tuned", "evals", "numbers", "before", "after", "std_before", "std_after",
                                                "changes", "skipped", "rejected", "error") if x in tr}
            print(f"tuned {g}: {sum(1 for k in kids if k['tune'].get('tuned'))}/{len(kids)} in {time.time() - t1:.0f}s", flush=True)
        reps = judge([out / "carts" / f"{k['id']}.js" for k in kids])
        n_play = 0
        for k, r in zip(kids, reps):
            (out / "carts" / f"{k['id']}.json").write_text(json.dumps(r))
            k.update(playable=bool(playable(r)), **{x: r.get(x) for x in ("ok", "alive", "still", "responds", "blank", "sig", "error")})
            if k["playable"]:
                archive[k["id"]] = {"src": (out / "carts" / f"{k['id']}.js").read_text(), "sig": r["sig"], "gen": g}
                n_play += 1
            f.write(json.dumps(k) + "\n"); f.flush()
        errs = [k["error"]["message"][:40] for k in kids if k.get("error")]
        print(f"gen {g}: {n_play}/{len(kids)} playable, {sum(1 for k in kids if k.get('ok'))} run · archive {len(archive)} · "
              f"{sum(k['secs'] for k in kids) / len(kids):.0f}s/child · errors: {errs[:3]}", flush=True)
    f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
