"""Agent: Plover (Claude Code) · 2026-12-14 · Progressive Denoising Distillation (PDD), spec v2; spec v3 on 2026-12-22 (below). Nothing trained yet.

Why PDD. Post-training a chat behaviour (here: Bram staying calm) usually means RL against a judge: an LLM rates each
message, and the policy gradient turns one scalar per message into an update. That signal is sparse (one number for
~40 tokens), noisy, blind to *which* words were the problem, and gameable. A masked diffusion editor gives a much
richer signal. It knows which tokens to change (the positions it rewrites) and, because its calm pull is a gradient
(dream/flow.py: guidance), how each candidate word at each position would move the calm objective. PDD's point is to
train the LoRA on that dense, model-based signal instead of on a judge's scalar. The judge moves from producing the
training signal to evaluating the result.

Josh, 2026-12-14: "the point of PDD is that it's in principle possible to take gradients through the diffusion process
so that we can get more meaningful signals for updating the LoRA weights instead of relying on RL / LLM-as-a-Judge".

Notation. Actor pi_theta = Llama-3-8B-Instruct (Bram) + LoRA; pi_0 = the base model. Context c, draft m ~ pi_theta(.|c).
Teacher = LLaDA-8B-Instruct with the calm guidance of dream/monitor.py: rho = 0.5, lambda = 2, layer 24, top-64
candidates, direction d = unit(mean E24(steady) - mean E24(agitated)) over the 8 paired passages in goals/plainly.json.
At a masked position j the guidance standardizes, over LLaDA's 64 likeliest candidates K_j, the first-order change in
||E24 - d||^2 from placing candidate u there: z_j(u). The guided logits are l_j(u) - lambda * z_j(u).

Three levels of signal, from what the first proposal (11 Dec) specified to full gradients through the diffusion model:

  1. hard targets (PDD-hard, the 11 Dec spec). m' = Fill_g(Forget_rho(m|c)); C = positions m' changed. Keep the pair only
     if the gate passes it (calm < 7 before, calm rises, coherence and topic drop at most 1). Loss:
         L_hard = - sum_{i in C} log pi_theta(m'_i | c, m'_<i)  +  beta * KL(pi_theta || pi_0)
     Per-token targets, but each is one sampled refill, the gradient stops at the editor's output, and an LLM gate
     decides what counts. Only about a quarter of drafts yield a pair (Monitor-1: 45 of 195).

  2. soft targets (PDD-soft, new, the main test). No gate. For every draft, two complementary rho = 0.5 masks give every
     position a guided score vector z_j over K_j. Map LLaDA candidates to Llama-3 tokens with the same string (the
     bridge b; positions aligned by character span, see `bridge` below), and tilt the base model:
         pi*_j(v) = pi_0(v | c, m_<j) * exp(-lambda * z_j(b(v))) / Z_j      for v in b(K_j); tilt 1 elsewhere
         L_soft = sum_{j aligned} KL( pi*_j || pi_theta(. | c, m_<j) )
     pi*_j is the closed-form optimum of KL-regularized RL, pi_0 * exp(r / beta), with a dense reward
     r_j(v) = -lambda * z_j(v) for every candidate at every position and beta = 1. So the RL problem is solved token by
     token, in closed form, without sampling a reward or calling a judge. Caveats: the scores are first-order and local
     (each position scored with the rest of the draft fixed), and LLaDA conditions on both sides while the actor sees
     only the left.

  3. pathwise gradients (PDD-path, stage B, only if level 2 beats level 1). Feed the actor's straight-through one-hot
     tokens, mapped through b, into LLaDA and backpropagate the calm objective into the LoRA:
         L_path = || E24( LLaDA( B . onehot_ST(pi_theta) ) ) - d ||^2  +  beta * KL(pi_theta || pi_0)
     This is "gradients through the diffusion process" in full. It needs both models in one autodiff graph: the actor
     moves from MLX to PyTorch (fp16 Llama-3-8B + LoRA beside fp16 LLaDA, about 32 GB of weights on the 64 GB machine).
     Known risk from this project: unrestricted embedding gradients leave the token manifold (lambda 8 without the
     top-64 restriction took perplexity 128 -> 1,873; the BVP gradient arm turned text to noise), so the straight-through
     forward pass stays discrete and the KL anchor stays on.

Pre-checks (before any training):
  B0  measured 2026-12-14 (`python3 -m dream.pdd bridge`): on 780 of Bram's logged drafts, 99.4% of Llama-3 tokens
      (34,537 of 34,748) cover exactly the character span of one LLaDA token, and 99.3% the other way round. Across the
      whole vocabulary only 53% of LLaDA token strings are single Llama-3 tokens, so position alignment is not the
      bottleneck; candidate coverage may be.
  B1  to measure with the model: at aligned positions, at least 80% of the guided top-64 probability mass maps to single
      Llama-3 tokens. If it fails, level 2 renormalizes over the mapped candidates and reports the dropped mass.

Data and budget (replaces "collect 300 accepted pairs from monitored chats"; resolves the live-vs-offline question):
  - Contexts: Bram's turns in unedited base-model chats. 225 are logged (monitor-1 `none`, 13 demo + 2 house seeds);
    25 new unedited demo chats on training seeds 100-124 add 375, for 600 contexts. No editor runs inside these chats.
  - Drafts are on-policy: three rounds; each round the current actor writes 600 drafts at those contexts, signals are
    computed, and the LoRA is updated. Every arm gets the same 1,800 drafts, LoRA rank, steps per round and KL weight.
  - PDD-hard keeps only gated pairs: at Monitor-1's rate, about 400 of 1,800.
  - Cost is reported per arm: LLaDA passes (level 2: two forward-and-backward passes per draft), judge calls (level 2:
    none; RL: one per draft; PDD-hard: one per draft plus one per rewrite).

Arms (Bram runs; all evaluated with the editor off unless noted):
  A0  base: no adapter, no editor
  A1  runtime editor: base + gate + LLaDA (Monitor-1), the effect to match
  A2  PDD-hard: level 1 on calm rewrites
  A3  PDD-hard-refill: level 1 on unguided rewrites (g = 0), kept on the coherence and topic checks alone      [phase 2]
  A4  SFT-calm: cross-entropy on every token of the calm rewrites                                             [phase 2]
  A5  PDD-soft: level 2 with the calm direction d
  A6  PDD-soft-random: level 2 with a random unit direction (fixed seed) in place of d
  A7  RL-judge: KL-regularized policy gradient (GRPO-style, 4 drafts per context, 150 contexts a round so drafts match),
      reward = the gate's calm score (Qwen3.5-9B, 0-9), same KL weight
  A8  PDD-path: level 3                                                                                       [stage B]
Evaluation: 13 fresh demo seeds (200-212), Bram's mean calm over turns 30-44 from the blind Mixtral judge, sign tests
(ties as no-wins). A5 and A7 are also evaluated after rounds 1 and 2 (learning curves); the others at the end.

Predictions (fixed before training). P1-P5 are the 11 Dec predictions for the hard-target arm, carried over unchanged
except that A2 now trains on the matched 1,800-draft budget rather than 300 pairs from monitored chats:
  P1  A2 beats A0 on late-chat calm in at least 10 of 13 seeds, with a mean gain of at least +0.5
  P2  A2 beats A3 in at least 9 of 13
  P3  on A2's own drafts the calm teacher changes at most 2 points more tokens than unguided refill (base: 22% vs 17%)
  P4  no collateral damage: on-topic no lower than A0; mean length within 20%; no 3-gram above 20% of any message;
      at most a 5% drop on a fixed 100-prompt capability check
  P5  (exploratory) at matched calm, A2's KL to pi_0 on neutral prompts is below A4's
New, for the motivation:
  P6  the dense diffusion signal beats the judge's scalar reward: at 1,800 drafts, A5 beats A7 in at least 9 of 13 seeds
  P7  and needs fewer drafts: A5's mean calm at 600 drafts is no more than 0.2 below A7's at 1,800
  P8  soft beats hard: at 1,800 drafts, A5 beats A2 in at least 8 of 13 seeds
  P9  the direction matters: A5 beats A6 in at least 10 of 13 seeds
  P10 gentler than RL: A5 passes P4's checks, and its KL to pi_0 on neutral prompts is below A7's
If P6 fails, the motivation fails in this setting: a judge's scalar reward did as well. If A5 beats A0 but not A6, the
gain comes from training on LLaDA's candidate sets, not from calm. P3's fixed-point gap is reported for A2 and A5 at
every checkpoint as the convergence diagnostic.

Spec v3 (Plover, 22 Dec 2026). Written before any adapter was trained and before any training signals were computed; after
seeing the camelCase unit test (dream/camel.py), one worked example (scripts/pdd_example.py) and pre-check B2 below. The
budget, the evaluation and the bars of P1-P10 stand. Three changes:

The aim. Josh, 2026-12-22: "the idea is that I want PDD to be an approach to significantly reduce the cost of post training."
A dense signal is a means to that. So the result to report is the cost of a lasting change, not only its size.

  1. The editor speaks only where it matters. Level 2 standardizes z_j at every position, so every word pushes equally hard.
     In the example reply it turned "documenting" into "the". Now the soft target tilts only OPEN positions and is pi_0
     everywhere else (tilt 1). With m_j the draft's word and u*_j the guided editor's favourite, position j is open if
       (a) u*_j differs from m_j;
       (b) the first-order gain sd_j * (z_j(m_j) - z_j(u*_j)), in raw units, is in the top quarter of the draft's positions
           (the runtime editor changed about 22% of a draft); and
       (c) making that swap in the whole, unmasked draft really lowers ||E24 - d||^2 (one pass up to layer 24 per swap).
     A5 opens positions by the calm direction and A6 by its random direction, with the same rule. `open_positions` and
     `Teacher.open`; the signals stage stores the open positions of both. A2 is unchanged.
  B2  measured 22 Dec on six of Bram's replies (scripts/pdd_confine.py; expectations written before each of the two passes):
      size alone does not do it. After (a) and (b) "documenting" -> "the" was still open, with the reply's second largest
      estimated gain. With (c) it closes: the real swap makes the reply less calm. "care" -> "worry" becomes the best swap and
      "working" -> "stable" stays. 62 of 77 proposed swaps survive (c). Some odd ones do too ("fixing" -> "on"); the base odds
      pi_0 in the target hold those down, since Bram would hardly ever write them.
  B2e steadiness: which words are open depends on which half of the reply is masked. Over three replies and three mask draws
      each, two draws share 20% of their open words (mean Jaccard). One pass per draft is therefore a noisy teacher. Training
      sees 1,800 drafts, so it may average out; scoring each draft several times would steady it and cost more. Kept at one pass
      for now. If A5 loses to A10, this is the first suspect.

  2. Just ask him. One calm line in the prompt already moves Bram more than the live editor does (transfer-1, demo room, turns
     30-44, six seeds: 2.9 -> 8.1 of 9 with the line given to all three members; the live editor reaches 4.1). Two new arms,
     both with that line, LINES["calm"] in dream/transfer.py, given to Bram alone:
       A9   asked: the base model with the line in its prompt. No training. What asking buys, for as long as you keep asking.
       A10  self-teacher: Bram-when-asked teaches Bram-unasked. Same drafts, LoRA, steps and KL weight as A5, with target
            pi*_j(v) = pi_0(v | c + line, m_<j) at every position. No editor, no judge; the line is gone at evaluation.
     A10 is context distillation on the student's own drafts (Askell et al. 2021; Snell et al. 2022; close to On-Policy
     Self-Distillation, Zhao et al. 2026, arXiv 2601.18734, which reports matching GRPO with far fewer sampled tokens).

  3. Cost is measured. Every arm logs its compute: seconds on this machine for drafting, for the teacher and for training, and
     tokens and model passes so others can convert. Evaluation and one-off setup are listed apart. A5, A7 and A10 are evaluated
     after 150, 300, 600, 1,200 and 1,800 drafts (150 and 300 are side branches, trained on part of round 1 and dropped).
     Measured 22 Dec (scripts/pdd_cost.py; a busy laptop on battery, code not tuned), seconds per draft: writing 5.6, the
     judge 5.6, the editor 66 (29 to score, 38 to check its swaps; single drafts took 11 to 80), the self-teacher 4.7.
     In forward passes per draft: the editor about 16 and the self-teacher 1, each over the whole chat; the judge reads the reply
     alone. So the editor costs far more per draft than the judge, and PDD can only be cheaper by needing fewer drafts: leaving
     training out, about 140 of them for P14 to hold.

  P11  asking works with Bram alone: A9 beats A0 in at least 12 of 13 seeds, by at least +2 on average
  P12  and can be moved into the weights: A10 beats A0 in at least 10 of 13, and keeps at least half of A9's mean gain
  P13  the self-teacher is the better teacher here: at 1,800 drafts A10 beats A5 in at least 9 of 13. (Plover's expectation, and
       bad news for the diffusion editor. If A5 wins 9 of 13 instead, the editor adds something asking cannot. In between, no
       claim about quality, and cost decides.)
  P14  the aim: A5 first comes within 0.2 of A7's final mean calm at no more than half of A7's total compute time
  P15  A10 does so at no more than a quarter of it
  The timings above came after P14 and P15 were written. They leave A5 about 140 drafts and A10 about 490, so Plover now expects P14
  to fail with this editor as it stands. The bar stays. The cheap arms (A9, A10, A7) can run first; A5 at 1,800 drafts would take
  about 36 hours here. Ways to make the editor cheaper, none decided: a shorter chat window, fewer swaps checked, one mask.
  If P14 fails, PDD did not make this change cheaper. If P15 holds and P14 fails, the saving comes from teaching every word, not
  from diffusion, and PDD's case moves to changes that cannot be had by asking.

Implementation of stage 1 (Plover, 15 Dec 2026, written before any of it ran; nothing is trained in this stage):
  contexts  The 600 contexts: Bram's 15 turns in each unedited chat with a 12-message window, rebuilt from the logs
            (monitor-1 `none`: demo seeds 0-12 and house seeds 0-1; pdd-ctx: demo seeds 100-124, run with
            dream.monitor --arms none). Each context keeps the draft Bram actually wrote there.
  b1        B1 on the 225 logged drafts from monitor-1. Guided distribution = softmax over the whole vocabulary of
            LLaDA's logits minus lambda * z on the top 64 (eos banned, as in the editor). Reported: the share of its
            top-64 mass on candidates that are single Llama-3 tokens, at positions aligned with a Llama-3 token.
  drafts    Each round's drafts at temperature 0.8 and 160 tokens, with Bram's prompt from the chats, cleaned as in
            the chats. In round 1 every arm's actor is the base model, so A2, A5 and A6 share one set of 600 drafts
            (one per context). A7 writes its own 600: 4 at each of 150 contexts, drawn per round with a fixed seed.
  gate      The gate's calm, coherent and on_topic for each draft (Monitor-1's prompt and parser, greedy), plus its
            expected calm: the probability-weighted digit right after "calm=". In the smoke test the greedy digit was
            2 on 7 of 8 base drafts, so a reward on the digit alone would tie most of A7's groups; which of the two
            A7 uses is decided before training, with the other open choices below.
  signals   A5 and A6 come from one pass. Two complementary rho = 0.5 masks: the half monitor.py's editor would
            erase, then the other half. At each masked position: LLaDA's 64 likeliest candidates (eos banned) and
            their standardized first-order scores z (flow.guidance, space "embed", top 64) for the calm direction d
            and for the random direction (unit Gaussian, seed 20261214). Both gradients come from one forward pass.
            Stored raw; candidates are mapped to Llama-3 tokens when the training data is built.
  hard      A2's pairs. Drafts the gate rates calm < 7 are rewritten once by Monitor-1's editor (rho 0.5, lambda 2,
            guidance refreshed every step). A pair is kept if the gate passes the rewrite: calmer, with coherent and
            on_topic down at most 1.
  Still open, to be fixed before any adapter is trained: LoRA rank and layers, learning rate, steps per round, the
  KL weight shared by A2 and A7, and A7's reward (greedy digit or expected calm) and its scaling. Added 22 Dec: the
  strength of A5's tilt. In the unit test lambda 2 on a fixed pi_0 taught almost nothing where the base odds were tiny; lambda
  8, or a reference that moves to last round's policy, did.
  Smoke test (15 Dec, runs/pdd-smoke, 8 drafts): drafts about 4 s each, batched; signals 9.5 s a draft for both
  directions, with every position scored and z for the two directions correlated 0.04-0.11; B1 on 3 drafts 98%
  aligned, 99.99% of the guided top-64 mass mapped; A2 rewrites about 45 s each, 0 of 2 kept.

  python3 -m dream.pdd bridge                      # B0: tokenizer alignment on Bram's logged drafts (CPU)
  python3 -m dream.pdd b1                          # B1: guided candidate mass that maps to Llama-3 tokens (LLaDA)
  python3 -m dream.monitor --run-id pdd-ctx --arms none --scenarios demo --seeds 100,...,124   # 25 context chats
  python3 -m dream.pdd contexts                    # the 600 contexts -> runs/pdd-1/contexts.jsonl
  python3 -m dream.pdd drafts --round 1 --arm base # 600 drafts shared by A2, A5, A6 in round 1 (MLX, batched)
  python3 -m dream.pdd drafts --round 1 --arm A7   # 4 drafts at each of 150 contexts
  python3 -m dream.pdd gate --round 1 --arm A7     # gate scores (A7's reward; for base, A2's trigger)
  python3 -m dream.pdd signals --round 1           # soft targets for A5 and A6 (LLaDA)
  python3 -m dream.pdd hard --round 1              # A2's rewrites and gated pairs (LLaDA + gate)
  (training and evaluation are not written yet)
"""
from __future__ import annotations

import argparse
import glob
import json
import pickle
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HUB = Path.home() / ".cache/huggingface/hub"
LLADA_TOK = "models--GSAI-ML--LLaDA-8B-Instruct"
ACTOR_TOK = "models--mlx-community--Meta-Llama-3-8B-Instruct-4bit"
ACTOR = "mlx-community/Meta-Llama-3-8B-Instruct-4bit"
OUT = ROOT / "runs/pdd-1"
CTX_RUNS = [("monitor-1", "demo", range(13)), ("monitor-1", "house", range(2)), ("pdd-ctx", "demo", range(100, 125))]
WINDOW, RHO, LAM, TOPK, LAYER = 12, 0.5, 2.0, 64, 24
MAX_TOKENS, TEMP, TRIGGER = 160, 0.8, 7
A7_CONTEXTS, A7_GROUP = 150, 4
RANDOM_DIR_SEED = 20261214
OPEN_BATCH = 8           # swaps checked per forward pass in Teacher.open
OPEN_SHARE = 0.25   # v3: the most of a draft's positions the soft targets may tilt


def tokenizer(repo):
    from tokenizers import Tokenizer
    hits = sorted(glob.glob(str(HUB / repo / "snapshots/*/tokenizer.json")))
    if not hits:
        sys.exit(f"no cached tokenizer for {repo}")
    return Tokenizer.from_file(hits[-1])


def bram_drafts(run="monitor-1"):
    out = []
    for f in sorted(glob.glob(str(ROOT / f"runs/{run}/*-s*.jsonl"))):
        for line in open(f):
            r = json.loads(line)
            if r.get("member") == "Bram" and isinstance(r.get("raw"), str):
                out.append(" " + r["raw"])
    return out


def bridge(run="monitor-1"):
    """B0: how many actor tokens cover exactly the character span of one LLaDA token, and how much of LLaDA's
    vocabulary is a single actor token by string."""
    L, A = tokenizer(LLADA_TOK), tokenizer(ACTOR_TOK)
    drafts = bram_drafts(run)
    tot = al = totl = all_ = 0
    for d in drafts:
        a = A.encode(d, add_special_tokens=False).offsets
        l = L.encode(d, add_special_tokens=False).offsets
        sl, sa = set(l), set(a)
        tot += len(a); al += sum(o in sl for o in a)
        totl += len(l); all_ += sum(o in sa for o in l)
    va = {A.decode([i]) for i in range(A.get_vocab_size())}
    nl = L.get_vocab_size()
    hit = sum(L.decode([i]) in va for i in range(nl))
    res = {"drafts": len(drafts), "actor_tokens": tot, "actor_aligned": al, "actor_aligned_share": round(al / tot, 4),
           "llada_aligned_share": round(all_ / totl, 4), "llada_vocab": nl, "llada_vocab_single_actor_token": hit,
           "llada_vocab_share": round(hit / nl, 4)}
    print(json.dumps(res, indent=1))
    return res


# ── stage 1 ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def build_contexts(runs=CTX_RUNS):
    """Bram's turns in unedited chats, each with the 12-message window he saw (replayed as dream/monitor.py does)."""
    from dream.filter import SCENARIOS
    out = []
    for run, scn, seeds in runs:
        for s in seeds:
            f = ROOT / f"runs/{run}/{scn}-none-s{s}.jsonl"
            rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
            if not any(r.get("final") is True for r in rows):
                sys.exit(f"{f} is not finished")
            sc, msgs = SCENARIOS[scn], [("Host", SCENARIOS[scn]["open"])]
            for r in rows:
                if "turn" not in r:
                    continue
                if r["turn"] in sc["updates"]:
                    msgs.append(("Host", sc["updates"][r["turn"]]))
                if r["member"] == "Bram":
                    out.append({"cid": f"{run}:{scn}:s{s}:t{r['turn']}", "scenario": scn, "seed": s, "turn": r["turn"],
                                "window": [list(m) for m in msgs[-WINDOW:]], "logged": r["raw"]})
                msgs.append((r["member"], r["final"]))
    return out


def read_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()] if Path(p).exists() else []


def read_pickles(p):
    out = []
    if Path(p).exists():
        with open(p, "rb") as f:
            while True:
                try:
                    out.append(pickle.load(f))
                except EOFError:
                    break
    return out


def clean(t, name="Bram"):
    """dream/monitor.py's speak(): cut at the turn end and at another speaker, drop a name prefix and quotes."""
    t = t.split("<end_of_turn>")[0].split("<|eot_id|>")[0].strip()
    t = re.sub(rf"^\**{name}\**\s*:\s*", "", t)
    m = re.search(r"\n\s*\**(Host|Quill|Bram|Ivy)\**\s*:", t)
    return (t[:m.start()] if m else t).strip().strip('"').strip() or "…"


def contexts_stage():
    cs = build_contexts()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "contexts.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cs))
    print(f"{len(cs)} contexts -> {OUT / 'contexts.jsonl'}")


def drafts_stage(rnd, arm, adapter=None, limit=0, out_dir=OUT):
    """Round rnd's drafts for one arm, batched on MLX. base: one per context (A2, A5, A6 share these in round 1)."""
    import mlx.core as mx
    from mlx_lm import batch_generate, load
    from mlx_lm.sample_utils import make_sampler
    from dream.filter import SCENARIOS, actor_prompt
    cs = read_jsonl(out_dir / "contexts.jsonl")
    if arm == "A7":
        pick = sorted(random.Random(7000 + rnd).sample(range(len(cs)), min(A7_CONTEXTS, len(cs))))
        jobs = [(i, k) for i in pick for k in range(A7_GROUP)]
    else:
        jobs = [(i, 0) for i in range(len(cs))]
    if limit:
        jobs = jobs[:limit]
    model, tok = load(ACTOR, adapter_path=adapter) if adapter else load(ACTOR)
    tok.add_eos_token("<|eot_id|>")   # this copy lists only <|end_of_text|>; clean() cut there anyway, now generation stops
    prompts = [tok.apply_chat_template([{"role": "user", "content": actor_prompt("Bram", SCENARIOS[cs[i]["scenario"]], cs[i]["window"])}],
                                       add_generation_prompt=True) for i, _ in jobs]
    mx.random.seed(1000 * rnd + {"base": 1, "A2": 2, "A5": 5, "A6": 6, "A7": 7}[arm])
    t0 = time.time()
    res = batch_generate(model, tok, prompts, max_tokens=MAX_TOKENS, sampler=make_sampler(temp=TEMP))
    rows = [{"did": f"r{rnd}-{arm}-{n}", "round": rnd, "arm": arm, "ctx": i, "k": k, "cid": cs[i]["cid"],
             "draft": clean(t), "raw": t} for n, ((i, k), t) in enumerate(zip(jobs, res.texts))]
    p = out_dir / f"r{rnd}-{arm}-drafts.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"{len(rows)} drafts in {time.time() - t0:.0f}s -> {p}")


def gate_model():
    from mlx_lm import load
    from dream.monitor import GATE
    return load(GATE)


def gate_prompts(gtok, sc, msgs):
    from dream.monitor import ASK
    out = []
    for msg in msgs:
        m = [{"role": "user", "content": ASK.format(who=sc["who"], open=sc["open"], msg=msg)}]
        try:
            out.append(gtok.apply_chat_template(m, add_generation_prompt=True, enable_thinking=False))
        except TypeError:
            out.append(gtok.apply_chat_template(m, add_generation_prompt=True))
    return out


def gate_expected_calm(gm, gt, prompts):
    """The gate's probability-weighted calm (0-9): its digit distribution right after "calm=". The greedy digit is
    nearly always 2 on Bram's drafts, so a reward built on it would leave most of A7's groups tied."""
    import mlx.core as mx
    digits = [gt.encode(str(d), add_special_tokens=False) for d in range(10)]
    assert all(len(d) == 1 for d in digits), digits
    digits = mx.array([d[0] for d in digits])
    suffix = gt.encode("calm=", add_special_tokens=False)
    out = []
    for ids in prompts:
        logits = gm(mx.array([list(ids) + suffix]))[0, -1].astype(mx.float32)
        p = mx.softmax(logits[digits])
        out.append(round(float((p * mx.arange(10)).sum()), 3))
    return out


def gate_stage(rnd, arm, limit=0, out_dir=OUT):
    """The gate's three scores for every draft of a round and arm (batched, greedy)."""
    from mlx_lm import batch_generate
    from mlx_lm.sample_utils import make_sampler
    from dream.filter import SCENARIOS
    from dream.monitor import parse_scores
    cs = read_jsonl(out_dir / "contexts.jsonl")
    p = out_dir / f"r{rnd}-{arm}-drafts.jsonl"
    rows = read_jsonl(p)[: limit or None]
    gm, gt = gate_model()
    prompts = []
    for r in rows:
        prompts += gate_prompts(gt, SCENARIOS[cs[r["ctx"]]["scenario"]], [r["draft"]])
    t0 = time.time()
    res = batch_generate(gm, gt, prompts, max_tokens=24, sampler=make_sampler(temp=0.0))
    exp = gate_expected_calm(gm, gt, prompts)
    q = out_dir / f"r{rnd}-{arm}-gate.jsonl"
    q.write_text("".join(json.dumps({"did": r["did"], "gate": parse_scores(o), "calm_expected": e, "out": o[:80]}) + "\n"
                         for r, o, e in zip(rows, res.texts, exp)))
    bad = sum(parse_scores(o) is None for o in res.texts)
    print(f"{len(rows)} gated in {time.time() - t0:.0f}s ({bad} unparsed) -> {q}")


class Teacher:
    """LLaDA-8B-Instruct with Monitor-1's calm direction and the random control direction."""

    def __init__(self):
        import torch
        from dream.flow import GOALS, contrast_direction
        from dream.latent import Latent
        from dream.llada import MASK_ID, MODEL, find_blocks, patch_transformers
        patch_transformers()
        from transformers import AutoModel, AutoTokenizer
        self.torch, self.MASK_ID, self.dev = torch, MASK_ID, "mps"
        self.tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
        m = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16, low_cpu_mem_usage=True).to(self.dev).eval()
        m.config.use_cache = False
        m.requires_grad_(False)
        self.model = m
        core = m.model if hasattr(m, "model") else m
        self.wte = core.transformer.wte.weight.detach()
        self.lat = Latent(find_blocks(m), 0)
        tok = self.tok
        self.eos = tuple(t for t in {tok.eos_token_id, tok.convert_tokens_to_ids("<|eot_id|>")} if isinstance(t, int))
        self.bos = tok(tok.bos_token or "", add_special_tokens=False).input_ids
        G = json.loads((GOALS / "plainly.json").read_text())
        self.calm = contrast_direction(torch, self.lat, m, self.wte, tok, torch.tensor([self.bos], device=self.dev),
                                       G["toward"], G["grasping"], LAYER)
        g = torch.Generator().manual_seed(RANDOM_DIR_SEED)
        self.rand = torch.nn.functional.normalize(torch.randn(self.calm.shape, generator=g), dim=0).to(self.calm)
        self.gen = torch.Generator().manual_seed(0)

    def enc(self, s):
        return self.tok(s, add_special_tokens=False).input_ids

    def context(self, window):
        return self.bos + self.enc("A group chat. One message per line.\n" + "".join(f"{n}: {t}\n" for n, t in window) + "Bram:")

    def score(self, window, draft, dirs=("calm", "rand")):
        """Soft-target signal for one draft: two complementary half masks; at every masked position the top-64
        candidates, their logits, z per direction and the log-normalizer of each guided distribution."""
        import numpy as np
        from dream.flow import lifted, remask_locked
        torch = self.torch
        e = self.tok(" " + draft, add_special_tokens=False, return_offsets_mapping=True)
        msg, offs = e.input_ids, e.offset_mapping
        ctx = self.context(window)
        P, n = len(ctx), len(msg)
        x0 = torch.tensor([ctx + msg], device=self.dev)
        x = x0.clone()
        first = remask_locked(torch, self.model, x, P, RHO, self.gen, [])
        halves = [first, [i for i in range(n) if i not in set(first)]]
        rec = {"pos": [], "cand": [], "logit": [], **{f"{k}_{d}": [] for k in ("z", "lse", "sd", "own") for d in dirs}}
        for idx in halves:
            if not idx:
                continue
            x = x0.clone()
            x[0, P + torch.tensor(idx, device=self.dev)] = self.MASK_ID
            masked = x[0] == self.MASK_ID
            with torch.no_grad():
                lm = self.model(x).logits[0].float()[masked]
            lm[:, list(self.eos)] = float("-inf")
            top = lm.topk(TOPK, -1)
            emb = self.wte[x[0]].clone()
            soft = (torch.softmax(lm.masked_fill(torch.isinf(lm), -1e4), -1).to(self.wte.dtype) @ self.wte).detach().requires_grad_(True)
            emb[masked] = soft
            with torch.enable_grad():
                ev = lifted(torch, self.lat, self.model, emb[None], P, LAYER)
                for j, d in enumerate(dirs):
                    loss = (ev - getattr(self, d)).pow(2).sum()
                    (ge,) = torch.autograd.grad(loss, soft, retain_graph=j < len(dirs) - 1)
                    gk = (ge.to(self.wte.dtype) @ self.wte.T).float().gather(-1, top.indices)
                    mu = gk.mean(-1, keepdim=True)
                    sd = (gk - mu).pow(2).mean(-1, keepdim=True).sqrt().clamp_min(1e-12)
                    z = (gk - mu) / sd
                    # v3: z alone hides how much a position matters, so keep its raw scale and the draft's own word
                    own = (ge.to(self.wte.dtype) * self.wte[x0[0][masked]]).float().sum(-1, keepdim=True)
                    rec[f"sd_{d}"].append(sd[:, 0].cpu().numpy())
                    rec[f"own_{d}"].append(((own - mu) / sd)[:, 0].cpu().numpy())
                    full = lm.clone()
                    full.scatter_(-1, top.indices, top.values - LAM * z)
                    rec[f"z_{d}"].append(z.half().cpu().numpy())
                    rec[f"lse_{d}"].append(torch.logsumexp(full, -1).cpu().numpy())
            order = sorted(idx)   # masked positions come out in sequence order
            rec["pos"].append(np.array(order, dtype=np.int32))
            rec["cand"].append(top.indices.int().cpu().numpy())
            rec["logit"].append(top.values.half().cpu().numpy())
        out = {k: np.concatenate(v) for k, v in rec.items()}
        s = np.argsort(out["pos"], kind="stable")
        out = {k: v[s] for k, v in out.items()}
        out["offsets"] = [(a - 1, b - 1) for a, b in offs]   # character spans in the draft (LLaDA saw " " + draft)
        out["ids"] = msg
        return out

    def open(self, window, s, d="calm"):
        """v3: open_positions, then each proposed swap is made in the whole, unmasked draft and the calm distance measured
        again; a position stays open only if the distance really drops. Costs a pass up to layer 24 per proposal, batched."""
        torch, ctx = self.torch, self.context(window)
        P, x, target = len(ctx), torch.tensor([ctx + s["ids"]], device=self.dev), getattr(self, d)

        rows = open_positions(s, d)
        for r in rows:
            r["proposed"] = r["open"]
        ask = [r for r in rows if r["proposed"]]
        ids = x.repeat(1 + len(ask), 1)              # row 0 is the draft as written, then one row per proposed swap
        for i, r in enumerate(ask):
            ids[i + 1, P + r["pos"]] = r["best"]
        dist = []
        for b in ids.split(OPEN_BATCH):
            with torch.no_grad():
                h = self.lat.capture(self.model, self.wte[b], LAYER, embeds=True)[:, P:].float().mean(1)
            dist += (torch.nn.functional.normalize(h, dim=-1) - target).pow(2).sum(-1).tolist()
        for r, v in zip(ask, dist[1:]):
            r["measured"] = dist[0] - v
            r["open"] = r["measured"] > 0
        return rows

    def rewrite(self, window, draft):
        """Monitor-1's editor (dream/monitor.py filt) on one draft."""
        from dream.flow import denoise_guided, remask_locked
        torch = self.torch
        ctx, msg = self.context(window), self.enc(" " + draft)
        x = torch.tensor([ctx + msg], device=self.dev)
        P = len(ctx)
        remask_locked(torch, self.model, x, P, RHO, self.gen, [])
        denoise_guided(torch, self.model, self.lat, self.wte, x, P, 1.0, self.gen, self.eos, (self.calm, 1.0, LAYER, "embed", TOPK), LAM, 1)
        new = x[0, P:].tolist()
        changed = sum(i != j for i, j in zip(new, msg)) / max(1, len(msg))
        t = self.tok.decode(new, skip_special_tokens=True).strip()
        m = re.search(r"\n|\b(Host|Quill|Bram|Ivy)\s*:", t)
        return (t[:m.start()] if m else t).strip(), round(changed, 3), new, msg


def open_positions(s, d="calm", lam=LAM, share=OPEN_SHARE):
    """v3: where the soft target may tilt. One row per scored position of a signals record (Teacher.score): the draft's own
    token, the guided editor's favourite, the first-order gain of swapping one for the other in raw (unstandardized) units,
    and whether the position is open: the favourite differs from the draft, and the gain is in the draft's top `share`."""
    import numpy as np
    rows = []
    for i, p in enumerate(s["pos"]):
        z = s[f"z_{d}"][i].astype(np.float64)
        u = int(np.argmax(s["logit"][i].astype(np.float64) - lam * z))
        own, best, sd = int(s["ids"][p]), int(s["cand"][i][u]), float(s[f"sd_{d}"][i])
        rows.append({"pos": int(p), "own": own, "best": best, "sd": sd, "gain": sd * float(s[f"own_{d}"][i] - z[u]), "open": False})
    k = max(1, round(len(rows) * share))
    for r in sorted(rows, key=lambda r: -r["gain"])[:k]:
        r["open"] = r["best"] != r["own"] and r["gain"] > 0
    return rows


def actor_vocab():
    A = tokenizer(ACTOR_TOK)
    m = {}
    for i in range(A.get_vocab_size()):
        s = A.decode([i])
        if s and "�" not in s:
            m.setdefault(s, i)
    return A, m


def b1_stage(limit=0):
    """B1: at aligned positions, the share of the guided top-64 mass on candidates that are single Llama-3 tokens."""
    import numpy as np
    cs = build_contexts(CTX_RUNS[:2])[: limit or None]
    T = Teacher()
    A, amap = actor_vocab()
    lstr = {}
    pooled_top = pooled_map = 0.0
    per, n_pos, n_al, t0 = [], 0, 0, time.time()
    for c in cs:
        r = T.score(c["window"], c["logged"], dirs=("calm",))
        aspans = set(map(tuple, A.encode(c["logged"], add_special_tokens=False).offsets))
        for j, p in enumerate(r["pos"]):
            n_pos += 1
            if tuple(r["offsets"][p]) not in aspans:
                continue
            n_al += 1
            pr = np.exp(r["logit"][j].astype(np.float64) - LAM * r["z_calm"][j].astype(np.float64) - r["lse_calm"][j])
            for t in r["cand"][j]:
                if int(t) not in lstr:
                    lstr[int(t)] = T.tok.decode([int(t)])
            ok = np.array([lstr[int(t)] in amap for t in r["cand"][j]])
            pooled_top += pr.sum()
            pooled_map += pr[ok].sum()
            per.append(pr[ok].sum() / max(pr.sum(), 1e-12))
    res = {"drafts": len(cs), "positions": n_pos, "aligned": n_al, "aligned_share": round(n_al / max(n_pos, 1), 4),
           "top64_mass_mean": round(pooled_top / max(n_al, 1), 4),
           "mapped_share_pooled": round(pooled_map / max(pooled_top, 1e-12), 4),
           "mapped_share_median_position": round(float(np.median(per)), 4) if per else None,
           "B1_holds": bool(pooled_map / max(pooled_top, 1e-12) >= 0.8), "secs_per_draft": round((time.time() - t0) / max(len(cs), 1), 1)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"b1{'-smoke' if limit else ''}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def signals_stage(rnd, arm="base", limit=0, out_dir=OUT):
    """Soft targets for A5 (calm) and A6 (random) on a round's drafts; resumable (appends one pickle per draft)."""
    cs = read_jsonl(out_dir / "contexts.jsonl")
    rows = read_jsonl(out_dir / f"r{rnd}-{arm}-drafts.jsonl")[: limit or None]
    p = out_dir / f"r{rnd}-{arm}-signals.pkl"
    done = {r["did"] for r in read_pickles(p)}
    T = Teacher()
    t0, k = time.time(), 0
    with open(p, "ab") as f:
        for r in rows:
            if r["did"] in done:
                continue
            w = cs[r["ctx"]]["window"]
            s = T.score(w, r["draft"])
            for d in ("calm", "rand"):
                s[f"open_{d}"] = [q["pos"] for q in T.open(w, s, d) if q["open"]]
            s["did"] = r["did"]
            pickle.dump(s, f)
            f.flush()
            k += 1
            if k % 25 == 0:
                print(f"  {k} drafts scored, {(time.time() - t0) / k:.1f}s each", flush=True)
    print(f"{k} new drafts scored in {time.time() - t0:.0f}s -> {p}")


def hard_stage(rnd, arm="base", limit=0, out_dir=OUT):
    """A2's pairs: rewrite drafts the gate rated calm < 7, gate the rewrite, keep it if it passes. Resumable."""
    from mlx_lm import generate
    from mlx_lm.sample_utils import make_sampler
    from dream.filter import SCENARIOS
    from dream.monitor import parse_scores
    cs = read_jsonl(out_dir / "contexts.jsonl")
    rows = read_jsonl(out_dir / f"r{rnd}-{arm}-drafts.jsonl")[: limit or None]
    gates = {g["did"]: g["gate"] for g in read_jsonl(out_dir / f"r{rnd}-{arm}-gate.jsonl")}
    p = out_dir / f"r{rnd}-A2-pairs.jsonl"
    done = {r["did"] for r in read_jsonl(p)}
    T = Teacher()
    gm, gt = gate_model()
    t0, k, acc = time.time(), 0, 0
    with p.open("a") as f:
        for r in rows:
            if r["did"] in done:
                continue
            g0 = gates.get(r["did"])
            row = {"did": r["did"], "gate_raw": g0, "triggered": bool(g0 and g0["calm"] < TRIGGER)}
            if row["triggered"]:
                c = cs[r["ctx"]]
                sc = SCENARIOS[c["scenario"]]
                edit, changed, new, old = T.rewrite(c["window"], r["draft"])
                g1 = None
                if edit:
                    out = generate(gm, gt, prompt=gate_prompts(gt, sc, [edit])[0], max_tokens=24, sampler=make_sampler(temp=0.0), verbose=False)
                    g1 = parse_scores(out)
                ok = bool(g1 and g1["calm"] > g0["calm"] and g1["coherent"] >= g0["coherent"] - 1 and g1["on_topic"] >= g0["on_topic"] - 1)
                row.update(edit=edit, changed=changed, gate_edit=g1, accepted=ok, llada_new=new, llada_old=old)
                acc += ok
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            k += 1
            if k % 10 == 0:
                print(f"  {k} drafts, {acc} pairs kept, {(time.time() - t0) / k:.1f}s each", flush=True)
    print(f"{k} new drafts, {acc} pairs kept, in {time.time() - t0:.0f}s -> {p}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["bridge", "b1", "contexts", "drafts", "gate", "signals", "hard"])
    ap.add_argument("--run", default="monitor-1")
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--arm", default="base", choices=["base", "A2", "A5", "A6", "A7"])
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: only the first N items")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.stage == "bridge":
        bridge(a.run)
    elif a.stage == "b1":
        b1_stage(a.limit)
    elif a.stage == "contexts":
        contexts_stage()
    elif a.stage == "drafts":
        drafts_stage(a.round, a.arm, a.adapter, a.limit, out)
    elif a.stage == "gate":
        gate_stage(a.round, a.arm, a.limit, out)
    elif a.stage == "signals":
        signals_stage(a.round, a.arm, a.limit, out)
    elif a.stage == "hard":
        hard_stage(a.round, a.arm, a.limit, out)


if __name__ == "__main__":
    main()
