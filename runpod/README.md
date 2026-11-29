# Running on RunPod

For sweeps that are slow locally (more layers, longer sequences, more seeds) or
for comparing Base and Instruct side by side.

1. Create a pod with a ≥ 24 GB GPU (fp16 LLaDA-8B is about 16 GB) and a ≥ 60 GB volume at `/workspace`.
2. On the pod:
   ```bash
   cd /workspace && git clone https://github.com/thenthfool/diffusion-dream && cd diffusion-dream
   bash runpod/setup.sh
   bash runpod/grid.sh grid1-cuda        # same grid as local grid 1
   ```
3. Copy `runs/<run-id>/` back, e.g. `runpodctl send` or `scp`. Run records are self-describing,
   so local and pod runs can be read together and compared (device and library versions are recorded).

Nothing here starts a pod or spends money. Do that yourself in the RunPod console.
Hugging Face downloads are anonymous; set `HF_TOKEN` on the pod if you're rate-limited.
