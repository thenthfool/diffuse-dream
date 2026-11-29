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

Grid 1 (Instruct, `chat` frame, 64 tokens, 10 seeds × α ∈ {0, 0.5, 2} × {feature, random}): *in progress.*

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
