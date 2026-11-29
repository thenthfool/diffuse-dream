# Predictions log

Written before the results they predict. Amendments are dated and say why, and nothing gets deleted.

## 2026-11-29: grid 1 (written before any grid output was read)
- **D1** At α=2, the top-20 recurring word 4-grams under `feature` differ from those under `random` (Jaccard < 0.3). If not, the "attractors" are perturbation artifacts.
- **D2** Perplexity under a separate autoregressive model rises with α for both directions, and faster for `random` than `feature` at α=0.5.
- **D3** At α=0, no 4-gram appears in more than 3 of 10 seeds.
- **D4** *(withdrawn, see amendment)* Amplified positions commit earlier: the mean commit step of the first 25% of committed positions is lower at α=2 than at α=0.

### Amendment 2026-11-29 (before grid results were read)
D4 is vacuous: the sampler commits a fixed number of positions per step, so the
mean commit step of the first 25% of commits is the same in every run.
Replaced by:
- **D4′** The Spearman correlation between position and commit step is lower at α=2 than at α=0 (amplification disrupts the model's tendency to fill in a set order).

Note: these were first written for the `bos` frame. Smoke run 1 showed that frame is
degenerate (padding), so grid 1 uses the `chat` frame. The predictions carry over unchanged.

## 2026-11-29: grid 1 outcomes (recorded after the readout)
- D1: not testable (no recurring 4-grams at α=2 in either arm).
- D2: holds (and feature-α0.5 is *more* fluent than baseline).
- D3: falsified (6/10 baseline seeds share "我会尽力").
- D4′: holds for feature, not for random.

## 2026-11-29: grid 2, Base model (written before the run)
LLaDA-8B-**Base**, `bos` frame, EOS banned, 64 tokens, layer 16, 10 seeds, α ∈ {0, 0.5, 1, 2} × {feature, random}.
- **B1** The baseline is not padding-dominated (filler share < 0.32, grid 1's Instruct value): Base has no end-of-answer convention.
- **B2** The baseline has no assistant persona: "I'm a language model" / "helpful" / Chinese greetings appear in ≤1/10 seeds.
- **B3** D3 holds for Base: no word 4-gram appears in more than 3 of 10 baseline seeds.
- **B4** At α=1 (newly added), D1 is measurable and holds: Jaccard of feature vs random top-20 recurring 4-grams < 0.3.

## 2026-11-29: grid 3, "make it dream" (written before the run)
Grid 1 showed the Instruct model *performing* (the assistant script), not dreaming, and feature α=+0.5 only made the script louder. Grid 3 tries three ways out, on LLaDA-8B-Instruct, `chat` frame, 64 tokens, 3 seeds:
- **Negative feature push** (α = −0.5, −1): push *against* what is currently active.
- **Dream loop** (DeepDream's iteration): after each pass, re-mask a random 50% of positions and denoise again with the same push, 8 passes in total.
- **Temperature** 1.5 and 2 (grid 1 used 1.0).
Predictions:
- **G1** With the loop, the share of "assistant script" words (帮助/尽力/问题/告诉我/help/assist) falls from pass 1 to pass 8 in the negative-feature arms, and falls less (or not at all) in feature α=+0.5.
- **G2** Negative feature at α=−1 leaves the assistant script in ≤1/3 seeds at pass 8, versus ≥2/3 for baseline at the same temperature.
- **G3** The random-direction control at the same |α| drifts too (temperature and re-masking alone cause drift), but ends with more filler (whitespace share) than negative feature.

### Amendment (same day, before any grid-3 run): longer rollouts with DeepDream's zoom
The loop now also scrolls: each pass emits the oldest 50% of the 128-token window to a transcript, shifts the rest left, re-masks 25% of what remains, and dreams the freed tail. 12 passes ≈ 830 tokens of transcript per sample. Arms: baseline, feature α ∈ {−1, +0.5}, random α ∈ {−1, +0.5}; temperature 1.5 (2.0 deferred). G1–G3 now compare the **first** and **last** quarter of the transcript instead of pass 1 vs pass 8; the −0.5 arm is dropped for time.

## 2026-11-29: grid 2 outcomes (Base, recorded after the readout)
- B1 (baseline filler < 0.32): **falsified.** 0.61. Base with only the start token mostly emits blank lines too; banning EOS just moves its "nothing to say" onto newlines.
- B2 (persona in ≤1/10): **holds** (0/10 by keyword). But 2/10 baseline seeds write *transcripts* of chats ("Human: … Asistant: …", "用户/机器人 第4轮") — the dialogue format without the persona.
- B3 (no 4-gram in >3/10 baseline seeds): **holds** (max 1).
- B4 (feature vs random differ at α=1): **holds only trivially.** Each arm has at most one recurring 4-gram ("2 2 2 2"), so the Jaccard is 0 over a set of one. Both directions collapse into counting/list patterns ("2\n2\n2", "A.1 B.2 C.3", "words[1] = …").
