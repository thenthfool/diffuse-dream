"""python3 pack.py model.npz out.bin : the network in one file for the browser. One byte for most numbers, four for the lists and the three small tables"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import json, sys, numpy as np
def pack(path, out):
    w = dict(np.load(path)); width, layers, heads, eyes = (int(v) for v in w.pop("shape")); parts, body = [], b""
    w["see.weight"] = w["see.weight"].transpose(1, 2, 3, 0).reshape(-1, eyes)      # for each place in the 7 x 7 patch and each letter: what it adds
    for name, a in w.items():
        exact = a.ndim == 1 or name in ("see.weight", "think.weight", "write.weight"); parts.append([name, list(a.shape), int(exact)]); a = a.astype(np.float32)
        if exact: body += a.tobytes(); continue
        s = np.maximum(np.abs(a).max(1), 1e-9) / 127; body += s.astype(np.float32).tobytes() + np.round(a / s[:, None]).astype(np.int8).tobytes()
    open(out, "wb").write((json.dumps(dict(width=width, layers=layers, heads=heads, eyes=eyes, parts=parts), separators=(",", ":")) + "\n").encode() + body)
if __name__ == "__main__": pack(*sys.argv[1:3])
