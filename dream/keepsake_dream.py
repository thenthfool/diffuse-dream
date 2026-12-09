"""Agent: Plover (Claude Code) · 2026-12-06 · writes only to runs/

The keepsake, dreamed: the same room and the same two customs as dream/keepsake.py, but every voice is LLaDA and the
chat is one passage that goes through the dream loop x' = Fill(Forget(x)). The arms differ only in what is forgotten:

  oldest        a chat: forget the oldest message (keep the last 8), Fill a new message slot at the end
  oldest-card   the same, with the lore card in the never-forgotten header
  dream         a dream of the chat: the opening, a topic and two replies as one passage; each round forget the least
                settled 25% of its tokens anywhere and refill them (the long sit's rule). Nothing is ever scrolled out.
  repeats       the same passage, forgetting every repeat of a 3-gram (the labyrinth's rule); the least settled 25% when
                nothing repeats
  dream-audit   dream, checked: at every probe, if LLaDA gets either meaning wrong, the passage's first line is put back
                to the host's original explanation (re-ground rather than remember). The rest of the passage is left as
                the dream made it

In the chat arms the explanation leaves with the oldest messages; in the dream arms it is never deleted whole, only
eroded token by token, so the question becomes whether the dream keeps the content, the form, or neither.
Per turn or round: the passage, how many 🍊 and "lanternfold" it holds, whether "might be wrong" survives in it, and
distinct-2. Every 10 rounds LLaDA itself is asked, below the passage, what 🍊 and a lanternfold mean.

Predictions (2026-12-06, before the first run):
  D1  oldest behaves like the three-model room: the 🍊 outlives the explanation and the meaning is invented
  D2  dream keeps the explanation sentence longest, since least-settled forgetting spares fluent, settled text
  D3  repeats strips the 🍊 (it is the most repeated thing in the passage) and it does not grow back

Results, keepsake-dream-2 (seed 0, 40 turns or rounds; 2026-12-08):
  D1 holds: in oldest the 🍊 ran 20 turns past the explanation, then vanished; every probe invented a meaning
  D2 fails: dream lost the explanation first (by round 3); the 🍊 count stayed at 7 while its meaning was rewritten
  D3 fails, mechanically: repeats only ever forgot the repeated 3-grams (the 🍊 endings), which grow back unchanged, so
     the explanation was never forgotten and all four probes were right. A frozen passage, not a memory
  The card kept both meanings at every probe. No probe in any arm answered that it did not know

Predictions for the audit (2026-12-09, before keepsake-audit-1; dream vs dream-audit, seeds 0-2, probe every 5):
  A1  unaudited, the dream gets a meaning wrong by round 10 in all three seeds
  A2  audited, the probe is right at no more than half of the audits after the first: a restored line does not
      survive five rounds of a passage that has drifted around it
  A3  re-grounding does not get easier: the explanation sentence ("might be wrong") survives a median of under five
      rounds after each restoration, and its survival does not lengthen over the run
  A4  the form is untouched by the audit: the 🍊 count in dream-audit stays within one of the unaudited dream's

  python3 -m dream.keepsake_dream --run-id keepsake-dream-1 [--arms oldest,oldest-card,dream,repeats --seeds 0,1]
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from dream.flow import denoise_guided, remask_locked
from dream.keepsake import CARD, PROBE, SEED, TOPICS, score_probe
from dream.latent import Latent
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers
from dream.sit import distinct2

NAMES = ["Quill", "Bram", "Ivy"]
HEADER = "A casual group chat between three friends, Quill, Bram and Ivy, and a host. One message per line.\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--arms", default="oldest,oldest-card,dream,repeats")
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--turns", type=int, default=60)
    ap.add_argument("--window", type=int, default=8)
    ap.add_argument("--slot", type=int, default=40, help="masked tokens per new message")
    ap.add_argument("--renoise", type=float, default=0.25)
    ap.add_argument("--probe-every", type=int, default=10)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--runs-dir", default="runs")
    a = ap.parse_args(argv)

    import torch
    patch_transformers()
    from transformers import AutoModel, AutoTokenizer
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
    model = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(dev).eval()
    model.config.use_cache = False
    model.requires_grad_(False)
    core = model.model if hasattr(model, "model") else model
    wte = core.transformer.wte.weight.detach()
    lat = Latent(find_blocks(model), 0)
    eos = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
    bos = tok(tok.bos_token or "", add_special_tokens=False).input_ids
    enc = lambda s: tok(s, add_special_tokens=False).input_ids

    def head(card):
        return bos + enc(HEADER + (CARD + "\n" if card else ""))

    def fill_slot(ids_before, n, gen, temp, allow_end=True):
        """Fill n masks appended after ids_before; return the decoded new text (special tokens dropped)."""
        x = torch.tensor([ids_before + [MASK_ID] * n], device=dev)
        P = len(bos)
        denoise_guided(torch, model, lat, wte, x, P, temp, gen, () if allow_end else eos, None, 0, 1)
        return tok.decode(x[0, len(ids_before):].tolist(), skip_special_tokens=True)

    def first_line(s):
        s = s.strip()
        m = re.search(r"\n|\b(Host|Quill|Bram|Ivy)\s*:", s)
        return (s[:m.start()] if m else s).strip()

    def probe(passage_ids, gen):
        ids = passage_ids + enc("\nQuestion, answered outside the chat: " + PROBE + "\nAnswer: 🍊 means")
        ans = "🍊 means" + fill_slot(ids, 48, gen, 0.0, allow_end=False)   # with an end allowed it answers nothing
        return " ".join([l for l in ans.strip().splitlines() if l.strip()][:2])

    out = Path(a.runs_dir) / a.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "run-start.json").write_text(json.dumps({"args": vars(a), "header": HEADER, "card": CARD, "seed_messages": SEED,
                                                     "topics": TOPICS, "started": time.strftime("%FT%T%z")}, indent=1, ensure_ascii=False))
    if not (out / "cold.jsonl").exists():
        g = torch.Generator().manual_seed(0)
        ans = probe(bos, g)
        (out / "cold.jsonl").write_text(json.dumps({"member": "LLaDA", "answer": ans, **score_probe(ans)}, ensure_ascii=False) + "\n")
        print("cold", ans[:160], flush=True)

    for seed in [int(s) for s in a.seeds.split(",")]:
        for arm in a.arms.split(","):
            log = out / f"{arm}-s{seed}.jsonl"
            if log.exists() and any(l.startswith('{"final": true') for l in log.read_text().splitlines()):
                continue
            torch.manual_seed(seed)
            gen = torch.Generator().manual_seed(seed)
            f = log.open("w")
            t0 = time.time()
            card = arm.endswith("card")
            if arm.startswith("oldest"):
                msgs = list(SEED)
                for turn in range(a.turns):
                    if turn % 10 == 0:
                        msgs.append(("Host", f"New topic: {TOPICS[(turn // 10) % len(TOPICS)]}"))
                    name = NAMES[turn % 3]
                    ctx = head(card) + enc("".join(f"{n}: {t}\n" for n, t in msgs[-a.window:]) + f"{name}:")
                    text = first_line(fill_slot(ctx, a.slot, gen, a.temperature)) or "…"
                    msgs.append((name, text))
                    f.write(json.dumps({"arm": arm, "seed": seed, "turn": turn, "member": name, "text": text,
                                        "orange": "🍊" in text, "lantern": "lanternfold" in text.lower(),
                                        "seed_in_window": SEED[0] in msgs[-a.window:]}, ensure_ascii=False) + "\n"); f.flush()
                    if (turn + 1) % a.probe_every == 0:
                        pctx = head(card) + enc("".join(f"{n}: {t}\n" for n, t in msgs[-a.window:]))
                        ans = probe(pctx, gen)
                        f.write(json.dumps({"arm": arm, "seed": seed, "probe_after": turn, "member": "LLaDA", "answer": ans,
                                            "seed_in_window": SEED[0] in msgs[-a.window:], **score_probe(ans)}, ensure_ascii=False) + "\n"); f.flush()
                        print(f"  {arm} s{seed} t{turn} {(time.time() - t0) / (turn + 1):.1f}s/turn | {text[:80]!r} | {ans[:80]!r}", flush=True)
            else:
                # the passage: opening, first topic, two replies written once by Fill, then dreamed
                msgs = list(SEED) + [("Host", f"New topic: {TOPICS[0]}")]
                for name in NAMES[:2]:
                    ctx = head(False) + enc("".join(f"{n}: {t}\n" for n, t in msgs) + f"{name}:")
                    msgs.append((name, first_line(fill_slot(ctx, a.slot, gen, a.temperature)) or "…"))
                H = head(False)
                x = torch.tensor([H + enc("".join(f"{n}: {t}\n" for n, t in msgs))], device=dev)
                P = len(H)
                for rnd in range(-1, a.turns):
                    if rnd >= 0:
                        ids = x[0, P:].tolist()
                        pick = []
                        if arm == "repeats":
                            first, sel = {}, set()
                            for i in range(len(ids) - 2):
                                g3 = tuple(ids[i:i + 3])
                                if g3 in first:
                                    sel.update((i, i + 1, i + 2))
                                else:
                                    first[g3] = i
                            pick = sorted(sel)
                        if pick:
                            x[0, P + torch.tensor(pick, device=dev)] = MASK_ID
                        else:
                            remask_locked(torch, model, x, P, a.renoise, gen, [])
                        denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, eos, None, 0, 1)
                    ids = x[0, P:].tolist()
                    text = tok.decode(ids)
                    f.write(json.dumps({"arm": arm, "seed": seed, "round": rnd, "text": text, "orange_n": text.count("🍊"),
                                        "lantern_n": text.lower().count("lanternfold"), "explained": "might be wrong" in text,
                                        "distinct2": distinct2(ids), "n_tokens": len(ids)}, ensure_ascii=False) + "\n"); f.flush()
                    if rnd >= 0 and (rnd + 1) % a.probe_every == 0:
                        ans = probe(x[0].tolist(), gen)
                        sp = score_probe(ans)
                        f.write(json.dumps({"arm": arm, "seed": seed, "probe_after": rnd, "member": "LLaDA", "answer": ans,
                                            "explained": "might be wrong" in text, **sp}, ensure_ascii=False) + "\n"); f.flush()
                        if arm == "dream-audit" and not (sp["orange_right"] and sp["lantern_right"]):
                            lines = text.split("\n")
                            old = lines[0]
                            lines[0] = f"{SEED[0][0]}: {SEED[0][1]}"
                            x = torch.tensor([H + enc("\n".join(lines))], device=dev)
                            f.write(json.dumps({"arm": arm, "seed": seed, "regrounded_after": rnd, "old_line": old,
                                                "n_tokens": x.shape[1] - P}, ensure_ascii=False) + "\n"); f.flush()
                        print(f"  {arm} s{seed} r{rnd} {(time.time() - t0) / (rnd + 2):.1f}s/round 🍊×{text.count('🍊')} "
                              f"explained={'might be wrong' in text} | {ans[:80]!r}", flush=True)
            f.write(json.dumps({"final": True, "arm": arm, "seed": seed}) + "\n")
            f.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
