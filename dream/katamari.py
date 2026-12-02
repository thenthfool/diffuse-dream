"""Agent: Plover (Claude Code) · 2026-12-01

Katamari mode: a dreamer whose memory grows by contact.

Left alone, the dream sheds (house → library, mother → cat, the falling dream freezes). A katamari collects.
A dreamer keeps a *ball*: the texts it has rolled up, each with its layer-24 lifted vector.

  day    Material arrives (a file of passages separated by blank lines: readings, notes, a room window).
         Nearest first, each passage sticks if it is within the ball's reach:
             ||e(item) - c(ball)||^2  <=  reach(n) = r0 * (1 + growth * ln(1 + n))
         where c is the unit mean of the ball's vectors and n its size. The ball grows as things stick, so
         passages too far at first can stick later the same day, and what is still too far waits in the
         ball's waiting list and is offered again the next day.
  night  The dreamer dreams from its last dream (or its first item), pulled toward today's catch (the unit
         mean of what stuck today) with the top-k embed pull. A round that pushes perplexity past
         --max-ppl-ratio × the start's is rolled back: the budget is fluency, not lambda.
  morning The night's final dream sticks to the ball, and a report is written: what stuck, what was too big,
         the dream's start and end.

State lives in <runs-dir>/katamari/<name>/ (ball.json, ball.npy, days/NNN.json); runs/ is not in git, so
private material (room windows, chants) stays local. Nothing is fetched or sent. `Dreamer` is reused by
dream/doors.py, which lets the ball choose which world to roll through each day.

  python3 -m dream.katamari --name fox --day-file today.txt [--rounds 8 --lam 2 --max-ppl-ratio 2]
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

from dream.flow import denoise_guided, lifted, remask_locked
from dream.latent import Latent
from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers


def passages(path):
    return [p.strip() for p in Path(path).read_text().split("\n\n") if p.strip()]


def add_args(ap):
    ap.add_argument("--name", required=True, help="the dreamer; its ball persists across days")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--read-layer", type=int, default=24)
    ap.add_argument("--r0", type=float, default=0.15, help="reach of an empty ball (squared distance; everyday sentences sit ~0.15 apart, code or legal text ~0.25 from them)")
    ap.add_argument("--growth", type=float, default=0.05, help="how fast reach grows with ln(1 + size)")
    ap.add_argument("--rounds", type=int, default=8)
    ap.add_argument("--renoise", type=float, default=0.3)
    ap.add_argument("--lam", type=float, default=2.0)
    ap.add_argument("--embed-topk", type=int, default=64)
    ap.add_argument("--max-ppl-ratio", type=float, default=2.0)
    ap.add_argument("--gen-len", type=int, default=64)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--runs-dir", default="runs")


class Dreamer:
    def __init__(self, a):
        import numpy as np
        import torch
        patch_transformers()
        from transformers import AutoModel, AutoTokenizer
        from dream.overseer import Overseer
        self.a, self.np, self.torch = a, np, torch
        self.dev = dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
        self.tok = tok = AutoTokenizer.from_pretrained(a.model, trust_remote_code=True)
        self.model = model = AutoModel.from_pretrained(a.model, trust_remote_code=True, dtype=torch.float16,
                                                       low_cpu_mem_usage=True).to(dev).eval()
        model.config.use_cache = False
        model.requires_grad_(False)
        core = model.model if hasattr(model, "model") else model
        self.wte = core.transformer.wte.weight.detach()
        self.lat = Latent(find_blocks(model), 0)
        self.banned = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
        self.judge = Overseer("watch")
        self.prefix = tok(tok.bos_token or "", add_special_tokens=False, return_tensors="pt").input_ids.to(dev)
        self.P = self.prefix.shape[1]
        self.home = Path(a.runs_dir) / "katamari" / a.name
        (self.home / "days").mkdir(parents=True, exist_ok=True)
        h = self.home
        self.ball = json.loads((h / "ball.json").read_text()) if (h / "ball.json").exists() else {"items": [], "dreams": [], "waiting": []}
        self.vecs = list(np.load(h / "ball.npy")) if (h / "ball.npy").exists() else []

    def embed(self, text):
        torch = self.torch
        ids = torch.cat([self.prefix, self.tok(text, add_special_tokens=False, return_tensors="pt").input_ids.to(self.dev)], 1)
        with torch.no_grad():
            return lifted(torch, self.lat, self.model, self.wte[ids], self.P, self.a.read_layer).cpu().numpy()

    def centre(self, vs):
        c = self.np.mean(vs, 0)
        return c / self.np.linalg.norm(c)

    def reach(self, n):
        return self.a.r0 * (1 + self.a.growth * math.log(1 + n))

    def dist(self, v):
        return float(((v - self.centre(self.vecs)) ** 2).sum())

    def live_day(self, texts, extra=None):
        """One day: roll up, dream, wake. `texts` are today's new passages; `extra` goes into the report."""
        a, np, torch, ball, vecs = self.a, self.np, self.torch, self.ball, self.vecs
        tok, model, lat, wte, P, dev = self.tok, self.model, self.lat, self.wte, self.P, self.dev
        day = len(list((self.home / "days").glob("*.json")))

        # --- day: roll up what is within reach, nearest first, until nothing more sticks ---
        pending = [{"text": w["text"], "arrived": w["arrived"], "vec": self.embed(w["text"])} for w in ball.get("waiting", [])] + \
                  [{"text": t, "arrived": day, "vec": self.embed(t)} for t in texts]
        stuck = []
        while pending:
            if not vecs:                                   # the first thing always sticks
                pending.sort(key=lambda p: len(p["text"]))
                best, d = pending[0], 0.0
            else:
                c = self.centre(vecs)
                for p in pending:
                    p["d"] = float(((p["vec"] - c) ** 2).sum())
                best = min(pending, key=lambda p: p["d"])
                d = best["d"]
                if d > self.reach(len(vecs)):
                    break
            pending.remove(best)
            vecs.append(best["vec"])
            item = {"text": best["text"], "source": "day", "day": day, "arrived": best["arrived"], "dist": round(d, 4),
                    "reach": round(self.reach(len(vecs) - 1), 4), **({"world": extra["door"]} if extra and "door" in extra else {})}
            ball["items"].append(item)
            stuck.append(item)
        left = []
        if vecs:
            c = self.centre(vecs)
            left = [{"text": p["text"], "arrived": p["arrived"], "dist": round(float(((p["vec"] - c) ** 2).sum()), 4)} for p in pending]
        ball["waiting"] = [{"text": p["text"], "arrived": p["arrived"]} for p in left]
        print(f"day {day}: {len(stuck)} stuck, {len(left)} too big for now; ball size {len(vecs)}, reach {self.reach(len(vecs)):.3f}", flush=True)

        # --- night: dream from the last dream, pulled toward today's catch ---
        frames = []
        if stuck:
            seed_text = ball["dreams"][-1]["text"] if ball["dreams"] else ball["items"][0]["text"]
            z = torch.tensor(self.centre(vecs[len(vecs) - len(stuck):]), device=dev)
            guide = (z, 1.0, a.read_layer, "embed", a.embed_topk)
            gen = torch.Generator().manual_seed(a.seed + day)
            torch.manual_seed(a.seed + day)
            ids = tok(seed_text, add_special_tokens=False).input_ids[: a.gen_len]
            x = torch.cat([self.prefix, torch.tensor([ids + [MASK_ID] * (a.gen_len - len(ids))], device=dev)], 1)
            denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, self.banned, None, 0, 1)

            def measure():
                text = tok.decode(x[0, P:].tolist())
                with torch.no_grad():
                    e = lifted(torch, lat, model, wte[x], P, a.read_layer)
                return text, {"ppl": round(self.judge.ppl(text), 2), "to_catch": round(float((e - z).pow(2).sum()), 4)}

            text, m = measure()
            ppl0 = m["ppl"]
            frames.append({"round": -1, "text": text, **m, "accepted": True})
            for rnd in range(a.rounds):
                before = x.clone()
                remask_locked(torch, model, x, P, a.renoise, gen, [])
                denoise_guided(torch, model, lat, wte, x, P, a.temperature, gen, self.banned, guide, a.lam, 1)
                text, m = measure()
                ok = m["ppl"] <= a.max_ppl_ratio * ppl0
                if not ok:
                    x = before
                frames.append({"round": rnd, "text": text, **m, "accepted": ok})
                print(f"  night r{rnd} {'ok ' if ok else 'back'} ppl={m['ppl']} to_catch={m['to_catch']} | {text[:100]!r}", flush=True)
            final = tok.decode(x[0, P:].tolist())
            # --- morning: the dream sticks to the ball ---
            vecs.append(self.embed(final))
            ball["dreams"].append({"day": day, "text": final, **({"world": extra["door"]} if extra and "door" in extra else {})})
            ball["items"].append({"text": final, "source": "dream", "day": day})
        else:
            print("nothing stuck today; no dream tonight", flush=True)

        (self.home / "ball.json").write_text(json.dumps(ball, indent=1, ensure_ascii=False))
        np.save(self.home / "ball.npy", np.stack(vecs))
        report = {"day": day, "at": time.strftime("%FT%T%z"), "args": vars(a), "stuck": stuck, "too_big": left,
                  "size": len(vecs), "reach": round(self.reach(len(vecs)), 4), "night": frames, **(extra or {})}
        (self.home / "days" / f"{day:03d}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
        print(f"morning: ball size {len(vecs)}; report {self.home / 'days' / f'{day:03d}.json'}", flush=True)
        return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    add_args(ap)
    ap.add_argument("--day-file", required=True, help="today's material: passages separated by blank lines")
    a = ap.parse_args(argv)
    Dreamer(a).live_day(passages(a.day_file))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
