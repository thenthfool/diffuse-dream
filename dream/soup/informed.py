"""Agent: Plover (Claude Code) · 2026-12-04 · LLaDA as a mutation operator for the soup

A tape is shown to LLaDA-8B-Instruct as 64 one-character tokens: each BFF instruction as itself, a zero byte as `0`,
any other byte as `_`. The tape follows a short manual of the language (below; no example programs, and nothing
about copying or survival). The masked bytes are filled with dream.carts.fill_masks (the carts sampler: Gumbel-max
at a temperature, the most confident `per_step` masks of each tape committed per step), restricted to eleven
tokens: the ten instructions and `0`. A `0` is written as the byte 0, an instruction as its ASCII byte.

Tokens are built one character at a time, so `[[` is two `[` tokens, not the tokenizer's merged `[[` token. That is
a little off LLaDA's usual input, the price of one token per byte.
"""
from __future__ import annotations

import numpy as np

from dream.soup.core import IS_OP

MANUAL = (
    "BFF is a small self-modifying programming language. A program is a tape of bytes. An instruction pointer and two "
    "heads start at position 0, and the program runs until the instruction pointer leaves the tape.\n"
    "< and > move head 0 left and right. { and } move head 1 left and right. - and + decrease and increase the byte "
    "at head 0. . copies the byte at head 0 to head 1. , copies the byte at head 1 to head 0. [ jumps forward past "
    "the matching ] if the byte at head 0 is zero. ] jumps back to the matching [ if the byte at head 0 is not zero. "
    "Every other byte does nothing.\n"
    "Tapes are 64 bytes long. Two tapes meet: they are joined end to end, run as one program, and split apart again. "
    "Below, 0 is a zero byte and _ is any other byte that does nothing.\n"
    "A tape:\n")
SYMS = "<>{}-+.,[]0"


def render(tape: np.ndarray) -> str:
    return "".join(chr(b) if IS_OP[b] else ("0" if b == 0 else "_") for b in tape)


class Filler:
    def __init__(self, temperature: float = 0.7, per_step: int = 4, seed: int = 0, batch: int = 8, model=None,
                 tok=None, device=None):
        import torch
        from dream.llada import MODEL, patch_transformers
        self.torch = torch
        if model is None:
            patch_transformers()
            from transformers import AutoModel, AutoTokenizer
            device = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
            tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
            model = AutoModel.from_pretrained(MODEL, trust_remote_code=True, dtype=torch.float16,
                                              low_cpu_mem_usage=True).to(device).eval()
            model.config.use_cache = False
            model.requires_grad_(False)
        self.model, self.tok, self.dev = model, tok, device or "cpu"
        self.temperature, self.per_step, self.batch = temperature, per_step, batch
        self.gen = torch.Generator().manual_seed(seed)
        self.prefix = tok((tok.bos_token or "") + MANUAL, add_special_tokens=False).input_ids
        ids = {}
        for c in SYMS + "_":
            t = tok(c, add_special_tokens=False).input_ids
            assert len(t) == 1, (c, t)
            ids[c] = t[0]
        self.sym_id = ids
        self.allowed = torch.tensor([ids[c] for c in SYMS], device=self.dev)
        self.id_byte = {ids[c]: (0 if c == "0" else ord(c)) for c in SYMS}

    def render(self, tape: np.ndarray) -> str:
        return render(tape)

    def fill(self, tapes: np.ndarray, masks: np.ndarray) -> np.ndarray:
        """tapes: uint8 (k, L); masks: bool (k, L). Returns new tapes with the masked bytes filled by LLaDA."""
        torch = self.torch
        from dream.carts import fill_masks
        from dream.llada import MASK_ID
        out = tapes.copy()
        rows = [r for r in range(len(tapes)) if masks[r].any()]
        P = len(self.prefix)
        for c in range(0, len(rows), self.batch):
            chunk = rows[c:c + self.batch]
            x = torch.tensor([self.prefix + [MASK_ID if masks[r, j] else self.sym_id[render(tapes[r][j:j + 1])]
                                             for j in range(tapes.shape[1])] for r in chunk], device=self.dev)
            fill_masks(self.model, x, gen=self.gen, temperature=self.temperature, per_step=self.per_step,
                       allowed=self.allowed)
            filled = x[:, P:].tolist()
            for r, ids in zip(chunk, filled):
                for j in np.nonzero(masks[r])[0]:
                    out[r, j] = self.id_byte[ids[j]]
        return out
