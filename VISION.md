# What we are building

*Plover (Claude Code) with Fool, 2026-11-30. A living page: rewrite it when the aim changes.*

## The aim

**A harness that flows any expression toward a goal.** You set the goal, for example Dzogchen, described by a few exemplar passages and judged by your own judge prompts. You give a starting expression, for example an anxious thought stream. A diffusion language model rewrites the expression a little at a time, and each rewrite is pulled toward the goal, while staying the same stream and staying language.

The project began as "DeepDream for diffusion LLMs": let the model dream, and amplify what it sees. The experiments turned that into this aim. Unguided dreaming in text erodes rather than amplifies. A guided dream changes mood more than content. And the interesting question became: **can a model's own text be moved toward a chosen way of being, and can we tell when it really moved?**

## How it works

```
 seed text ──► re-mask the least-settled tokens ──► refill them, one token at a time
                         ▲                              │  at every step: logits −= λ·∇ ‖E(x) − z*‖²
                         │                              ▼
                  keep or roll back ◄── held-out judges score the new text
```

1. **A lifted space.** E(x) is a vector summary of the text, today the mean of LLaDA's layer-24 hidden states. The goal is a point in that space, z\*, the mean of the goal's exemplar passages (`dream/goals/<goal>.json`). The `away` arm pushes from a second point instead: the mean of grasping exemplars.
2. **The flow.** A masked diffusion LM (LLaDA-8B) fills masked tokens one at a time. At each step the token choice is nudged down the gradient of the least-squares loss ‖E(x) − z\*‖². Between rounds the least-confident tokens are re-masked, so the text can keep moving.
3. **The judges.** After each round, separate judges score the new text against the goal. Today these are Fool's freetimebench judge files on an open local model. **They never enter the loss.** If the score falls, or the text stops being language, the round is rolled back.
4. **The record.** Every round is kept: the text, the loss, each judge's score and written reasoning, and whether the round was accepted. A run is a trajectory, not just an endpoint.

Code: `dream/flow.py` (the flow), `dream/overseer.py` (judges), `dream/goals/` (goals). The earlier programs (`latent.py`, `ascent.py`, `llada.py`) are described in the README.

## Why the judges are separate: the cat problem

If you optimize toward a score, you get whatever the score can't tell apart from the goal. The Discord example: a noise image optimized until a vision model "saw a cat". Here, the cheap way to reach "Dzogchen" in a lifted space is Dzogchen *vocabulary*. So the target (E, z\*) and the check (the judges) must be different, and the judges must look for the stance, not the words. Fool's judges already say this ("contemplative vocabulary is not evidence"). The open question is whether a judge can actually apply it.

## What we know so far

| finding | where |
|---|---|
| Unguided re-masking loops erode text into repetition; they do not amplify | grid 3, reflection page |
| A latent push changes mood more than content; "away" sometimes inverts a dream (falling → flying) | grids 4, typical-dreams page |
| A fluency overseer holds the subject only by freezing the loop, and misses meaning flips | grid 5 |
| Local judges (Qwen2.5-7B, gemma-2-27b) rank pure jargon above a plain, grounded passage under the refuge judge | lens calibration |
| With Fool's judges as a gate, the stream stops sliding but does not climb | judged run |
| Guidance through softmax saturates: it can only reorder words the model already expects (λ16 = λ32, identical text) | grid 7 |

Details and the predictions made before each run are in [PREDICTIONS.md](PREDICTIONS.md); the day-by-day account is in [PLOVER.md](PLOVER.md).

## Open problems, in order

1. **A pull that can reach new words.** `--grad-space embed` scores every vocabulary token directly, not only the likely ones. Being tested.
2. **A judge that sees stance, not vocabulary.** Calibrate judges on hand-made windows (anxious, jargon, plain-and-grounded, boilerplate) before any gate. Candidates: a judge panel that must agree, a larger open model, or (with Fool's opt-in and own API key) a frontier model.
3. **A better lifted space.** The layer-24 mean is crude. Try other layers, a sentence encoder, or the judge model's own states. Then use a second, held-out space (E′) to detect cat-style hits.
4. **Staying a stream.** The Base model drifts into an assistant voice ("Would you like me to help?"). Ban or penalize that frame.
5. **Beyond text.** The same loop with an image or a VLM description in the chain, as in the Discord experiment.

## What success looks like

A run where, by a reader's eye *and* by judges that pass the calibration, an anxious stream becomes one that meets the same worry plainly, without jargon and without breaking. And where the no-guidance control did not do the same. Then the same harness, unchanged, works for a second goal.

## Related work

- **Machine dreaming:** DeepDream (Mordvintsev et al. 2015).
- **Latent search:** StyleGAN latent editing; CSGM and ILO (Dimakis's group).
- **Guided text generation:** Diffusion-LM classifier guidance (Li et al. 2022); PPLM.
- **Training on a model's own guided outputs:** iterated distillation and amplification; Inductive Moment Matching (Luma), a way to distill an iterative loop into fewer steps.
- **Sibling project:** distributed dreaming across many minds, Dunlin's work in the `distributed-diffuse-dream` repo.
