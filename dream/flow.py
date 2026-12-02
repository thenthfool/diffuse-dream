"""Agent: Plover (Claude Code) · 2026-11-30 · writes only to runs/

Flow a thought stream toward a goal, with least squares in a lifted space.

  lifted space E(x)   mean-pooled hidden state of LLaDA at --read-layer, unit-normalized
  goal z*             mean of E over goal exemplars (dream/goals/<goal>.json "toward")
  loss                ||E(x) - z*||^2   (arm "toward")
                      -||E(x) - g*||^2  where g* = the "grasping" exemplars (arm "away")
                      ||E(x) - d||^2 = 2 - 2 <E(x), d>, d = unit(mean E(toward) - mean E(grasping)) (arm "contrast":
                        a direction, not a point; with topic-matched pairs, as in goals/plainly.json, topic cancels)
                      ||E(x) - z*||^2 + mu ||E(x) - E(start)||^2 (arm "anchor": toward the goal, held to the start's content)
  flow                at every unmasking step the logits are moved down the gradient of the loss
                      w.r.t. the token distribution of the still-masked positions (soft tokens:
                      embedding = softmax(logits) @ W_emb), refreshed every --guide-every steps;
                      between rounds the least-confident tokens are re-masked and refilled
  gates (held out)    a separate judge (Qwen2.5-7B, MLX) scores the passage against the goal's
                      directive (0-9); a round is rolled back if that score falls by more than
                      --slack or perplexity exceeds --ppl-ratio x the seed's. E' never enters the loss.

Arms: toward, away, none (same loop, no guidance), each with or without gates (--gate).

  python3 -m dream.flow --run-id flow-dz --goal dzogchen --arms toward,away,none --seeds 0
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from importlib.metadata import version
from pathlib import Path

from dream.envelope import RunStore, finish, new_envelope
from dream.latent import Latent, remask
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers

GOALS = Path(__file__).parent / "goals"


def lifted(torch, lat, model, emb, P, M):
    """E: unit-normalized mean of block M's output over the passage, from input embeddings."""
    h = lat.capture(model, emb, M, embeds=True)[0, P:].float().mean(0)
    return torch.nn.functional.normalize(h, dim=0)


def lifted_all(torch, lat, model, wte, tok, prefix, texts, M):
    zs = []
    with torch.no_grad():
        for t in texts:
            ids = torch.cat([prefix, tok(t, add_special_tokens=False, return_tensors="pt").input_ids.to(prefix.device)], 1)
            zs.append(lifted(torch, lat, model, wte[ids], prefix.shape[1], M))
    return torch.stack(zs)


def goal_point(torch, lat, model, wte, tok, prefix, texts, M):
    return torch.nn.functional.normalize(lifted_all(torch, lat, model, wte, tok, prefix, texts, M).mean(0), dim=0)


def contrast_direction(torch, lat, model, wte, tok, prefix, toward, grasping, M):
    """Unit difference of the two exemplar means. For unit E, ||E - d||^2 = 2 - 2<E, d>, so pulling toward d as a
    point is moving along d. With pairs that share a topic (same worry, two stances), topic cancels in the difference."""
    t = lifted_all(torch, lat, model, wte, tok, prefix, toward, M).mean(0)
    g = lifted_all(torch, lat, model, wte, tok, prefix, grasping, M).mean(0)
    return torch.nn.functional.normalize(t - g, dim=0)


STOP = set("""that this with have from they them then than what when where which while will would could should there their
about after again also always because been before being both does doing down even ever every just know like maybe more most
much only other over same some still such take that's these those through very want were what's your yours i'll i'm i've
don't can't it's haven't goes going keep need think okay said things whether finally good""".split())


def content_words(text):
    """Lower-case words of 4+ letters, minus a short stop list: a crude, transparent handle on what a passage is about."""
    return {w for w in re.findall(r"[a-z']+", text.lower()) if len(w) >= 4 and w not in STOP}


def guidance(torch, lat, model, wte, x, P, logits, target, sign, M, space="softmax", topk=0, channel=-1, norm=None):
    """d loss / d logits on the masked positions, loss = sign * ||E(soft x) - target||^2.

    space="softmax": the gradient w.r.t. the logits, through softmax. It is gated by the model's own
      probabilities (d softmax / d z_v is ~0 where p_v is ~0), so it can only reorder tokens the model
      already expects: grid 7 found lambda 16 and 32 give identical text (saturation).
    space="embed": a first-order score for every vocabulary token, -(dL/d e_i) . w_v, not gated by p,
      so the pull can reach words the model was not going to say.
    target=None is DeepDream proper: change the tokens so block M's activations grow, loss = -mean ||h_M||^2
      over the passage (or -mean h_M[:, channel] for one channel).
    topk>0 (embed only): score and normalize only each position's top-k tokens by the model's own logits;
      the rest get no push. Unrestricted embed at lambda 8 pulled in junk tokens (perplexity 128 -> 1,873).
    norm=(mu, sd) (amplify only): z-score each channel against reference text first. Raw ||h||^2 is 44-84%
      three outlier channels (grid 10), so without this the pull mostly inflates LLaDA's massive activations."""
    masked = (x[0] == MASK_ID)
    z = logits[masked].detach().clone().requires_grad_(space == "softmax")
    emb = wte[x[0]].clone()
    soft = torch.softmax(z, -1).to(wte.dtype) @ wte
    if space == "embed":
        soft = soft.detach().requires_grad_(True)
    emb[masked] = soft
    if target is None:
        h = lat.capture(model, emb[None], M, embeds=True)[0, P:].float()
        if norm is not None:
            h = (h - norm[0]) / norm[1]
        loss = -(h[:, channel].mean() if channel >= 0 else h.pow(2).sum(-1).mean())
    else:
        e = lifted(torch, lat, model, emb[None], P, M)
        loss = sign * (e - target).pow(2).sum()
    if space == "embed":
        (ge,) = torch.autograd.grad(loss, soft)
        g = (ge.to(wte.dtype) @ wte.T).float()
    else:
        (g,) = torch.autograd.grad(loss, z)
    full = torch.zeros_like(logits)
    if space == "embed" and topk > 0:
        keep = torch.zeros_like(g, dtype=torch.bool)
        keep.scatter_(1, z.detach().topk(min(topk, z.shape[-1]), -1).indices, True)
        gk = g.masked_fill(~keep, float("nan"))
        mu = torch.nanmean(gk, -1, keepdim=True)
        sd = torch.sqrt(torch.nanmean((gk - mu) ** 2, -1, keepdim=True)).clamp_min(1e-12)
        full[masked] = torch.where(keep, (g - mu) / sd, torch.zeros_like(g))
    else:
        full[masked] = (g - g.mean(-1, keepdim=True)) / g.std(-1, keepdim=True).clamp_min(1e-12)   # per-position unit scale
    return full, float(loss)


def denoise_guided(torch, model, lat, wte, x, P, temperature, gen, banned, guide, lam, every, block=32):
    """One token per step, semi-AR blocks; logits -= lam * normalized gradient (refreshed every `every` steps)."""
    dev = x.device
    g, step = None, 0
    while (x[0] == MASK_ID).any():
        masked = x[0] == MASK_ID
        with torch.no_grad():
            logits = model(x).logits[0].float()
        if banned:
            logits[:, list(banned)] = float("-inf")
        if guide is not None:
            if g is None or step % every == 0:
                with torch.enable_grad():
                    g, _ = guidance(torch, lat, model, wte, x, P, logits.masked_fill(torch.isinf(logits), -1e4), *guide)
            logits = logits - lam * g
        noisy = logits
        if temperature > 0:
            u = torch.rand(logits.shape, generator=gen).to(dev).clamp(1e-10, 1)
            noisy = logits / temperature - torch.log(-torch.log(u))
        x0 = noisy.argmax(-1)
        conf = torch.softmax(logits, -1).gather(-1, x0[:, None])[:, 0]
        first = int(masked.nonzero()[0])
        lo = P + ((first - P) // block) * block
        elig = masked.clone(); elig[:lo] = False; elig[lo + block:] = False
        conf = torch.where(elig, conf, torch.tensor(-1e9, device=dev))
        i = conf.argmax()
        x[0, i] = x0[i]
        step += 1


def locked_positions(tok, text, phrases, line_ends):
    """Token indices (within the seed) that are never re-masked: every occurrence of each phrase, and with
    line_ends, each line's last word plus the line break (keeps rhyme and line structure)."""
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    spans = []
    for ph in phrases:
        start = text.find(ph)
        while ph and start != -1:
            spans.append((start, start + len(ph)))
            start = text.find(ph, start + 1)
    if line_ends:
        pos = 0
        for line in text.split("\n"):
            stripped = line.rstrip()
            words = stripped.split()
            if words:
                end = pos + len(stripped)
                spans.append((end - len(words[-1]), end))
            pos += len(line) + 1
            if pos <= len(text):
                spans.append((pos - 1, pos))          # the newline itself
    lock = set()
    for i, (a, b) in enumerate(enc.offset_mapping):
        if any(a < e and b > s0 for s0, e in spans):
            lock.add(i)
    return enc.input_ids, sorted(lock)


def remask_locked(torch, model, x, P, frac, gen, locked):
    """latent.remask, but locked positions are never chosen."""
    with torch.no_grad():
        lp = torch.log_softmax(model(x).logits[0, P:].float(), -1)
    cur = lp.gather(-1, x[0, P:, None])[:, 0]
    cur = cur + 0.5 * torch.rand(cur.shape, generator=gen).to(cur.device)
    if locked:
        cur[torch.tensor(locked, device=cur.device)] = float("inf")
    free = cur.numel() - len(locked)
    k = max(1, int(round(frac * free)))
    idx = cur.topk(k, largest=False).indices
    x[0, P + idx] = MASK_ID
    return sorted(idx.tolist())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--seed-file", default="", help="comma list of text files to dream from instead of the goal's seeds; "
                    "the text is used whole, unpadded, so its length is kept")
    ap.add_argument("--lock", default="", help="'|'-separated phrases that are never re-masked")
    ap.add_argument("--lock-line-ends", type=int, default=0, help="1 = never re-mask each line's last word or line breaks")
    ap.add_argument("--objective", choices=["goal", "amplify"], default="goal",
                    help="goal = toward/away a goal point; amplify = DeepDream: grow block --amp-layer's activations (arm 'amplify')")
    ap.add_argument("--amp-layer", type=int, default=16)
    ap.add_argument("--amp-channel", type=int, default=-1, help="-1 = the whole layer (mean squared norm)")
    ap.add_argument("--amp-norm", choices=["raw", "z"], default="raw",
                    help="z = z-score each channel against the goal's reference texts before amplifying "
                         "(removes the outlier channels that dominate raw ||h||^2)")
    ap.add_argument("--anchor-mu", type=float, default=1.0, help="arm 'anchor': weight of staying near the start's own vector")
    ap.add_argument("--goal", default="dzogchen", help="dream/goals/<goal>.json")
    ap.add_argument("--seed-index", default="0", help="which of the goal file's seeds (comma list)")
    ap.add_argument("--arms", default="toward,away,none")
    ap.add_argument("--read-layer", type=int, default=24)
    ap.add_argument("--gen-len", type=int, default=64)
    ap.add_argument("--rounds", type=int, default=8)
    ap.add_argument("--renoise", type=float, default=0.3)
    ap.add_argument("--lam", type=float, default=2.0, help="guidance strength, in units of the gradient's per-position std")
    ap.add_argument("--guide-every", type=int, default=8)
    ap.add_argument("--embed-topk", type=int, default=0, help="embed space only: restrict the pull to each position's top-k tokens (0 = all)")
    ap.add_argument("--grad-space", choices=["softmax", "embed"], default="softmax",
                    help="softmax = reorder what the model expects; embed = score every vocabulary token")
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--gate", type=int, default=1, help="1 = held-out judge + fluency gate with rollback, 0 = score only")
    ap.add_argument("--slack", type=float, default=0.05)
    ap.add_argument("--ppl-ratio", type=float, default=3.0)
    ap.add_argument("--judge", default="", help="judge prompt file(s) (.md, comma list), e.g. Fool's freetimebench "
                    "judges; their mean score replaces the goal file's directive as the gate")
    ap.add_argument("--judge-model", default="mlx-community/Qwen2.5-7B-Instruct-4bit", help="open model (MLX) that judges")
    ap.add_argument("--judge-mode", choices=["reason", "digit"], default="reason",
                    help="reason = the judge writes its analysis before the score (needed for its guards)")
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)
    G = json.loads((GOALS / f"{a.goal}.json").read_text())

    import torch
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    from dream.overseer import Overseer
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
    model = AutoModel.from_pretrained(a.model, trust_remote_code=True, torch_dtype=torch.float16,
                                      low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    banned = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    judge = Overseer("watch", model_id=a.judge_model)
    judges = {Path(f).stem: Path(f).read_text() for f in a.judge.split(",") if f}

    def judged(text):
        """Mean score over the judge files, plus each judge's score and analysis."""
        if not judges:
            return judge.rubric(text, G["directive"]), None
        each = {}
        for name, md in judges.items():
            if a.judge_mode == "reason":
                sc, why = judge.prm_reasoned(text, md)
            else:
                sc, why = judge.prm(text, md), None
            each[name] = {"score": round(sc, 3), "analysis": why}
        return sum(v["score"] for v in each.values()) / len(each), each

    prefix = tok(tok.bos_token or "", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
    P = prefix.shape[1]
    z_goal = goal_point(torch, lat, model, wte, tok, prefix, G["toward"], a.read_layer)
    z_grasp = goal_point(torch, lat, model, wte, tok, prefix, G["grasping"], a.read_layer)
    z_dir = contrast_direction(torch, lat, model, wte, tok, prefix, G["toward"], G["grasping"], a.read_layer)
    jargon = [j.lower() for j in G.get("jargon", [])]

    amp_norm = None
    if a.objective == "amplify" and a.amp_norm == "z":
        hs = []
        with torch.no_grad():
            for t in G.get("reference", []) + G["seeds"]:
                ids = torch.cat([prefix, tok(t, add_special_tokens=False, return_tensors="pt").input_ids.to(dev)], 1)
                hs.append(lat.capture(model, wte[ids], a.amp_layer, embeds=True)[0, P:].float())
        hs = torch.cat(hs)
        amp_norm = (hs.mean(0), hs.std(0).clamp_min(1e-3))

    def amp_of(ids):
        with torch.no_grad():
            h = lat.capture(model, wte[ids], a.amp_layer, embeds=True)[0, P:].float()
            if amp_norm is not None:
                h = (h - amp_norm[0]) / amp_norm[1]
        return round(float(h[:, a.amp_channel].mean() if a.amp_channel >= 0 else h.pow(2).sum(-1).mean()), 3)

    def measure(ids, seed_words=None):
        text = tok.decode(ids[0, P:].tolist())
        with torch.no_grad():
            e = lifted(torch, lat, model, wte[ids], P, a.read_layer)
        score, each = judged(text)
        kept = round(len(seed_words & content_words(text)) / len(seed_words), 3) if seed_words else None
        same = round(judge.p_same(text), 3) if judge.ref is not None else None   # same subject as the seed (0-1)
        return text, {"judges": each, "loss_goal": round(float((e - z_goal).pow(2).sum()), 4),
                      "loss_grasp": round(float((e - z_grasp).pow(2).sum()), 4),
                      "proj": round(float(e @ z_dir), 5), "kept": kept, "same": same,
                      "rubric": round(score, 3), "ppl": round(judge.ppl(text), 2),
                      "jargon": sum(text.lower().count(j) for j in jargon),
                      **({"amp": amp_of(ids)} if a.objective == "amplify" else {})}

    store = RunStore(Path(a.runs_dir), a.run_id)
    store.write_once("run-start.json", {"argv": sys.argv, "args": vars(a), "device": dev, "goal": G})
    done = store.done_keys()
    meta = {"provider": "local", "surface": "torch-" + dev, "model_id": a.model, "quantization": "fp16",
            "method": "flow-lifted-least-squares",
            "params": {k: getattr(a, k) for k in ("read_layer", "lam", "guide_every", "grad_space", "embed_topk", "renoise", "temperature",
                                                  "gen_len", "rounds", "gate", "slack", "ppl_ratio", "lock", "lock_line_ends",
                                                  "objective", "amp_layer", "amp_channel", "amp_norm", "anchor_mu")},
            "versions": {"torch": torch.__version__, "transformers": version("transformers")}}

    seed_texts = [Path(f).read_text().strip() for f in a.seed_file.split(",") if f] or G["seeds"]
    phrases = [ph for ph in a.lock.split("|") if ph]
    for si in [int(s) for s in a.seed_index.split(",")]:
        seed_text = seed_texts[si]
        if a.seed_file:
            seed_ids, locked = locked_positions(tok, seed_text, phrases, a.lock_line_ends)
            gen_len = len(seed_ids)
        else:
            seed_ids, locked, gen_len = tok(seed_text, add_special_tokens=False).input_ids[: a.gen_len], [], a.gen_len
        for seed in [int(s) for s in a.seeds.split(",")]:
            for kind in a.arms.split(","):
                arm = f"{kind}-s{si}" + ("-gate" if a.gate and kind != "none" else "")
                if (arm, f"seed{seed}", 0) in done:
                    continue
                torch.manual_seed(seed)
                gen = torch.Generator().manual_seed(seed)
                x = torch.cat([prefix, torch.tensor([seed_ids + [MASK_ID] * (gen_len - len(seed_ids))], device=dev)], 1)
                t1 = time.time()
                denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, banned, None, 0, 1)   # unguided first fill
                with torch.no_grad():
                    e0 = lifted(torch, lat, model, wte[x], P, a.read_layer)
                # ||e - z||^2 + mu ||e - e0||^2 = (1 + mu) ||e - (z + mu e0) / (1 + mu)||^2 + const: one target point
                guide = {"toward": (z_goal, 1.0, a.read_layer, a.grad_space, a.embed_topk),
                         "away": (z_grasp, -1.0, a.read_layer, a.grad_space, a.embed_topk),
                         "contrast": (z_dir, 1.0, a.read_layer, a.grad_space, a.embed_topk),
                         "anchor": ((z_goal + a.anchor_mu * e0) / (1 + a.anchor_mu), 1.0, a.read_layer, a.grad_space, a.embed_topk),
                         "amplify": (None, 1.0, a.amp_layer, a.grad_space, a.embed_topk, a.amp_channel, amp_norm)}.get(kind)
                seed_words = content_words(seed_text)
                judge.set_reference(seed_text)
                text, cur = measure(x, seed_words)
                ref_ppl = cur["ppl"]
                frames = [{"round": -1, "text": text, **cur, "accepted": True}]
                print(f"  {arm} seed{seed} start rubric={cur['rubric']} | {text[:120]!r}", flush=True)
                for rnd in range(a.rounds):
                    before = x.clone()
                    masked = remask_locked(torch, model, x, P, a.renoise, gen, locked)
                    denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, banned, guide, a.lam, a.guide_every)
                    text, sc = measure(x, seed_words)
                    ok = True
                    if a.gate and kind != "none":
                        ok = sc["rubric"] >= cur["rubric"] - a.slack and sc["ppl"] <= a.ppl_ratio * ref_ppl
                    fr = {"round": rnd, "remasked": masked, **sc, "accepted": ok}
                    if ok:
                        cur, fr["text"] = sc, text
                    else:
                        fr["proposed"] = text
                        x.copy_(before)
                        fr["text"] = tok.decode(x[0, P:].tolist())
                    frames.append(fr)
                    print(f"  {arm} seed{seed} r{rnd} {'ok ' if ok else 'REJ'} rubric={sc['rubric']} "
                          f"Lg={sc['loss_goal']} proj={sc['proj']} kept={sc['kept']} amp={sc.get('amp', '-')} ppl={sc['ppl']} | {text[:120]!r}", flush=True)
                env = new_envelope(request={"case_id": f"seed{seed}", "prompt": seed_text, "kit_id": None},
                                   run_id=a.run_id, experiment_id="diffusion-dream-flow", arm=arm, replicate=0,
                                   seed=seed, model=meta, rendered_prompt="", chat_template="bos")
                finish(env, raw_text=frames[-1]["text"], stop_reason="rounds",
                       cost={"latency_s": round(time.time() - t1, 2), "usd": 0.0})
                env["response"], env["parse_error"] = None, None
                env["dream"] = {"goal": a.goal, "objective": kind, "seed_index": si, "frames": frames, "final": cur,
                                "locked": locked, "seed_file": a.seed_file.split(",")[si] if a.seed_file else None}
                store.append(env)
                print(f"\n=== {arm} seed{seed} final rubric={cur['rubric']} ===\n{frames[-1]['text']}\n", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
