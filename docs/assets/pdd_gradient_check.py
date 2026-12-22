"""Trace three gradient paths and exact counterfactual costs through Byte Diffusion.

Use the pinned byte-diffusion revision b5a126c, from the same directory as
byte_diffusion.py. Run python pdd_gradient_check.py. This uses random weights
and one fixed masked position: it tests the graph, not training quality.
"""
import copy

import torch
from torch import nn
from torch.nn import functional as F

from byte_diffusion import ByteDiffusion, Config, MASK, N_BYTES


class LoRA(nn.Module):
    """Rank-four update of the public denoiser's coarse pack projection."""

    def __init__(self, base, rank=4):
        super().__init__()
        self.base = base
        self.a = nn.Linear(base.in_features, rank, bias=False)
        self.b = nn.Linear(rank, base.out_features, bias=False)
        nn.init.zeros_(self.b.weight)

    def forward(self, x):
        return self.base(x) + self.b(self.a(x))


def features(teacher, ids, position, embedding=None):
    """Read the mixer representation, optionally replacing one input embedding.

    The public model's forward accepts only integer IDs. At this fixed,
    patch-aligned length, a hook on embed lets us supply a continuous value
    at one position. A second hook reads the coarse mixer output. Neither
    changes the teacher weights.
    """
    hidden = []

    def capture(_module, _inputs, output):
        hidden.append(output[:, 8:12].mean(dim=1))

    def replace(_module, _inputs, output):
        changed = output.clone()
        changed[:, position] = embedding
        return changed

    capture_handle = teacher.mix.register_forward_hook(capture)
    embed_handle = teacher.embed.register_forward_hook(replace) if embedding is not None else None
    try:
        teacher(ids)
    finally:
        capture_handle.remove()
        if embed_handle is not None:
            embed_handle.remove()
    return hidden[0]


def main():
    torch.manual_seed(7)
    torch.set_num_threads(2)

    config = Config(context=48, patch_size=4, byte_dim=8, width=16, layers=1, heads=2)
    base = ByteDiffusion(config).double().eval().requires_grad_(False)
    teacher = copy.deepcopy(base)
    student = copy.deepcopy(base)
    student.pack = LoRA(student.pack).double()
    adapter = student.pack.b.weight

    def record(reply):
        fields = ("Use CONSTANTS.", "page user time", reply)
        return torch.tensor([list("".join(s.ljust(16) for s in fields).encode("ascii"))])

    draft = record("page_user_time")
    answer = record("PAGE_USER_TIME")
    position = 32  # first editable byte; the request and input are fixed
    masked = draft.clone()
    masked[:, position] = MASK
    vocabulary = teacher.embed.weight[:N_BYTES].detach()

    def student_logits():
        return student(masked)[:, position]

    with torch.no_grad():
        reference_logp = base(masked)[:, position].log_softmax(-1)
        teacher_p = teacher(masked)[:, position].softmax(-1)
        goal = features(teacher, answer, position)

    def cost(embedding):
        h = features(teacher, masked, position, embedding)
        return 0.5 * (h - goal).square().sum()

    # Evaluate every possible replacement with the same frozen scorer.
    # The 256 candidates are batched here, all with the other bytes fixed.
    with torch.no_grad():
        candidates = draft.repeat(N_BYTES, 1)
        candidates[:, position] = torch.arange(N_BYTES)
        candidate_features = features(teacher, candidates, position)
        exact_cost = 0.5 * (candidate_features - goal).square().sum(-1).unsqueeze(0)
        mean_cost = (reference_logp.exp() * exact_cost).sum()

    # A. Scalar reward for the completed draft, one replayed decision.
    # A real rollout loss sums log probabilities over its reveal trajectory.
    # Use the exact expected cost as an ideal baseline in this graph check.
    advantage = (mean_cost - exact_cost[0, ord("p")]).detach()
    judge_loss = -advantage * student_logits().log_softmax(-1)[0, ord("p")]
    judge_grad, = torch.autograd.grad(judge_loss, adapter)

    # The expected discrete cost can be summed exactly at one position.
    # Its logit derivative equals the expected score-function gradient.
    logits = student_logits()
    probs = logits.softmax(-1)
    expected_cost = (probs * exact_cost).sum()
    exact_logit_grad, = torch.autograd.grad(expected_cost, logits)
    assert torch.allclose(exact_logit_grad, probs * (exact_cost - expected_cost.detach()))

    # B. Local teacher gradient. Estimate the cost of all 256 possible
    # replacements using one feature-loss backward pass.
    embedding = (teacher_p @ vocabulary).detach().requires_grad_(True)
    local_loss = cost(embedding)
    g, = torch.autograd.grad(local_loss, embedding)
    candidate_cost = g @ (vocabulary - embedding.detach()).T

    # Finite-difference test of the teacher's input gradient.
    direction = F.normalize(torch.randn_like(embedding), dim=-1)
    eps = 1e-5
    finite_difference = (cost(embedding + eps * direction) - cost(embedding - eps * direction)) / (2 * eps)
    assert torch.allclose(finite_difference, (g * direction).sum(), rtol=1e-4, atol=1e-7)

    # Compare the first-order estimate with the actual discrete swaps.
    # Offsets cancel in softmax, so compare centered costs.
    exact_centered = exact_cost - exact_cost.mean(-1, keepdim=True)
    approx_centered = candidate_cost - candidate_cost.mean(-1, keepdim=True)
    cosine = F.cosine_similarity(exact_centered, approx_centered).item()
    assert -1.0 <= cosine <= 1.0

    # Detach teacher targets. Only student logits and adapter are in this graph.
    target = (reference_logp - 2 * candidate_cost).softmax(-1).detach()
    logits = student_logits()
    soft_loss = -(target * logits.log_softmax(-1)).sum()
    logit_grad, soft_grad = torch.autograd.grad(soft_loss, (logits, adapter))
    assert torch.allclose(logit_grad, logits.softmax(-1) - target)

    # C. Proposed direct path. Hard byte in forward, soft approximation in
    # backward. Fixed mask and position; there is no differentiable sampling
    # loop. The frozen teacher transmits gradients to its input.
    probs = student_logits().softmax(-1)
    hard = F.one_hot(probs.argmax(-1), N_BYTES).to(probs.dtype)
    straight_through = hard + (probs - probs.detach())
    direct_loss = cost(straight_through @ vocabulary)
    direct_grad, = torch.autograd.grad(direct_loss, adapter)

    print("masked logits:", tuple(student(masked).shape))
    print("teacher embedding gradient:", tuple(g.shape))
    print("candidate costs:", tuple(candidate_cost.shape))
    print("exact swap costs:", tuple(exact_cost.shape))
    print(f"exact vs linearized costs, cosine: {cosine:.4f}")
    for name, grad in (("Scalar reward", judge_grad), ("Soft PDD", soft_grad), ("Direct path", direct_grad)):
        print(f"{name:15} ||dL/dB|| = {grad.norm().item():.8f}")
        assert torch.isfinite(grad).all() and grad.norm() > 0
    assert not any(p.requires_grad or p.grad is not None for p in teacher.parameters())
    assert not any(p.requires_grad for p in base.parameters())
    assert set(name for name, p in student.named_parameters() if p.requires_grad) == {"pack.a.weight", "pack.b.weight"}
    print("Gradient checks passed. Teacher and base weights are frozen.")


if __name__ == "__main__":
    main()
