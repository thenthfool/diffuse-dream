"""PDD on a laptop: a starter for the byte-scale PDD research proposal (thenthfool.github.io/diffuse-dream/pdd-project.html)

A tiny byte model learned to name things. Asked for a style ("Use CONSTANTS."), it obeys only some of the time. We teach it
to obey in two ways, from the same drafts:
  grade   each draft is right or wrong. Keep the right ones and train on them.
  edit    hide some letters of a draft. For each one, say how much every possible byte would cost. Train toward the base
          model's own odds, tilted away from the costly bytes (the PDD target).

Here the editor is handed the right answer, so "edit" should win. That tests your training loop, not the idea. The research
starts when you replace cost() with an editor that has to learn what good looks like.

Put this file next to byte_diffusion.py (github.com/thenthfool/byte-diffusion, revision b5a126c), then:
  python pdd_starter.py --seed 0      # a few minutes on a laptop CPU

Guesses, written before the first full run (22 December 2026, Plover), for three seeds on DEV names:
  G1  with 32 drafts, "edit" obeys at least 20 points more often than "grade"
  G2  with 512 drafts they are within 10 points of each other
  G3  both keep the old habit on blank requests within 10 points of the base model
What happened (obeys, seeds 0, 1, 2; the base model obeys 21, 23, 22):
  32 drafts    grade 58, 42, 69   edit 79, 82, 79     G1 held: 24 points apart on average
  128 drafts   grade 79, 76, 82   edit 88, 86, 85
  512 drafts   grade 87, 84, 86   edit 88, 87, 88     G2 held: 2 points apart
  G3 missed in one run of 18: grade, 128 drafts, seed 1 fell from 100 to 86. The rest stayed at 94 or above.
"""
import argparse
import copy
import itertools
import random
import time

import torch
from torch.nn import functional as F

from byte_diffusion import ByteDiffusion, Config, MASK, corrupt, sample

WORDS = "get set user name file path load save key map list item page view time date node edge text line".split()
STYLES = {"Use snake_case.": "_".join, "Use kebab-case.": "-".join, "Use CONSTANTS.": lambda w: "_".join(w).upper(),
          "Use camelCase.": lambda w: w[0] + "".join(x.title() for x in w[1:])}
HABIT = "Use snake_case."          # what the base model does when nobody asks, and often when somebody does
names = list(itertools.permutations(WORDS, 3))
random.Random(1).shuffle(names)
TEST, DEV, TRAIN = names[:300], names[300:600], names[600:]
REPLY = slice(32, 48)              # a row is 48 bytes: the request, the words, the reply


def row(request, words, reply=""):
    return list(b"".join(s.encode().ljust(16)[:16] for s in (request, " ".join(words), reply)))


def tensor(rows):
    return torch.tensor(rows, dtype=torch.long)


def hide(clean):
    """Hide a random part of each reply. The request and the words always stay visible."""
    noisy = clean.clone()
    noisy[:, REPLY] = corrupt(clean[:, REPLY])
    return noisy


def update(model, opt, noisy, target):
    """One step toward target: byte ids, or a whole distribution over the 256 bytes at every hidden position."""
    hidden = (noisy == MASK).float()
    loss = F.cross_entropy(model(noisy).transpose(1, 2), target if target.dim() == 2 else target.transpose(1, 2), reduction="none")
    loss = ((loss * hidden).sum(1) / hidden.sum(1)).mean()
    opt.zero_grad(set_to_none=True)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    opt.step()


def draft(model, prompts, temperature=1.0):
    x = tensor([row(r, w) for r, w in prompts])
    x[:, REPLY] = MASK
    return sample(model.eval(), x, temperature=temperature)


def right(rows, prompts):
    return torch.tensor([bytes(x[REPLY].tolist()) == bytes(row("", w, STYLES[r or HABIT](w))[REPLY]) for x, (r, w) in zip(rows, prompts)])


def score(model, words):
    """Share of exact replies: for the three styles it must be asked for, and for its habit when the request is blank."""
    asked = [(r, w) for r in STYLES if r != HABIT for w in words]
    blank = [("", w) for w in words]
    return [100 * right(draft(model, p, .25), p).float().mean().item() for p in (asked, blank)]


def pretrain(rate, steps, rng):
    model = ByteDiffusion(Config(context=48)).train()
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    for _ in range(steps):
        rows = []
        for _ in range(128):
            r, w = rng.choice(list(STYLES)), rng.choice(TRAIN)
            r_shown = "" if rng.random() < .15 else r
            obeys = r_shown and rng.random() < rate
            rows.append(row(r_shown, w, STYLES[r if obeys else HABIT](w)))
        clean = tensor(rows)
        update(model, opt, hide(clean), clean)
        sched.step()
    return model


def cost(noisy, answer):
    """The editor's opinion: 1 for every byte that is wrong at its position, 0 for the right one. REPLACE THIS."""
    return 1 - F.one_hot(answer, 256).float()


def teach(base, how, n_drafts, steps, strength, rng):
    """Returns the student and how many drafts were usable. 15% of every batch rehearses the old habit on blank requests."""
    student = copy.deepcopy(base)
    prompts = [(rng.choice(list(STYLES)), rng.choice(TRAIN)) for _ in range(n_drafts)]
    drafts = draft(base, prompts)
    answers = tensor([row(r, w, STYLES[r](w)) for r, w in prompts])
    if how == "grade":
        keep = right(drafts, prompts)
        drafts, answers = drafts[keep], answers[keep]
    blanks = draft(base, [("", rng.choice(TRAIN)) for _ in range(256)])
    if not len(drafts):
        return student, 0
    opt = torch.optim.AdamW(student.train().parameters(), lr=3e-4)
    for _ in range(steps):
        i, b = torch.randint(len(drafts), (54,)), torch.randint(len(blanks), (10,))
        clean = torch.cat([drafts[i], blanks[b]])
        noisy = hide(clean)
        target = F.one_hot(clean, 256).float()                    # grade: the letters of a draft that was right
        if how == "edit":
            with torch.no_grad():
                odds = base(noisy[:54]).log_softmax(-1)           # the base model's own odds at each hidden letter
            target[:54] = (odds - strength * cost(noisy[:54], answers[i])).softmax(-1)
        update(student, opt, noisy, target)
    return student, len(drafts)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rate", type=float, default=.4, help="how often the base model's training data obeyed the request")
    ap.add_argument("--pretrain", type=int, default=1500)
    ap.add_argument("--steps", type=int, default=128, help="updates for every student, whatever it learns from")
    ap.add_argument("--strength", type=float, default=8.0, help="how hard the edit tilts the base model's odds")
    ap.add_argument("--drafts", type=int, nargs="+", default=[32, 128, 512])
    ap.add_argument("--test", action="store_true", help="score on TEST. Leave this off until your choices are final")
    a = ap.parse_args()
    torch.set_num_threads(4)
    torch.manual_seed(a.seed)
    rng, words, t0 = random.Random(a.seed), (TEST if a.test else DEV)[:100], time.time()
    base = pretrain(a.rate, a.pretrain, rng)
    asked, blank = score(base, words)
    print(f"{'':8}{'drafts':>8}{'usable':>8}{'obeys':>8}{'habit':>8}   seconds")
    print(f"{'base':8}{'':8}{'':8}{asked:7.0f}%{blank:7.0f}%   {time.time() - t0:.0f}", flush=True)
    for n in a.drafts:
        for how in ("grade", "edit"):
            t1 = time.time()
            student, usable = teach(base, how, n, a.steps, a.strength, random.Random(1000 * a.seed + n))   # same prompts for both
            secs = time.time() - t1
            asked, blank = score(student, words)
            print(f"{how:8}{n:8}{usable:8}{asked:7.0f}%{blank:7.0f}%   {secs:.0f}", flush=True)
