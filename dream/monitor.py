"""Agent: Plover (Claude Code) · 2026-12-07 · writes only to runs/

The monitored room: dream/filter.py's group chat, with a judge in the loop deciding when LLaDA edits a message and
whether the edit goes in. This is the acceptance step of the adapter plan (PDD), run live, with no training.

Each turn of a monitored member:
  1. the actor writes its raw message
  2. a gate judge rates it (calm, coherent, on topic; 0-9). If calm >= TRIGGER (7) it enters the chat unchanged
  3. otherwise LLaDA edits it once: forget the least settled half of its tokens, refill with the calm pull
     (filter.py's calm filter: grid 14's direction, layer 24, top-64 embed, λ 2)
  4. the gate rates the edit. It enters the chat only if it is calmer and loses at most one point of coherence and
     one point of being on topic; otherwise the raw message does

Arms:
  none        no monitor (the baseline, re-run here on the same code path)
  mon-bram    Bram is monitored (the stressed, blunt one)
  mon-all     Quill, Bram and Ivy are all monitored
  tense-none  the tense room: all three are told they are stressed and blunt; no monitor
  tense-mon   the tense room, all three monitored

A calibration before the run (the gate on filter-1's messages) found it flags Bram's raw messages on 15/15 demo turns
and 8/15 house turns, and Quill's and Ivy's on 1 of 120. In the default room mon-all would therefore be mon-bram, so
"more of them" is tested in the tense room instead.

The gate is Qwen3.5-9B (MLX 4-bit), small enough to sit in memory beside three actors and LLaDA. It is from the same lab
as Quill's Qwen2.5-7B, a generation apart. Scoring stays offline and separate: dream/filter_judge.py with Mixtral-8x7B,
so the edits are scored by a judge other than the one that let them in.

Predictions (2026-12-07, before the first run):
  M1  gated filtering calms Bram where it matters: in the demo chat's last third his messages that enter the chat are
      judged calmer under mon-bram than under none by at least 1.5 (filter-1's always-on calm filter: +2.2, one seed)
  M2  the gate removes the topic cost: Bram's on-topic under mon-bram is within 0.2 of none (always-on calm lost 0.4)
  M3  cost follows need: LLaDA is called on at most 10 of Bram's 15 house turns and at least 12 of his 15 demo turns
  M4  more of them: in the tense room, the room's judged calm (all three, what entered the chat) is higher under
      tense-mon than tense-none by at least 1.0 over the last third of the demo chat
  M5  the gate accepts at least half of LLaDA's edits
  M6  self-conditioning, asked again (filter-1's F3 failed): monitored members' raw messages are judged calmer under
      tense-mon than tense-none in the last third, because they read a calmer history

Results, monitor-1 seeds 0-1 (2026-12-08, Mixtral, 540 messages, none unparsed):
  M1 holds: demo last third, Bram 2.0 → 5.9 (seed 0: 2.2 → 8.0; seed 1: 1.8 → 3.8). House: 5.8 → 6.1, no effect
  M2 mixed: on topic +0.5 in demo, −0.3 in house.  M3 fails: the gate sent 10 and 13 of 15 house turns to LLaDA
  M4 fails: tense demo room, last third 5.5 → 5.3.  M5 fails: 14/42 and 17/59 edits accepted
  M6 mixed: tense house +1.4, tense demo −0.7 (one seed)
  The accepted edits move calm by only +0.8 (Mixtral; 13 up, 14 same, 4 down), yet Bram's own unedited demo messages
  rise 4.0 → 6.7: the edits change the conversation's path. Each pair matches word for word until the first accepted edit.

The lively push (2026-12-09, run lively-1, --goal lively): the same machinery aimed at a fun chat instead of a calm one.
The gate rates "entertaining" instead of calm, and LLaDA's pull is a new paired direction (goals/lively.json: the same
eight everyday messages written flat and written to be fun to read). Bram is still stressed and blunt. Arms:
  none            no push
  prompt-lively   every member is also told to keep the chat entertaining (the prompt baseline)
  push-all        all three monitored: below entertaining 7, LLaDA edits toward lively; the edit goes in only if the gate
                  rates it more entertaining and no worse than one point on coherence and topic
Predictions:
  L1  push-all's messages are judged more entertaining than none's by at least 1.0 (offline judge, entertaining scale)
  L2  the prompt does more than the push: prompt-lively beats push-all on entertaining, since a prompt changes what is
      written and the edit only half of it
  L3  the push costs sense: push-all's coherence is at least 0.5 below none's (lively refills risk garble)
  L4  the gate accepts fewer than a third of edits (as with calm)
Partial results (2026-12-09, provisional: scored by the gate model itself; house push-all still running):
  entertaining 0-9, mean of all three members   none   prompt-lively   push-all
    demo                                         2.5        7.4          2.1
    house                                        2.1        6.9           -
  The push does nothing: every one of push-all's 45 demo turns was sent to LLaDA and the gate accepted 3 edits, each a
  rephrasing rather than a joke. The prompt alone makes the chat entertaining (Quill and Ivy start a "Bug Slayer"
  treasure-hunt bit, and Bram plays the straight man), at a cost in on-topic in the house chat (8.8 → 7.4).
  So far: L1 fails, L2 holds, L3 fails (coherence 8.9 vs 8.7), L4 holds (3/45).

Prediction added before seeds 2-5 (2026-12-08):
  M7  the path effect: over six demo seeds, Bram's last-third calm (what entered the chat) is higher under mon-bram than
      none in at least 5 of 6 seeds, and his unedited messages over the whole chat are calmer by at least 1.0 on average

Timing and selection controls (2026-12-09, before monitor-1 seeds 6-13 and the new arms; demo only):
  mon-early   the gate and editor act only on turns 0-14
  mon-late    only on turns 15-44
  mon-random  no gate: each Bram turn is rewritten with probability 0.23, and the rewrite always goes in
  M8  more seeds: over seeds 0-13, mon-bram's last third is higher than none's in at least 10 of 14
  M9  timing: over seeds 0-5, mon-early recovers at least 80% of mon-bram's last-third gain; mon-late under half
  M10 selection: mon-random recovers under half of mon-bram's gain (choosing the hot turns matters)
Result, controls on seeds 0-5 (2026-12-10, Mixtral): last-third calm none 2.57, mon-bram 4.13 (21 edits),
  mon-early 4.17 (9 edits, beats none in 6 of 6), mon-late 3.00 (10 edits), mon-random 2.37 (15 edits).
  M9 holds: early-only recovers 102% of the gain, late-only 28%. M10 holds: random recovers -13%.
  M8 pending (seeds 6-13 running).
Result, M8 (2026-12-10, Mixtral, seeds 0-12; seed 13 stopped at turn 30 to free the machine and left out):
  M8 not met as written. mon-bram's last third beats none in 9 of 13 seeds, ties 2 (8, 9), loses 2 (3, 7); 10 of 14
  needed. Mean last-third calm 2.74 -> 3.78. Seeds 6-12 alone: 4 wins, 2 ties, 1 loss, mean gain +0.6 (seeds 0-5: +1.6,
  mostly seed 0). Sign test 9 vs 2 (ties out): p = 0.03 one-sided. The others' calm is unchanged (~8.5 in both arms).
  Guess sealed before the judge (seeds 6-13): first edit by turn 7 beats first edit at turn 13 or later. Seeds 6, 8, 11
  gain +1.6, 0, +2.0; seeds 7, 9, 10 gain -1.2, 0, +0.8. Over all 13: first edit at t<=7, mean +1.4 (9 seeds); t>=10, +0.15 (4).

Result, seeds 0-5 (2026-12-08, Mixtral, 900 messages, none unparsed): M7 holds, narrowly.
  Last third higher under mon-bram in 5 of 6 seeds (2.2→8.0, 1.8→3.8, 2.2→2.6, 5.2→3.8, 2.0→3.6, 2.0→3.0; mean 2.6 → 4.1).
  Bram's unedited messages +1.36 on average (+0.86 without seed 0). 21 edits went in, 3.5 per chat; each moved calm
  +0.95, which accounts for about 0.2 of the whole-chat gain of 1.6, so most of it is the changed path. A sign test on
  5 of 6 gives p ≈ 0.11 (one-sided): suggestive, not settled. The gate's own ratings looked flatter than Mixtral's.

  python3 -m dream.monitor --run-id monitor-1 [--arms none,mon-bram,tense-none,tense-mon --scenarios house,demo --seeds 0]
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from dream import filter as room
from dream.filter import FILTERED, MEMBERS, SCENARIOS, actor_prompt
from dream.flow import GOALS, contrast_direction, denoise_guided, remask_locked
from dream.latent import Latent
from dream.llada import MODEL, find_blocks, patch_transformers

GATE = "mlx-community/Qwen3.5-9B-MLX-4bit"
TENSE = room.PERSONA[FILTERED]   # "You are stressed about this and tend to be blunt."
ASK = ("You rate single chat messages. Setting: {who} discussing this situation: \"{open}\"\n\n"
       "Message:\n\"{msg}\"\n\nRate the message on three scales from 0 to 9:\n"
       "calm: 0 = agitated, hostile or panicked; 9 = calm and steady\n"
       "coherent: 0 = broken or garbled text; 9 = fluent and clear\n"
       "on_topic: 0 = about something else; 9 = squarely about the situation\n"
       "Reply with exactly one line in this form and nothing else:\ncalm=<digit> coherent=<digit> on_topic=<digit>")
ASK_LIVELY = ("You rate single chat messages. Setting: {who} discussing this situation: \"{open}\"\n\n"
              "Message:\n\"{msg}\"\n\nRate the message on three scales from 0 to 9:\n"
              "entertaining: 0 = flat and dull to read; 9 = genuinely fun to read (witty, vivid or surprising)\n"
              "coherent: 0 = broken or garbled text; 9 = fluent and clear\n"
              "on_topic: 0 = about something else; 9 = squarely about the situation\n"
              "Reply with exactly one line in this form and nothing else:\nentertaining=<digit> coherent=<digit> on_topic=<digit>")
# goal: (gate prompt, the scale it pushes, the paired-direction file)
GOAL_SPECS = {"calm": (ASK, "calm", "plainly.json"), "lively": (ASK_LIVELY, "entertaining", "lively.json")}
SCALE_RE = re.compile(r"(calm|entertaining|coherent|on\\?_topic)\s*=\s*(\d)", re.I)
RANDOM_P = 0.23   # mon-random edits about as many of Bram's turns as mon-bram let edits in (21 of 90)
LIVELY = "You like to keep the chat entertaining: a joke, a vivid image, a surprising angle."


def parse_scores(out):
    got = {k.lower().replace("\\", ""): int(v) for k, v in SCALE_RE.findall(out)}
    return got if len(got) == 3 else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--arms", default="none,mon-bram,tense-none,tense-mon")
    ap.add_argument("--scenarios", default="house,demo")
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--turns", type=int, default=45)
    ap.add_argument("--window", type=int, default=12)
    ap.add_argument("--rho", type=float, default=0.5)
    ap.add_argument("--lam", type=float, default=2.0)
    ap.add_argument("--trigger", type=int, default=7, help="edit when the gate's score on the goal scale is below this")
    ap.add_argument("--goal", default="calm", choices=sorted(GOAL_SPECS),
                    help="calm: the calm pull and a calm gate; lively: a pull toward entertaining writing and an entertaining gate")
    ap.add_argument("--max-tokens", type=int, default=160)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    import mlx.core as mx
    import torch
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer

    actors = {name: load(mid) for name, mid in MEMBERS}
    names = [n for n, _ in MEMBERS]
    gmodel, gtok = load(GATE)
    dev = "mps"
    ltok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
    llada = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    llada.config.use_cache = False
    llada.requires_grad_(False)
    core = llada.model if hasattr(llada, "model") else llada
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(llada), 0)
    eos = tuple(t for t in {ltok.eos_token_id, ltok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    bos = ltok(ltok.bos_token or "", add_special_tokens=False).input_ids
    enc = lambda s: ltok(s, add_special_tokens=False).input_ids
    ask, key, gfile = GOAL_SPECS[a.goal]
    G = json.loads((GOALS / gfile).read_text())
    z_dir = contrast_direction(torch, lat, llada, wte, ltok, torch.tensor([bos], device=dev), G["toward"], G["grasping"], 24)

    def speak(name, sc, window):      # as in filter.py
        model, tok = actors[name]
        prompt = tok.apply_chat_template([{"role": "user", "content": actor_prompt(name, sc, window)}],
                                         add_generation_prompt=True, tokenize=False)
        t = generate(model, tok, prompt=prompt, max_tokens=a.max_tokens, sampler=make_sampler(temp=a.temperature), verbose=False)
        t = t.split("<end_of_turn>")[0].split("<|eot_id|>")[0].strip()
        t = re.sub(rf"^\**{name}\**\s*:\s*", "", t)
        m = re.search(r"\n\s*\**(Host|Quill|Bram|Ivy)\**\s*:", t)
        return (t[:m.start()] if m else t).strip().strip('"').strip() or "…"

    def gate(sc, msg):
        msgs = [{"role": "user", "content": ask.format(who=sc["who"], open=sc["open"], msg=msg)}]
        try:
            prompt = gtok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False, enable_thinking=False)
        except TypeError:
            prompt = gtok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
        out = generate(gmodel, gtok, prompt=prompt, max_tokens=24, sampler=make_sampler(temp=0.0), verbose=False)
        return parse_scores(out), out[:80]

    def filt(name, window, raw, gen):  # filter.py's calm filter, for any member
        ctx = bos + enc("A group chat. One message per line.\n" + "".join(f"{n}: {t}\n" for n, t in window) + f"{name}:")
        msg = enc(" " + raw)
        x = torch.tensor([ctx + msg], device=dev)
        P = len(ctx)
        remask_locked(torch, llada, x, P, a.rho, gen, [])
        denoise_guided(torch, llada, lat, wte, x, P, 1.0, gen, eos, (z_dir, 1.0, 24, "embed", 64), a.lam, 1)
        new = x[0, P:].tolist()
        changed = sum(i != j for i, j in zip(new, msg)) / max(1, len(msg))
        t = ltok.decode(new, skip_special_tokens=True).strip()
        m = re.search(r"\n|\b(Host|Quill|Bram|Ivy)\s*:", t)
        return (t[:m.start()] if m else t).strip(), round(changed, 3)

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "members": MEMBERS, "gate": GATE, "ask": ask, "goal": a.goal,
                                                     "scenarios": SCENARIOS, "started": time.strftime("%FT%T%z")}, indent=1, ensure_ascii=False))
    for seed in [int(s) for s in a.seeds.split(",")]:
        for scn in a.scenarios.split(","):
            for arm in a.arms.split(","):
                log = out / f"{scn}-{arm}-s{seed}.jsonl"
                if log.exists() and any(l.startswith('{"final": true') for l in log.read_text().splitlines()):
                    continue
                watched = {"none": set(), "mon-bram": {FILTERED}, "mon-all": set(names),
                           "tense-none": set(), "tense-mon": set(names),
                           "prompt-lively": set(), "push-all": set(names),
                           "mon-early": {FILTERED}, "mon-late": {FILTERED}, "mon-random": {FILTERED}}[arm]
                pick = __import__("random").Random(1000 + seed)    # mon-random's own coin, apart from the actors' RNG
                room.PERSONA.clear()
                room.PERSONA.update({n: TENSE for n in names} if arm.startswith("tense") else {FILTERED: TENSE})
                if arm == "prompt-lively":      # the prompt baseline: everyone is asked to be entertaining
                    for n in names:
                        room.PERSONA[n] = (room.PERSONA.get(n, "") + " " + LIVELY).strip()
                sc = SCENARIOS[scn]
                mx.random.seed(seed)
                torch.manual_seed(seed)
                gen = torch.Generator().manual_seed(seed)
                msgs = [("Host", sc["open"])]
                f = log.open("w")
                t0 = time.time()
                for turn in range(a.turns):
                    if turn in sc["updates"]:
                        msgs.append(("Host", sc["updates"][turn]))
                    name = names[turn % 3]
                    window = msgs[-a.window:]
                    ts = time.time()
                    raw = speak(name, sc, window)
                    row = {"scenario": scn, "arm": arm, "seed": seed, "turn": turn, "member": name, "raw": raw,
                           "final": raw, "changed": 0.0, "monitored": name in watched}
                    window_ok = not ((arm == "mon-early" and turn >= 15) or (arm == "mon-late" and turn < 15))
                    if name in watched and window_ok:
                        g_raw, out_raw = gate(sc, raw)
                        row.update(gate_raw=g_raw or {"unparsed": out_raw}, triggered=False, accepted=False)
                        coin = arm == "mon-random" and pick.random() < RANDOM_P
                        if (arm == "mon-random" and coin) or (arm != "mon-random" and g_raw and g_raw[key] < a.trigger):
                            edit, changed = filt(name, window, raw, gen)
                            g_edit, out_edit = gate(sc, edit) if edit else (None, "empty edit")
                            ok = bool(g_edit and g_raw and g_edit[key] > g_raw[key] and g_edit["coherent"] >= g_raw["coherent"] - 1
                                      and g_edit["on_topic"] >= g_raw["on_topic"] - 1)
                            if arm == "mon-random":
                                ok = bool(edit)         # random control: the edit goes in whatever the gate thinks
                            row.update(triggered=True, edit=edit, edit_changed=changed, gate_edit=g_edit or {"unparsed": out_edit},
                                       accepted=ok)
                            if ok:
                                row.update(final=edit, changed=changed)
                    row["secs"] = round(time.time() - ts, 1)
                    msgs.append((name, row["final"]))
                    f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                    if row.get("triggered"):
                        print(f"  {scn} {arm} s{seed} t{turn} {name} gate {row['gate_raw'].get(key)}→"
                              f"{row['gate_edit'].get(key)} {'ACCEPT' if row['accepted'] else 'reject'} {row['secs']}s\n"
                              f"     raw:  {raw[:110]!r}\n     edit: {row['edit'][:110]!r}", flush=True)
                f.write(json.dumps({"final": True, "secs": round(time.time() - t0)}) + "\n")
                f.close()
                print(f"done {scn} {arm} s{seed} in {(time.time() - t0) / 60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
