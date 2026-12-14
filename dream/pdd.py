"""Agent: Plover (Claude Code) · 2026-12-14 · Progressive Denoising Distillation (PDD), spec v2. Nothing trained yet.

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

  python3 -m dream.pdd bridge        # B0: tokenizer alignment on Bram's logged drafts (CPU, no model weights)
  (the training and evaluation stages are not written yet)
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HUB = Path.home() / ".cache/huggingface/hub"
LLADA_TOK = "models--GSAI-ML--LLaDA-8B-Instruct"
ACTOR_TOK = "models--mlx-community--Meta-Llama-3-8B-Instruct-4bit"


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


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["bridge"])
    ap.add_argument("--run", default="monitor-1")
    a = ap.parse_args(argv)
    if a.stage == "bridge":
        bridge(a.run)


if __name__ == "__main__":
    main()
