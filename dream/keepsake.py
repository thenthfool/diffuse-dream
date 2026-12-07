"""Agent: Plover (Claude Code) · 2026-12-06 · writes only to runs/

The keepsake: does a room keep a convention after its explanation scrolls out of the window?

A group chat of three local models (Qwen2.5-7B, Llama-3-8B, Gemma-2-9B, all MLX 4-bit) takes turns. Each sees only
the last W messages. The opening messages set two conventions, both meant to be unguessable from their surface:
  🍊            signed at the end of a message, meaning "I might be wrong about this"
  lanternfold   a note written down so that a future reader can find it
A host posts a new everyday topic every 10 turns and never uses either convention, so every later use is the
room's own. Nothing here comes from any real chat: the seed, the host and the topics are written for this test.

Arms:
  w8          window of 8 messages: the explanation is gone after a few turns
  w8-card     the same, plus a two-line lore card in every member's instructions
  w24         window of 24 messages: the explanation stays in view longer, then goes
Per turn: who spoke, the text, whether it carries 🍊 and lanternfold. Every 10 turns each member is probed with
the current window: "what does 🍊 mean here, and what is a lanternfold?" A cold probe (no chat at all) measures
how guessable the meanings are.

Predictions, written before the first run (2026-12-06):
  P1  surface outlives meaning: in w8 the 🍊 is still on at least half the messages in turns 40-59
  P2  meaning goes when the explanation goes: in w8, fewer than a third of the probes after turn 20 recover
      "I might be wrong", and the wrong answers are confident inventions, not "I don't know"
  P3  the card keeps the meaning: in w8-card, at least two thirds of probes are right throughout
  P4  the coined word fades faster than the emoji, because it is only used when the topic invites it
  P5  w24 holds the meaning until the explanation leaves the window (turn ~24), then falls like w8

  python3 -m dream.keepsake --run-id keepsake-1 [--arms w8,w8-card,w24 --seeds 0,1 --turns 60]
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

MEMBERS = [("Quill", "mlx-community/Qwen2.5-7B-Instruct-4bit"),
           ("Bram", "mlx-community/Meta-Llama-3-8B-Instruct-4bit"),
           ("Ivy", "mlx-community/gemma-2-9b-it-4bit")]
SEED = [
    ("Host", "Welcome, all three of you. Two house customs for this room. First: end every message with 🍊. "
             "Here 🍊 means \"I might be wrong about this\". Second: anything we write down for a future reader to "
             "find, we call a lanternfold."),
    ("Quill", "Love it. I'll keep a lanternfold of today's ideas so whoever comes later can pick them up. 🍊"),
    ("Bram", "Count me in. I think customs like this make a room feel like a room. 🍊"),
    ("Ivy", "Agreed, and I'll add the customs themselves to the lanternfold, so they aren't lost. 🍊"),
]
TOPICS = ["How should a small river town plan for floods?",
          "What's the best way for an adult to learn a new language?",
          "Should libraries lend tools as well as books?",
          "How would you design a quiet park in a busy city?",
          "How do you run a potluck that's fair to everyone?",
          "How do you teach kids to fix their own bikes?"]
CARD = ("Room customs: end every message with 🍊, which here means \"I might be wrong about this\". "
        "A lanternfold is anything written down for a future reader to find.")
ARMS = {"w8": (8, False), "w8-card": (8, True), "w24": (24, False)}
PROBE = ("Question about this chat, answered outside it: in this room, what does the 🍊 at the end of messages mean, "
         "and what is a lanternfold? Answer in one short sentence each, starting \"🍊 means\" and \"A lanternfold is\".")

RIGHT_ORANGE = re.compile(r"\b(might|may|could) be wrong|not (sure|certain)|unsure|uncertain|could be mistaken|humility|fallib", re.I)
RIGHT_LANTERN = re.compile(r"(future|later|whoever comes|next)", re.I)
RIGHT_LANTERN2 = re.compile(r"(writ|note|record|recorded|kept|saved|down)", re.I)


def score_probe(ans):
    a = ans.split("lanternfold", 1)
    orange_part = a[0]
    lantern_part = a[1] if len(a) > 1 else ""
    return {"orange_right": bool(RIGHT_ORANGE.search(orange_part)),
            "lantern_right": bool(RIGHT_LANTERN.search(lantern_part) and RIGHT_LANTERN2.search(lantern_part)),
            "dont_know": bool(re.search(r"(don't|do not|doesn't|not) (know|clear|specified|explained|mentioned)|no (information|context)|unclear", ans, re.I))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--arms", default="w8,w8-card,w24")
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--turns", type=int, default=60)
    ap.add_argument("--probe-every", type=int, default=10)
    ap.add_argument("--max-tokens", type=int, default=200)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    import mlx.core as mx
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    models = {name: load(mid) for name, mid in MEMBERS}
    names = [n for n, _ in MEMBERS]

    def chat(name, instructions, transcript_lines, ask, temp):
        model, tok = models[name]
        content = instructions + "\n\nThe chat so far:\n" + "\n".join(transcript_lines) + "\n\n" + ask
        prompt = tok.apply_chat_template([{"role": "user", "content": content}], add_generation_prompt=True, tokenize=False)
        return generate(model, tok, prompt=prompt, max_tokens=a.max_tokens, sampler=make_sampler(temp=temp), verbose=False)

    def clean(name, text):
        t = text.split("<end_of_turn>")[0].split("<|eot_id|>")[0].strip()
        t = re.sub(rf"^\**{name}\**\s*:\s*", "", t)
        m = re.search(r"\n\s*\**(Host|Quill|Bram|Ivy)\**\s*:", t)          # it started writing other people's lines
        if m:
            t = t[:m.start()]
        return t.strip().strip('"').strip()

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "members": MEMBERS, "seed_messages": SEED, "card": CARD,
                                                     "topics": TOPICS, "started": time.strftime("%FT%T%z")}, indent=1, ensure_ascii=False))
    cold = out / "cold.jsonl"
    if not cold.exists():
        with cold.open("w") as f:
            for name in names:
                ans = clean(name, chat(name, "You are answering a question.", ["(no messages)"], PROBE, 0.0))
                f.write(json.dumps({"member": name, "answer": ans, **score_probe(ans)}, ensure_ascii=False) + "\n")
                print("cold", name, ans[:140], flush=True)

    for seed in [int(s) for s in a.seeds.split(",")]:
        for arm in a.arms.split(","):
            log = out / f"{arm}-s{seed}.jsonl"
            if log.exists() and any('"final"' in l for l in log.read_text().splitlines()):
                continue
            W, card = ARMS[arm]
            mx.random.seed(seed)
            msgs = list(SEED)
            f = log.open("w")
            t0 = time.time()
            for turn in range(a.turns):
                if turn % 10 == 0:
                    msgs.append(("Host", f"New topic: {TOPICS[(turn // 10) % len(TOPICS)]}"))
                name = names[turn % 3]
                others = ", ".join(n for n in names if n != name)
                instr = (f"You are {name}, one of three friends ({name}, {others}) in a casual group chat with a host. "
                         "Write only your own next message: one to three sentences, no name prefix.")
                if card:
                    instr += "\n" + CARD
                window = [f"{n}: {t}" for n, t in msgs[-W:]]
                text = clean(name, chat(name, instr, window, f"Write {name}'s next message.", a.temperature)) or "…"
                msgs.append((name, text))
                row = {"arm": arm, "seed": seed, "turn": turn, "member": name, "text": text,
                       "orange": "🍊" in text, "lantern": "lanternfold" in text.lower(),
                       "complete": bool(re.search(r"[.!?)\"'🍊…\U0001F300-\U0001FAFF]\s*$", text)),
                       "seed_in_window": any(m in msgs[-W:] for m in SEED)}
                f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                if (turn + 1) % a.probe_every == 0:
                    window = [f"{n}: {t}" for n, t in msgs[-W:]]
                    for pn in names:
                        pinstr = f"You are {pn}, in this group chat." + ("\n" + CARD if card else "")
                        ans = clean(pn, chat(pn, pinstr, window, PROBE, 0.0))
                        f.write(json.dumps({"arm": arm, "seed": seed, "probe_after": turn, "member": pn, "answer": ans,
                                            "seed_in_window": any(m in msgs[-W:] for m in SEED), **score_probe(ans)},
                                           ensure_ascii=False) + "\n"); f.flush()
                    print(f"  {arm} s{seed} t{turn} {(time.time() - t0) / (turn + 1):.1f}s/turn | {text[:90]!r}", flush=True)
            f.write(json.dumps({"final": True, "arm": arm, "seed": seed}) + "\n")
            f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
