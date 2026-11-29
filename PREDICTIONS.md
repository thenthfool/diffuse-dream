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
