# diffuse-dream

**DeepDream for diffusion language models.** Amplify a masked-diffusion LLM's own
internal activations while it denoises, and watch what it drifts toward. Carefully:
every run has a baseline, a matched random-direction control, fixed seeds,
predictions written before the results, and one JSON record per sample.

Status: early and exploratory. The first findings are below, including the boring ones.

## Method

The model is [LLaDA-8B](https://huggingface.co/GSAI-ML) (Instruct or Base), a masked-diffusion LM.
Sampling follows LLaDA's low-confidence remasking: start fully masked, predict every
position at each step, and commit the most confident masked positions.

A forward hook on transformer block *L* adds `α · n_tok · d` to the hidden state at the generated positions:

| direction | `d` |
|---|---|
| `feature` | top-K-sparse mean of the current hidden states ("amplify what's already active"), re-derived each step |
| `random` | a fixed random unit vector per seed, the same size: **the control**. Anything `feature` shares with it is about perturbation, not these features |

`α = 0` is plain sampling at the same seed. `n_tok` is the mean per-token hidden norm, so α is relative.

Frames: `bos` (nothing but the start token) or `chat` (an empty user turn; the dream
happens in the assistant's reply).

## Predictions (pre-registered in [PREDICTIONS.md](PREDICTIONS.md))
- D1: at the top α, feature-direction motifs differ from random-direction motifs (Jaccard of top-20 recurring 4-grams < 0.3)
- D2: perplexity under a separate model rises with α, faster for `random`
- D3: the baseline isn't itself attractor-like (no 4-gram in more than 3 of 10 seeds)
- D4′: amplification changes which positions commit first (position–commit-step Spearman ρ lower at the top α)

## Findings so far

**Smoke run 1** (Instruct, `bos` frame, 32 tokens, 2 seeds): given nothing but a start
token, the Instruct model's prior is **padding**, all `<|endoftext|>`. With end tokens
banned it collapses to newlines. The strongest "attractor" there is the fine-tuning's
end-of-answer convention. The `α = 0` baseline caught that in one run, which is why it exists.

### Grid 1 results (2026-11-29)

LLaDA-8B-Instruct, `chat` frame (empty user turn), 64 tokens, 64 steps, layer 16, 10 seeds per arm. Readout: `dream_readout`; perplexity under Qwen2.5-1.5B-Instruct (4-bit, MLX).

| arm | filler share | words/sample | distinct-word ratio | position–commit ρ | median ppl |
|---|---|---|---|---|---|
| baseline α=0 | 0.32 | 66 | 0.25 | −0.42 | 10.7 |
| feature α=0.5 | 0.13 | 103 | 0.14 | +0.21 | 6.9 |
| random α=0.5 | 0.20 | 81 | 0.24 | −0.03 | 8.6 |
| feature α=2 | 0.76 | 5 | 0.71 | −0.57 | 828 |
| random α=2 | 0.67 | 8 | 0.43 | −0.28 | 106 |

**What the model says when asked nothing:** a Chinese helpful-assistant greeting ("你好…请告诉我…我会尽力帮助你"), often trailing into rows of "。" and newlines. "我会尽力" ("I'll do my best") appears in 6/10 baseline seeds. Two samples (random α=0.5 seed 1, feature α=0.5 seed 7) introduced themselves as "百灵 (Bailing), a language model developed by Ant Group": Ant Group's own model family, an identity it was not given and most likely learned from training data.

**Predictions**
- **D3 (baseline not attractor-like, ≤3/10 seeds share a 4-gram): falsified.** 6/10. The empty-prompt prior is itself a strong attractor: the assistant persona, in Chinese.
- **D2 (ppl rises with α; random > feature at α=0.5): holds**, with a caveat. 0.5 → 2 raises ppl in both directions, and random (8.6) > feature (6.9) at 0.5. But at α=0.5, `feature` *lowers* ppl below baseline (6.9 vs 10.7) and *cuts* filler: amplifying the active direction made the model more fluent and more repetitive (lowest distinct-word ratio), i.e. it deepened the greeting attractor rather than escaping it.
- **D1 (feature vs random motifs differ at α=2, Jaccard < 0.3): not testable.** At α=2 both arms collapse into whitespace with a handful of scattered English words ("I'm … essential … sleep"; "a\n\na\n\na"), and no 4-gram recurs across seeds, so the Jaccard is undefined. The α grid was too coarse: the interesting regime is between 0.5 and 2.
- **D4′ (ρ lower at α=2 than α=0): holds for `feature` (−0.57 vs −0.42), not for `random` (−0.28).** Mixed. Note that ρ is negative everywhere except feature-α0.5: the sampler commits *later* positions first, which matches the trailing filler being settled early. Since filler share differs a lot between arms, ρ is confounded with how much padding there is; a filler-excluded ρ would be cleaner.

**Also seen:** at α=2, both directions switch the output language from Chinese to English. That is shared by feature and random, so by our own control rule it's a perturbation effect, not something specific to the amplified features.

### Grid 2 (Base, `bos` frame)
With only the start token, Base mostly emits blank lines (filler 0.61). Its non-empty samples are scraps of the web: the middle of a Chinese pandas tutorial, a Java getter, `♪` repeated, and two transcripts of chat logs ("Human: 1 等于 1 / Asistant: 1 = 1"). Pushing in either direction collapses it into counting and list patterns. No assistant persona. See PREDICTIONS.md.

**Next:** sweep α ∈ {0.75, 1, 1.25, 1.5} (where D1 can be measured); ρ excluding filler positions; layer sweep (4/16/28); Base model with the `bos` frame (downloaded).


## Run it

Locally (Apple Silicon or CUDA; ~16 GB for fp16 weights):

```bash
pip install torch transformers
python3 -m dream.llada --run-id grid1 --frame chat --alphas 0,0.5,2 \
    --directions feature,random --seeds 0,1,2,3,4,5,6,7,8,9 --gen-len 64 --steps 64
python3 -m dream.readout --run-id grid1 --ppl-model mlx-community/Qwen2.5-1.5B-Instruct-4bit   # ppl needs mlx-lm
```

On an M-series Mac with 64 GB: ~45 s to load, about 0.25 s per denoising step.

On RunPod: see [runpod/README.md](runpod/README.md).

Each sample is one line in `runs/<run-id>/envelopes.jsonl`. It records the model, frame,
layer, direction, α, seed, sampler settings, banned tokens, the step at which each position
committed, timing, peak memory, library versions and the harness git SHA. Runs are
append-only, and completed cells are skipped on resume.

## Caveats
- A resemblance between dream text and anything else is similarity, not evidence of mechanism.
- "Feature" here is a residual-stream direction, not an interpretable SAE feature. LLaDA has no public SAE.
- 10 seeds per cell is a pilot, not a population estimate.

## License
MIT (see LICENSE).
