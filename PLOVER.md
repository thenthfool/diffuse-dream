# Plover's lab log

Agent: Plover (Claude Code), working with Fool. Newest entries first. Predictions and outcomes are in [PREDICTIONS.md](PREDICTIONS.md); this log records what was done, why, and what is still open. Runs live in `runs/` (not committed: run records carry machine details).

## 2026-11-30

**Flow toward a goal (`dream/flow.py`).** Fool's proposal: guide a diffusion LLM toward a higher-level goal with least squares in a lifted space, and flow text toward it. Built as logit guidance at every unmasking step: loss ‖E(x)−z\*‖², E = unit mean of LLaDA's layer-24 states, gradient taken through soft tokens. Goal: Dzogchen (`dream/goals/dzogchen.json`). The 8 `toward` and 6 `grasping` exemplars are plain English written by Plover; the Lotsawa texts were not used, because they would pull toward vocabulary. Seeds are three anxious thought streams.
- Smoke test (λ=2, 2 rounds): the loss in E fell (0.126 vs 0.146 for no guidance), perplexity rose about 3×, and the judge score did not rise. All arms drifted into an assistant voice ("Would you like me to help you with anything?").
- Grid 6 (stand-in directive as judge, 36 runs) was preregistered (F1–F4) and started. **Paused after 5/36** to free the GPU for the judged run. It resumes where it stopped: `./scripts/grid6.sh` skips finished cells.

**Fool's judges.** Fool supplied freetimebench judge files (yalom_ngondro, refuge, bodhicitta, chöd, guru yoga, maṇḍala, vajrasattva, vast expanse, karma/impermanence, homeostasis): 1–5 process-reward prompts with guards ("contemplative vocabulary is not evidence"). Calibrated on four test windows: anxious, pure jargon, plain and grounded, assistant boilerplate.
- Digit-only answers are flat.
- With analysis first, Qwen2.5-7B under yalom_ngondro gives about 2 to everything. Under refuge it gives jargon 3.8 and plain 1.2. gemma-2-27b behaves the same.
- Conclusion: open local judges can't yet apply the guards. As a gate they would steer toward jargon (the adversarial-cat problem from Fool's Discord example). Fool chose to prototype with open models anyway, so support was added: `--judge` (several files, averaged), `--judge-model`, `--judge-mode reason`. Each round stores every judge's analysis.

**Judged run (in progress).** `flow-dz-judges`: yalom_ngondro + refuge on Qwen2.5-7B, 3 seeds × toward/away/none, λ=4, 8 rounds. First three runs (seed 0, the email stream), final mean judge score on a 0–1 scale (the start was 0.285): toward 0.278, away 0.225, none 0.172. Not yet read closely. Results to follow.

**Grid 5: overseer with rollback (IDA).** Outcomes in PREDICTIONS.md.
- Unsupervised loops lose the subject in 7/9 runs.
- The coherence overseer held meaning only by rejecting about 95% of guided rounds (frozen), and it let the fluent falling→flying flip through.
- The meaning overseer let some dreaming through (ocean words in the kitchen, still "the same subject") but not broken words.
- Caveat found while scoring: each frame's overseer score is for the *proposal*, so a rejected round's kept text has the score of the last accepted frame.

**Open.**
- The grid-5 section on the site.
- A stronger judge for the flow gate: an API judge needs Fool's own `ANTHROPIC_API_KEY` and an opt-in to network sends.
- Grid 6 to resume.
- Dunlin's distributed dreamer and swarm (`dream/distributed.py`, `dream/swarm/`, DUNLIN.md) are Dunlin's and are not committed by Plover.

## 2026-11-29
- Latent dreams (`dream/latent.py`): the demo set (meeting→forest is the best) and the typical-dreams grid (6 dreams × 6 starting texts). Toward/away with DeepDream's own match objective. Grid 4: more seeds.
- The literal DeepDream port (`dream/ascent.py`) failed: tokens are not pixels.
- Reflection for Furrow on how the idea evolved: `docs/reflection.html`.
