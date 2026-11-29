"""Agent: Plover (Claude Code) · 2026-11-29

The run envelope: one JSON object per model call, written once, never edited.
See docs/ARCHITECTURE.md §2.1. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import time
import uuid
from pathlib import Path

ENVELOPE_VERSION = "0.1.0"


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def harness_git_sha() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                             cwd=Path(__file__).resolve().parent, timeout=5)
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True,
                               cwd=Path(__file__).resolve().parent, timeout=5).stdout.strip()
        return out.stdout.strip() + ("-dirty" if dirty else "") if out.returncode == 0 else None
    except Exception:
        return None


def machine() -> dict:
    return {"host": platform.node(), "platform": platform.platform(),
            "python": platform.python_version(), "harness_git": harness_git_sha()}


def parse_json_object(text: str) -> tuple[dict | None, str | None]:
    """Parse the first {...} block. A failure is returned as data, never raised."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None, "no JSON object found"
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, f"JSONDecodeError: {e}"
    if not isinstance(obj, dict):
        return None, "top-level JSON is not an object"
    return obj, None


def new_envelope(*, request: dict, run_id: str, experiment_id: str, arm: str,
                 replicate: int, seed: int | None, model: dict, rendered_prompt: str,
                 chat_template: str) -> dict:
    return {
        "envelope_version": ENVELOPE_VERSION,
        "call_id": str(uuid.uuid4()),
        "run_id": run_id,
        "experiment_id": experiment_id,
        "arm": arm,
        "case_id": request["case_id"],
        "replicate": replicate,
        "seed": seed,
        "inputs": {
            "kit_id": request.get("kit_id"),
            "suite_id": request.get("suite_id"),
            "input_fingerprints": request.get("input_fingerprints"),
            "prompt_sha256": sha256(request["prompt"]),
            "chat_template": chat_template,
            "rendered_prompt_sha256": sha256(rendered_prompt),
        },
        "model": model,
        "machine": machine(),
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def finish(env: dict, *, raw_text: str, stop_reason: str | None, cost: dict) -> dict:
    parsed, err = parse_json_object(raw_text)
    env.update({
        "raw_text": raw_text,
        "response": parsed,           # suite.py-compatible field
        "parse_error": err,           # a malformed answer is a scored outcome
        "stop_reason": stop_reason,
        "cost": cost,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    })
    return env


class RunStore:
    """Append-only: one directory per run_id, envelopes.jsonl grows, nothing rewritten."""

    def __init__(self, root: Path, run_id: str):
        self.dir = Path(root) / run_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "envelopes.jsonl"

    def done_keys(self) -> set[tuple]:
        if not self.path.exists():
            return set()
        keys = set()
        for line in self.path.read_text().splitlines():
            e = json.loads(line)
            keys.add((e["arm"], e["case_id"], e["replicate"]))
        return keys

    def append(self, env: dict) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(env, ensure_ascii=False) + "\n")

    def write_once(self, name: str, obj: dict) -> None:
        p = self.dir / name
        if not p.exists():
            p.write_text(json.dumps(obj, indent=2, ensure_ascii=False))
