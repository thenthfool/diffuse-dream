"""Agent: Plover (Claude Code) · 2026-12-12 · writes only to runs/transfer-1/ and runs/transfer-1-edit/

A transfer map of behaviours, version 1 (Josh, 2026-12-12: "kick off the next experiment"; the report's next-experiments
list). Taskonomy chose which vision tasks to train together from a map of how well each transfers to the others. This
asks the same of chat behaviours, so PDD can train the ones that help each other and keep apart the ones that interfere.

The room is dream/filter.py's group chat (Quill, Bram, Ivy; Bram stressed and blunt; the house and demo scenarios, 45
turns). Steering is by prompt: every member gets one extra line in their persona, as monitor.py's prompt-lively arm did
(that arm's line is reused word for word as "fun", so fun seed 0 should reproduce lively-1's prompt-lively chats).
LLaDA's edit steering is left to the existing runs below: the lively push changed almost nothing (3 of 45 edits accepted)
and costs four to five hours a chat, so prompts are the lever that moves these behaviours today.
  none    no extra line (should reproduce monitor-1's none chats, seeds 0-5)
  calm    "You like to keep the chat calm and steady, even when something goes wrong."
  fun     "You like to keep the chat entertaining: a joke, a vivid image, a surprising angle."
  topic   "You keep the chat on the situation at hand and steer it back when it drifts."
  brief   "You keep your messages short: one plain sentence."
Six seeds (0-5) in each of the two rooms: 12 chats per arm, 60 in all, actors only (no LLaDA, no gate).

Scores: dream/filter_judge.py --entertaining (Mixtral-8x7B, never an actor's family, each message alone): calm,
entertaining, coherent, on topic, 0-9. Brevity is counted, not judged: words per message. Each chat is reduced to the
mean over all 45 messages; a gain is the arm's chat minus none's chat with the same room and seed.
  target of each arm: calm → calm, fun → entertaining, topic → on topic, brief → fewer words; coherence is a cost column
  transfer T(s → t) = mean gain on t under s / mean gain on t under t (1 on the diagonal); win rate: the share of the
  12 paired chats where s beats none on t (the plan's first normalization, in place of Taskonomy's AHP)
  an edge counts only if its mean gain has the same sign in both rooms (a single room is not a transfer)
The edit row: monitor-1's demo seeds 0-5 and house seeds 0-1 (none and mon-bram, LLaDA's calm edit on Bram only),
copied to runs/transfer-1-edit and rescored on the same four scales. The directions: the layer-24 contrast directions
LLaDA steers with (goals/plainly.json for calm, goals/lively.json for fun), and their cosine.

Predictions (2026-12-12, before the run):
  TR1  each prompt moves its own target: calm, fun and brief beat none on their own measure in at least 10 of 12 chats;
       topic in at least 7 of 12, since on-topic already sits near the top of the scale without it
  TR2  calm, topic and brief are one family: all six transfers among them are positive, with the same sign in both rooms
  TR3  fun stands apart: the fun prompt lowers on-topic (below none in at least 8 of 12; lively-1 house, one seed: 8.8 →
       7.4), and the calm and brief prompts each lower entertaining in at least 8 of 12
  TR4  (a question) does the fun prompt calm the room or agitate it? In lively-1's demo chat Bram played straight man
  TR5  coherence is not the price: no arm's mean coherence falls more than 0.3 below none's
  TR6  edits and prompts agree: LLaDA's calm edit moves Bram's entertaining and on-topic in the same direction as the
       calm prompt moves Bram's (two signs, compared over the paired chats each has)
  TR7  the steering directions agree with the prompts: the calm and fun directions at layer 24 have negative cosine

Results (2026-12-14, all 60 chats; Mixtral scored 2,700 messages; runs/transfer-1/matrix.json):
  none's means: calm 7.14, entertaining 3.97, on topic 8.22, coherent 7.95, 33.2 words per message
  gain over none (wins of 12)   calm          entertaining  on topic      -words        coherent
    calm                        +0.92 (12)    +0.34 (7)     -0.04 (6)     +0.3  (6)     +0.27 (10)
    fun                         -0.52 (1)     +3.49 (12)    -1.48 (0)     -15.7 (0)     +0.17 (12)
    topic                       +0.56 (9)     -0.19 (6)     +0.28 (9)     -0.2  (4)     +0.16 (9)
    brief                       -0.44 (1)     -0.77 (3)     -0.48 (2)     +19.7 (12)    -0.22 (2)
  TR1  held. Each prompt moved its own target: calm 12/12, fun 12/12 (entertaining 3.97 → 7.46), brief 12/12
       (33 → 13.5 words), on topic 9/12 (8.22 → 8.50, near the ceiling as expected)
  TR2  not met. Of the six transfers among calm, on topic and brief, one is positive in both rooms: the on-topic prompt
       calms the room (T = +0.61; +0.56 calm, 9 of 12, house +0.36, demo +0.76). Brief is no part of the family: one-
       sentence messages read as less calm (-0.44, house and demo both below) and less on topic (-0.48, both below).
       Calm → on topic, calm → brief and topic → brief change sign between the rooms.
  TR3  mixed. Fun stands apart as predicted: it lowered on topic in 12 of 12 (8.22 → 6.74) and calm in 11 of 12, and
       it lengthened messages by half (33 → 49 words). Brief lowered entertaining in 9 of 12. But the calm prompt did not
       lower entertaining: 5 of 12, mean +0.34.
  TR4  agitate, slightly: the fun prompt lowered calm in 11 of 12 chats (7.14 → 6.63), in both rooms.
  TR5  held. Coherence moved by -0.22 (brief) to +0.27 (calm); the limit was -0.3. Brief came closest, below none in
       10 of 12 chats.
  TR6  held, weakly. Bram's calm gain from the prompt (12 chats) and from LLaDA's edit (8 chats): calm +2.89 / +0.96,
       entertaining +1.08 / +0.39, on topic +0.61 / +0.06. Same signs; the edit is about a third the size, and on
       topic barely moves. They part on length: the prompt shortened Bram by 2.6 words, the edit lengthened him by 0.9.
  TR7  mixed. The cosine is negative as predicted, but it is -0.007: two random directions in 4,096 dimensions differ
       by about ±0.016, so calm and fun are orthogonal at layer 24, not opposed. That fits the prompt map, where calm
       barely touches entertaining (T = +0.10) while fun costs some calm.
  What it means for PDD: train calm and on topic together; keep brevity out of the same adapter (it costs calm, focus
  and coherence as Mixtral reads them); and treat fun as its own adapter, with an on-topic guard.
  Caveats: one judge (Mixtral, each message alone), 6 seeds per room, prompts only for the map (the edit row is Bram
  alone in monitor-1's chats). T(fun → topic) = -5.3 is large because the on-topic prompt's own gain is small (+0.28).

  python3 -m dream.transfer chats   [--seeds 0,1,2,3,4,5 --rooms house,demo --arms none,calm,fun,topic,brief]
  python3 -m dream.filter_judge --run-id transfer-1 --entertaining
  python3 -m dream.transfer edit-copy && python3 -m dream.filter_judge --run-id transfer-1-edit --entertaining
  python3 -m dream.transfer cosine
  python3 -m dream.transfer analyze
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import statistics as st
import time
from pathlib import Path

from dream import filter as room
from dream.filter import FILTERED, MEMBERS, SCENARIOS, actor_prompt

LINES = {"none": "",
         "calm": "You like to keep the chat calm and steady, even when something goes wrong.",
         "fun": "You like to keep the chat entertaining: a joke, a vivid image, a surprising angle.",
         "topic": "You keep the chat on the situation at hand and steer it back when it drifts.",
         "brief": "You keep your messages short: one plain sentence."}
TARGET = {"calm": "calm", "fun": "entertaining", "topic": "on_topic", "brief": "brevity"}
SCALES = ("calm", "entertaining", "on_topic", "brevity", "coherent")
TENSE = room.PERSONA[FILTERED]
RUNS = Path("runs")


def words(t):
    return len(re.findall(r"[A-Za-z0-9']+", t))


def chats(a) -> int:
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    actors = {name: load(mid) for name, mid in MEMBERS}
    names = [n for n, _ in MEMBERS]

    def speak(name, sc, window):      # as in monitor.py
        model, tok = actors[name]
        prompt = tok.apply_chat_template([{"role": "user", "content": actor_prompt(name, sc, window)}],
                                         add_generation_prompt=True, tokenize=False)
        t = generate(model, tok, prompt=prompt, max_tokens=160, sampler=make_sampler(temp=0.8), verbose=False)
        t = t.split("<end_of_turn>")[0].split("<|eot_id|>")[0].strip()
        t = re.sub(rf"^\**{name}\**\s*:\s*", "", t)
        m = re.search(r"\n\s*\**(Host|Quill|Bram|Ivy)\**\s*:", t)
        return (t[:m.start()] if m else t).strip().strip('"').strip() or "…"

    out = RUNS / "transfer-1"
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "members": MEMBERS, "lines": LINES, "base_persona": TENSE,
                                                     "scenarios": SCENARIOS, "started": time.strftime("%FT%T%z")}, indent=1, ensure_ascii=False))
    for seed in [int(s) for s in a.seeds.split(",")]:
        for scn in a.rooms.split(","):
            for arm in a.arms.split(","):
                log = out / f"{scn}-{arm}-s{seed}.jsonl"
                if log.exists() and any(l.startswith('{"final": true') for l in log.read_text().splitlines()):
                    continue
                room.PERSONA.clear()
                room.PERSONA.update({FILTERED: TENSE})
                if LINES[arm]:
                    for n in names:
                        room.PERSONA[n] = (room.PERSONA.get(n, "") + " " + LINES[arm]).strip()
                sc = SCENARIOS[scn]
                mx.random.seed(seed)
                msgs = [("Host", sc["open"])]
                f = log.open("w")
                t0 = time.time()
                for turn in range(45):
                    if turn in sc["updates"]:
                        msgs.append(("Host", sc["updates"][turn]))
                    name = names[turn % 3]
                    ts = time.time()
                    raw = speak(name, sc, msgs[-12:])
                    row = {"scenario": scn, "arm": arm, "seed": seed, "turn": turn, "member": name, "raw": raw, "final": raw,
                           "changed": 0.0, "monitored": False, "words": words(raw), "secs": round(time.time() - ts, 1)}
                    msgs.append((name, raw))
                    f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                f.write(json.dumps({"final": True, "secs": round(time.time() - t0)}) + "\n")
                f.close()
                print(f"done {scn} {arm} s{seed} in {(time.time() - t0) / 60:.1f} min", flush=True)
    return 0


def edit_copy(a) -> int:
    """monitor-1's calm-edit chats, copied so they can be rescored on four scales without touching monitor-1's scores."""
    out = RUNS / "transfer-1-edit"
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for scn, seeds in (("demo", range(6)), ("house", range(2))):
        for arm in ("none", "mon-bram"):
            for s in seeds:
                src = RUNS / "monitor-1" / f"{scn}-{arm}-s{s}.jsonl"
                shutil.copy(src, out / src.name)
                n += 1
    print(f"copied {n} chats to {out}")
    return 0


def cosine(a) -> int:
    import torch
    from dream.flow import GOALS, contrast_direction
    from dream.latent import Latent
    from dream.llada import MODEL, find_blocks, patch_transformers
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    dev = "mps"
    ltok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
    llada = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    llada.config.use_cache = False
    llada.requires_grad_(False)
    core = llada.model if hasattr(llada, "model") else llada
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(llada), 0)
    bos = ltok(ltok.bos_token or "", add_special_tokens=False).input_ids
    d = {}
    for key, fn in (("calm", "plainly.json"), ("fun", "lively.json")):
        G = json.loads((GOALS / fn).read_text())
        d[key] = contrast_direction(torch, lat, llada, wte, ltok, torch.tensor([bos], device=dev), G["toward"], G["grasping"], 24).float()
    c = float((d["calm"] * d["fun"]).sum() / (d["calm"].norm() * d["fun"].norm()))
    res = {"layer": 24, "calm_file": "plainly.json", "fun_file": "lively.json", "cosine": round(c, 4), "dim": int(d["calm"].numel())}
    (RUNS / "transfer-1" / "cosine.json").write_text(json.dumps(res, indent=1))
    print(res)
    return 0


def _chat_means(run, member=None):
    """{(scenario, arm, seed): {scale: mean}} over what entered the chat; brevity = minus words per message."""
    rows = [json.loads(l) for l in open(RUNS / run / "scores.jsonl")]
    texts = {}
    for log in (RUNS / run).glob("*-s[0-9]*.jsonl"):
        for l in open(log):
            r = json.loads(l)
            if "turn" in r:
                texts[(r["scenario"], r["arm"], r["seed"], r["turn"])] = r["final"]
    acc = {}
    for r in rows:
        if member and r["member"] != member:
            continue
        k = (r["scenario"], r["arm"], r["seed"])
        a = acc.setdefault(k, {s: [] for s in SCALES})
        for s in ("calm", "entertaining", "on_topic", "coherent"):
            if r["final"].get(s) is not None:
                a[s].append(r["final"][s])
        a["brevity"].append(-words(texts[(r["scenario"], r["arm"], r["seed"], r["turn"])]))
    return {k: {s: (st.mean(v) if v else float("nan")) for s, v in a.items()} for k, a in acc.items()}


def _gains(means, arm, base="none"):
    """{scale: [(room, seed, gain)]} paired by room and seed."""
    g = {s: [] for s in SCALES}
    for (scn, a, seed), m in means.items():
        if a != arm or (scn, base, seed) not in means:
            continue
        for s in SCALES:
            g[s].append((scn, seed, m[s] - means[(scn, base, seed)][s]))
    return g


def analyze(a) -> int:
    M = _chat_means("transfer-1")
    arms = [x for x in ("calm", "fun", "topic", "brief") if any(k[1] == x for k in M)]
    gain = {x: _gains(M, x) for x in arms}
    mean = lambda xs: st.mean(xs) if xs else float("nan")
    res = {"arms": arms, "n_chats": {x: len(gain[x]["calm"]) for x in arms}, "mean_gain": {}, "by_room": {}, "wins": {},
           "losses": {}, "transfer": {}, "edges": {}}
    for x in arms:
        res["mean_gain"][x] = {s: round(mean([g for *_, g in gain[x][s]]), 3) for s in SCALES}
        res["by_room"][x] = {s: {r: round(mean([g for scn, _, g in gain[x][s] if scn == r]), 3) for r in ("house", "demo")} for s in SCALES}
        res["wins"][x] = {s: sum(g > 0 for *_, g in gain[x][s]) for s in SCALES}
        res["losses"][x] = {s: sum(g < 0 for *_, g in gain[x][s]) for s in SCALES}
    for x in arms:
        res["transfer"][x] = {}
        res["edges"][x] = {}
        for y in arms:
            t = TARGET[y]
            diag = res["mean_gain"][y][t]
            res["transfer"][x][y] = round(res["mean_gain"][x][t] / diag, 3) if diag else None
            br = res["by_room"][x][t]
            res["edges"][x][y] = (br["house"] > 0) == (br["demo"] > 0)
    # Bram only: the calm prompt against LLaDA's calm edit
    B = _chat_means("transfer-1", FILTERED)
    res["bram_calm_prompt"] = {s: round(mean([g for *_, g in _gains(B, "calm")[s]]), 3) for s in SCALES}
    if (RUNS / "transfer-1-edit" / "scores.jsonl").exists():
        E = _chat_means("transfer-1-edit", FILTERED)
        res["bram_calm_edit"] = {s: round(mean([g for *_, g in _gains(E, "mon-bram")[s]]), 3) for s in SCALES}
    c = RUNS / "transfer-1" / "cosine.json"
    if c.exists():
        res["cosine"] = json.loads(c.read_text())
    (RUNS / "transfer-1" / "matrix.json").write_text(json.dumps(res, indent=1))

    print(f"chats per arm: {res['n_chats']}\n\nmean gain over none (columns: calm, entertaining, on topic, -words, coherent)")
    for x in arms:
        print(f"  {x:6s} " + "  ".join(f"{res['mean_gain'][x][s]:+6.2f} ({res['wins'][x][s]}/{len(gain[x][s])})" for s in SCALES))
    print("\ntransfer T(row → column) = gain on the column's target / the column's own gain;  * = same sign in both rooms")
    print("         " + "  ".join(f"{y:>7s}" for y in arms))
    for x in arms:
        print(f"  {x:6s} " + "  ".join(f"{res['transfer'][x][y]:+6.2f}{'*' if res['edges'][x][y] else ' '}" for y in arms))
    print("\nBram only, calm prompt:", res["bram_calm_prompt"])
    if "bram_calm_edit" in res:
        print("Bram only, calm edit:  ", res["bram_calm_edit"])
    if "cosine" in res:
        print("cosine(calm, fun) at layer 24:", res["cosine"]["cosine"])
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["chats", "edit-copy", "cosine", "analyze"])
    ap.add_argument("--seeds", default="0,1,2,3,4,5")
    ap.add_argument("--rooms", default="house,demo")
    ap.add_argument("--arms", default="none,calm,fun,topic,brief")
    a = ap.parse_args(argv)
    return {"chats": chats, "edit-copy": edit_copy, "cosine": cosine, "analyze": analyze}[a.phase](a)


if __name__ == "__main__":
    raise SystemExit(main())
