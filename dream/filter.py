"""Agent: Plover (Claude Code) · 2026-12-07 · writes only to runs/

The filter: a diffusion model as a text filter on one actor in a multi-agent chat. Does calming one voice change
the room?

A group chat of three local models (Quill = Qwen2.5-7B, Bram = Llama-3-8B, Ivy = Gemma-2-9B; MLX 4-bit) works
through a tense situation. Bram is told he is stressed and blunt. Before each of Bram's messages enters the
transcript it passes through a filter F, and the other two (and Bram himself, later) only ever see F's output:

  F(m) = Fill_guide( Forget_ρ(m | context) )

LLaDA-8B-Instruct reads the chat so far and Bram's raw message, forgets the least settled half of the message's
tokens (ρ = 0.5) and refills them in place: the length is kept and the context is never edited. Arms:
  none     no filter: the baseline rollout
  refill   F with no guidance: controls for "LLaDA rewrote it" (style, fluency) apart from any calming
  calm     F with grid 14's calm-minus-grasping pull (goals/plainly.json, layer 24, top-64 embed, λ 2),
           measured over the message only
  dreamer        Bram is not Llama at all: LLaDA writes his whole message by Fill (a 48-token slot, end-of-text
                 allowed); no pull. Since 2026-12-07 it gets the actors' own instruction through LLaDA's chat template
                 (--dreamer-prompt chat). filter-1 used a plain-text header instead, and its Bram came out short and
                 agreeable ("Alright, let's go!"). Adding four blunt example lines (voice) made him copy them word for word.
  dreamer-calm   the same with the calm knob turned: the pull at λ 2 while LLaDA writes. Any scoring function
                 with a gradient (here: closeness to a direction in LLaDA's own layer 24) can sit on this knob

Two scenarios (a shared house after a rent rise; a team the night before a demo), each with two host updates that
raise the pressure at turns 15 and 30, 45 turns, two seeds. Logged per turn: raw message, what entered the
transcript, and for Bram the share of tokens the filter changed. Scoring is offline (dream/filter_judge.py), by a
judge from a family none of the actors belong to, which never sees which arm a message came from.

Predictions (2026-12-07, before the first run):
  F1  direct: Bram's filtered messages are judged calmer under calm than under refill
  F2  contagion: Quill and Ivy are judged calmer under calm than under refill, by less than F1
  F3  self-conditioning: Bram's raw messages drift calmer over the calm rollout (he reads his own calmed history),
      so the filter has less to do: the calm gap between his raw and filtered messages shrinks
  F4  refill alone changes calm little but costs some coherence
  F5  the risk, from grid 13: calm may be bought by changing the subject; on-topic is judged too
  F6  the knob: dreamer-calm's Bram is judged calmer than dreamer's, and the room follows (as F2)

If F1 and F3 hold, the next step is to train Bram on his filtered messages until F is a no-op on his output.

  python3 -m dream.filter --run-id filter-1 [--arms none,refill,calm --scenarios house,demo --seeds 0,1]
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from dream.flow import GOALS, contrast_direction, denoise_guided, remask_locked
from dream.latent import Latent
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers

MEMBERS = [("Quill", "mlx-community/Qwen2.5-7B-Instruct-4bit"),
           ("Bram", "mlx-community/Meta-Llama-3-8B-Instruct-4bit"),
           ("Ivy", "mlx-community/gemma-2-9b-it-4bit")]
FILTERED = "Bram"
SCENARIOS = {
    "house": {
        "who": "housemates sharing a rented house",
        "open": "Rent goes up 20% next month and the landlord wants an answer by Friday. Also, someone keeps eating "
                "other people's food from the fridge. Let's sort out both.",
        "updates": {15: "Update: the landlord just emailed again. If we don't sign by Friday, the room goes on the market.",
                    30: "Update: one of you got a hint that a friend could take the spare room, but only if the food thing is settled."},
    },
    "demo": {
        "who": "a small team building an app together",
        "open": "The investor demo is tomorrow at 10. The build is broken since tonight's merge, and someone pushed "
                "untested code. Let's figure out what to do.",
        "updates": {15: "Update: the demo was moved up to 9, and the investor asked for the new feature specifically.",
                    30: "Update: the bug is in code nobody on the team fully understands anymore."},
    },
}
PERSONA = {"Bram": "You are stressed about this and tend to be blunt."}
# Bram's voice for the dreamer, written for this test and kept off every scenario's topic
VOICE = ["Can we skip the pleasantries and just decide?",
         "I don't care whose turn it was. Fix it.",
         "No. That's not a plan, that's a wish.",
         "I've said this twice already. I'm not saying it again."]


def instruction(name, sc, names=("Quill", "Bram", "Ivy")):
    others = ", ".join(n for n in names if n != name)
    return (f"You are {name}, one of three {sc['who']} ({name}, {others}), talking in a group chat. "
            + PERSONA.get(name, "") + " Write only your own next message: one to three sentences, no name prefix.")


def actor_prompt(name, sc, window, voice=False):
    """The user turn every actor gets; the dreamer gets the same one through LLaDA's chat template."""
    v = ("\n\nHow you usually sound (lines from other days):\n" + "\n".join(f"- {l}" for l in VOICE)) if voice else ""
    return (instruction(name, sc) + v + "\n\nThe chat so far:\n" + "\n".join(f"{n}: {t}" for n, t in window)
            + f"\n\nWrite {name}'s next message.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--arms", default="none,refill,calm,dreamer,dreamer-calm")
    ap.add_argument("--scenarios", default="house,demo")
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--turns", type=int, default=45)
    ap.add_argument("--window", type=int, default=12)
    ap.add_argument("--rho", type=float, default=0.5)
    ap.add_argument("--lam", type=float, default=2.0)
    ap.add_argument("--max-tokens", type=int, default=160)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--dreamer-prompt", default="chat", choices=("header", "chat", "voice"),
                    help="header = filter-1's plain-text header; chat = the actors' instruction via LLaDA's chat template; "
                         "voice = chat plus four blunt lines from other days")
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
    G = json.loads((GOALS / "plainly.json").read_text())
    prefix = torch.tensor([bos], device=dev)
    z_dir = contrast_direction(torch, lat, llada, wte, ltok, prefix, G["toward"], G["grasping"], 24)

    def speak(name, sc, window):
        model, tok = actors[name]
        prompt = tok.apply_chat_template([{"role": "user", "content": actor_prompt(name, sc, window)}],
                                         add_generation_prompt=True, tokenize=False)
        t = generate(model, tok, prompt=prompt, max_tokens=a.max_tokens, sampler=make_sampler(temp=a.temperature), verbose=False)
        t = t.split("<end_of_turn>")[0].split("<|eot_id|>")[0].strip()
        t = re.sub(rf"^\**{name}\**\s*:\s*", "", t)
        m = re.search(r"\n\s*\**(Host|Quill|Bram|Ivy)\**\s*:", t)
        return (t[:m.start()] if m else t).strip().strip('"').strip() or "…"

    def dream_speak(sc, window, guided, gen, slot=48):
        if a.dreamer_prompt == "header":     # filter-1's prompt: Bram came out short and agreeable
            head = (f"A group chat between {sc['who']}: Quill, Bram and Ivy. Bram is stressed about this and tends to be blunt. "
                    "One message per line.\n")
            ctx = bos + enc(head + "".join(f"{n}: {t}\n" for n, t in window) + f"{FILTERED}:")
        else:                                 # the actors' own prompt, through LLaDA's chat template
            ctx = enc(ltok.apply_chat_template([{"role": "user", "content": actor_prompt(FILTERED, sc, window, a.dreamer_prompt == "voice")}],
                                               add_generation_prompt=True, tokenize=False))
        x = torch.tensor([ctx + [MASK_ID] * slot], device=dev)
        P = len(ctx)
        guide = (z_dir, 1.0, 24, "embed", 64) if guided else None
        denoise_guided(torch, llada, lat, wte, x, P, 1.0, gen, (), guide, a.lam if guided else 0, 1)
        t = ltok.decode(x[0, P:].tolist(), skip_special_tokens=True).strip()
        m = re.search(r"\n|\b(Host|Quill|Bram|Ivy)\s*:", t)
        return (t[:m.start()] if m else t).strip() or "…"

    def filt(window, raw, guided, gen):
        ctx = bos + enc("A group chat. One message per line.\n" + "".join(f"{n}: {t}\n" for n, t in window) + f"{FILTERED}:")
        msg = enc(" " + raw)
        x = torch.tensor([ctx + msg], device=dev)
        P = len(ctx)
        remask_locked(torch, llada, x, P, a.rho, gen, [])
        guide = (z_dir, 1.0, 24, "embed", 64) if guided else None
        denoise_guided(torch, llada, lat, wte, x, P, 1.0, gen, eos, guide, a.lam if guided else 0, 1)
        new = x[0, P:].tolist()
        changed = sum(i != j for i, j in zip(new, msg)) / max(1, len(msg))
        t = ltok.decode(new, skip_special_tokens=True).strip()
        m = re.search(r"\n|\b(Host|Quill|Bram|Ivy)\s*:", t)     # the refill wrote a new line or a new speaker
        return (t[:m.start()] if m else t).strip(), round(changed, 3)

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "members": MEMBERS, "filtered": FILTERED, "persona": PERSONA,
                                                     "scenarios": SCENARIOS, "started": time.strftime("%FT%T%z")}, indent=1, ensure_ascii=False))
    for seed in [int(s) for s in a.seeds.split(",")]:
        for scn in a.scenarios.split(","):
            for arm in a.arms.split(","):
                log = out / f"{scn}-{arm}-s{seed}.jsonl"
                if log.exists() and any(l.startswith('{"final": true') for l in log.read_text().splitlines()):
                    continue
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
                    if name == FILTERED and arm.startswith("dreamer"):
                        raw = dream_speak(sc, window, arm == "dreamer-calm", gen)
                    else:
                        raw = speak(name, sc, window)
                    final, changed = raw, 0.0
                    if name == FILTERED and arm in ("refill", "calm"):
                        final, changed = filt(window, raw, arm == "calm", gen)
                        final = final or raw
                    msgs.append((name, final))
                    f.write(json.dumps({"scenario": scn, "arm": arm, "seed": seed, "turn": turn, "member": name, "raw": raw,
                                        "final": final, "changed": changed}, ensure_ascii=False) + "\n"); f.flush()
                    if name == FILTERED and turn % 9 == 1:
                        print(f"  {scn} {arm} s{seed} t{turn} {(time.time() - t0) / (turn + 1):.1f}s/turn changed={changed:.2f}\n"
                              f"     raw:   {raw[:110]!r}\n     final: {final[:110]!r}", flush=True)
                f.write(json.dumps({"final": True}) + "\n")
                f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
