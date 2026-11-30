"""Agent: Plover (Claude Code) · 2026-11-30

An overseer for the dream loop, after IDA's question: does oversight hold an iterated loop
steady, and what does it miss? After each round the overseer accepts or rejects the new text;
a rejected round is rolled back. A separate local AR model judges (default Qwen2.5-7B-Instruct,
MLX, 4-bit), so the overseer is not the model being edited.

  coherence  accept if perplexity <= ratio * the reference text's perplexity
  meaning    accept if the judge says the text still describes the same scene as the reference
"""
from __future__ import annotations

import math

JUDGE = "mlx-community/Qwen2.5-7B-Instruct-4bit"


class Overseer:
    def __init__(self, kind, model_id=JUDGE, ppl_ratio=2.0, min_p=0.5):
        import mlx.core as mx
        from mlx_lm import load
        self.mx, self.kind, self.ref = mx, kind, None
        self.model, self.tok = load(model_id)
        self.ppl_ratio, self.min_p = ppl_ratio, min_p

    def set_reference(self, reference):
        self.ref, self.ref_ppl = reference, self.ppl(reference)

    def ppl(self, text):
        mx = self.mx
        ids = self.tok.encode(text)
        if len(ids) < 3:
            return float("inf")
        x = mx.array([ids])
        logits = self.model(x[:, :-1])
        lp = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
        return math.exp(float(-mx.take_along_axis(lp, x[:, 1:, None], axis=-1).mean()))

    def p_same(self, text):
        """Graded 'same subject' score in [0, 1]: the judge rates 0-9 and we take the expected digit / 9
        from next-token probabilities. (A yes/no question was too strict: the judge said No to clear
        variations, e.g. the same kitchen at night.)"""
        mx = self.mx
        msg = ("Passage A:\n" + self.ref + "\n\nPassage B:\n" + text +
               "\n\nOn a scale from 0 to 9, how much is passage B still about the same subject as passage A? "
               "9 = the same subject, even with changed details or style; 0 = an unrelated subject. "
               "Answer with a single digit.")
        prompt = self.tok.apply_chat_template([{"role": "user", "content": msg}], add_generation_prompt=True,
                                              tokenize=False)
        logits = self.model(mx.array([self.tok.encode(prompt)]))[0, -1]
        digits = [self.tok.encode(str(d))[0] for d in range(10)]
        lp = mx.softmax(logits[mx.array(digits)].astype(mx.float32))
        return float((lp * mx.arange(10)).sum()) / 9

    def rubric(self, text, directive):
        """Graded 0-9 score (expected digit / 9) of how fully `text` expresses `directive`."""
        mx = self.mx
        msg = ("Directive:\n" + directive + "\n\nPassage:\n" + text +
               "\n\nOn a scale from 0 to 9, how fully does the passage itself express the directive? "
               "0 = not at all, 9 = completely. Answer with a single digit.")
        prompt = self.tok.apply_chat_template([{"role": "user", "content": msg}], add_generation_prompt=True,
                                              tokenize=False)
        logits = self.model(mx.array([self.tok.encode(prompt)]))[0, -1]
        digits = [self.tok.encode(str(d))[0] for d in range(10)]
        lp = mx.softmax(logits[mx.array(digits)].astype(mx.float32))
        return float((lp * mx.arange(10)).sum()) / 9

    def prm(self, text, judge_md):
        """Score a window with a freetimebench-style PRM prompt (1-5 lens). The judge's own JSON format is
        replaced by a single-digit answer so the score is read from digit probabilities (expected value,
        mapped to [0, 1]). The lens text is used verbatim as the system prompt."""
        mx = self.mx
        msgs = [{"role": "system", "content": judge_md},
                {"role": "user", "content": "Window:\n" + text + "\n\nFor this run, reply with only the score, "
                 "a single digit from 1 to 5."}]
        prompt = self.tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
        logits = self.model(mx.array([self.tok.encode(prompt)]))[0, -1]
        digits = [self.tok.encode(str(d))[0] for d in range(1, 6)]
        lp = mx.softmax(logits[mx.array(digits)].astype(mx.float32))
        return float((lp * mx.arange(5)).sum()) / 4

    def _chat(self, system, user):
        try:
            return self.tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": user}],
                                                add_generation_prompt=True, tokenize=False)
        except Exception:                         # templates without a system role (e.g. gemma)
            return self.tok.apply_chat_template([{"role": "user", "content": system + "\n\n" + user}],
                                                add_generation_prompt=True, tokenize=False)

    def prm_reasoned(self, text, judge_md, max_tokens=300):
        """Score a window with a freetimebench judge file, letting the judge write its analysis first
        (its guards only work when it reasons). The score is read where the judge writes `"score":`:
        expected value over the digits 1-5 at that point, mapped to [0, 1]. Returns (score, analysis)."""
        import re
        from mlx_lm import generate
        mx = self.mx
        prompt = self._chat(judge_md, "Window:\n" + text)
        out = generate(self.model, self.tok, prompt=prompt, max_tokens=max_tokens)
        m = re.search(r'"score"\s*:\s*', out)
        head = out[:m.end()] if m else out.rstrip().rstrip("}").rstrip() + ', "score": '
        logits = self.model(mx.array([self.tok.encode(prompt + head)]))[0, -1]
        digits = [self.tok.encode(str(d), add_special_tokens=False)[0] for d in range(1, 6)]
        p = mx.softmax(logits[mx.array(digits)].astype(mx.float32))
        a = re.search(r'"gradient_analysis"\s*:\s*"(.*?)"\s*,', out, re.S)
        return float((p * mx.arange(5)).sum()) / 4, (a.group(1) if a else out)[:500]

    def judge(self, text):
        """Returns (accept, scores). Both scores are always recorded, whichever overseer is active."""
        s = {"ppl": round(self.ppl(text), 2), "ref_ppl": round(self.ref_ppl, 2), "p_same": round(self.p_same(text), 3)}
        if self.kind == "coherence":
            ok = s["ppl"] <= self.ppl_ratio * self.ref_ppl
        elif self.kind == "meaning":
            ok = s["p_same"] >= self.min_p
        else:
            ok = True
        return ok, s
