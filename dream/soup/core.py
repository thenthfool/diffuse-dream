"""Agent: Plover (Claude Code) · 2026-12-04 · the soup: tapes, epochs, mutation (CPU only)

A soup of n tapes of L bytes (default 64). One epoch pairs every tape with another at random (a permutation, taken two
at a time), runs each pair as one 2L-byte BFF program (bff.c) and splits it back, then mutates: each byte of the soup
becomes a uniformly random byte with probability `mut` (the paper's 0.024%). The C core is compiled on first use.
"""
from __future__ import annotations

import ctypes
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SRC, LIB = HERE / "bff.c", HERE / "libbff.so"
OPS = b"<>{}-+.,[]"
IS_OP = np.zeros(256, bool)
IS_OP[list(OPS)] = True


def _lib():
    if not LIB.exists() or LIB.stat().st_mtime < SRC.stat().st_mtime:
        subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-o", str(LIB), str(SRC), "-lpthread"], check=True)
    lib = ctypes.CDLL(str(LIB))
    p8, p32 = ctypes.POINTER(ctypes.c_uint8), ctypes.POINTER(ctypes.c_int32)
    lib.bff_run_pairs.argtypes = [p8, p8, ctypes.c_int64, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    lib.bff_run_pairs.restype = ctypes.c_int64
    lib.bff_edit_matrix.argtypes = [p8, p32, ctypes.c_int, ctypes.c_int, p32]
    lib.bff_edit_matrix.restype = ctypes.c_int
    return lib


_L = None


def lib():
    global _L
    if _L is None:
        _L = _lib()
    return _L


def run_pairs(a: np.ndarray, b: np.ndarray, maxsteps: int = 8192, threads: int = 6) -> int:
    """Run concat(a[i], b[i]) for every row, in place. a, b: uint8 (n, L), C-contiguous. Returns total steps."""
    assert a.dtype == np.uint8 and b.dtype == np.uint8 and a.shape == b.shape
    a, b = np.ascontiguousarray(a), np.ascontiguousarray(b)
    p8 = ctypes.POINTER(ctypes.c_uint8)
    steps = lib().bff_run_pairs(a.ctypes.data_as(p8), b.ctypes.data_as(p8), a.shape[0], a.shape[1], maxsteps, threads)
    return int(steps), a, b


def edit_matrix(seqs: list[bytes]) -> np.ndarray:
    n = len(seqs)
    m = max(1, max((len(s) for s in seqs), default=1))
    buf = np.zeros((n, m), np.uint8)
    lens = np.zeros(n, np.int32)
    for i, s in enumerate(seqs):
        buf[i, :len(s)] = np.frombuffer(s, np.uint8)
        lens[i] = len(s)
    out = np.zeros((n, n), np.int32)
    lib().bff_edit_matrix(buf.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)), lens.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                          n, m, out.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)))
    return out


class Soup:
    def __init__(self, n: int = 1 << 17, L: int = 64, seed: int = 0, mut: float = 0.00024, maxsteps: int = 8192,
                 threads: int = 6):
        self.n, self.L, self.mut, self.maxsteps, self.threads = n, L, mut, maxsteps, threads
        self.rng = np.random.default_rng(seed)
        self.tapes = self.rng.integers(0, 256, (n, L), dtype=np.uint8)
        self.epoch = 0
        self.last_steps = 0

    def step(self):
        perm = self.rng.permutation(self.n)
        h = self.n // 2
        ia, ib = perm[:h], perm[h:2 * h]
        steps, a, b = run_pairs(self.tapes[ia], self.tapes[ib], self.maxsteps, self.threads)
        self.tapes[ia], self.tapes[ib] = a, b
        k = self.rng.binomial(self.n * self.L, self.mut)
        if k:
            pos = self.rng.integers(0, self.n * self.L, k)
            self.tapes.reshape(-1)[pos] = self.rng.integers(0, 256, k, dtype=np.uint8)
        self.epoch += 1
        self.last_steps = steps
        return steps
