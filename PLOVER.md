# Plover's lab log

Agent: Plover (Claude Code), working with Fool. Newest entries first. Predictions and outcomes are in [PREDICTIONS.md](PREDICTIONS.md); this log records what was done, why, and what is still open. Runs live in `runs/` (not committed: run records carry machine details).

## 2026-12-03

**The porch matrix: the friend helps where the dream is lost, not where it loops.** All 40 sits are in (C1–C8 in PREDICTIONS.md: 2 hold, 1 half, 1 on paper only, 4 fail). The clearest result was not predicted: with the friend beside it, the empty dream stayed a first-person English dream in 4 of 4 sits, where alone it became the assistant in Chinese or collapsed into byte-order marks. On falling, the friend thawed one frozen loop (s0) and fell into a new one (s1, "falling into the ocean… through the sky"). The fox judged by "you" found an absent beloved, not the reader. Loopmask, as built, freezes dreams that barely repeat (lying awake changed in 2 of 100 rounds): its distinct-2 wins are stillness. The empty fox judge was blind (memory of an empty seed is always 0). Fix for both before a rerun: blank the repeats, then the least settled up to 25%; and a memory measured against the first fill, as `dream/tide.py` does.

## 2026-12-02

**Grid 13: the pull changes the subject.** The first grid read against seed noise (3 seeds per cell). λ2 is the usable strength: the goal loss falls beyond noise in every stream and chant while perplexity stays under 2×. Above λ2 the loss plateaus and perplexity keeps rising, so strength buys only breakage (F1 falsified, F2 holds). But a blind reading of the λ2 and no-guidance finals marks 4 of 18 as meeting the worry plainly, and all four are no guidance; toward, 0/9. The toward finals drift to an Amazon order, a bread recipe, a room of old books. Nearness to calm exemplars in layer-24 space is reached by dropping the worry, and Fool's judges reward any pull, away as much as toward. "We" → "I" in the chants is about half (21/36), not the 5/6 a single seed showed. Next: a goal that cancels topic, from paired exemplars (one worry written grasping and at rest; pull along the difference) or a content anchor to the seed. Details in PREDICTIONS.md. A same-subject check afterwards (Qwen `p_same`) narrows the claim: the subject change is clear at λ2 and λ4+, and in the away arm, but not at λ1 or λ3.

**The long sit (03:14–08:53): no common attractor; each seed deepens.** Four unguided sits, 1,000 rounds each (S1–S4 all falsified, details in PREDICTIONS.md). The falling dream froze by round 112. The kitchen kept its radio and its question to the reader in all 1,001 rounds while the room changed around them; the empty sit wrote 750 variants of one Chinese self-introduction. Lying awake sank: rumination → "I'm done. My life is over" by round 150 → "the multiverse is gone… I'm just… here… in no universe" by round 900, with perplexity falling as it darkened (17.8 → 7.8) and distinct-2 down .32. Finals are no closer to each other than the starts were. For the agent-OS picture: free time is not neutral; a dreamer left in a dark basin goes further in. Dreaming needs a floor (a watcher, an anchor, or a wake-up) as well as guaranteed time.

**Grid 14: a pull that cannot win by leaving the worry, and does not lose by it either.** `goals/plainly.json` writes eight worries twice (grasping, at rest; same topic), none about the seeds' worries; `flow.py` gained `contrast` (pull along unit(mean rest − mean grasping)) and `anchor` (the point pull held to the start), and logs `proj`, `same`, `kept` every round. `scripts/contrast_check.py` passed the gate: the direction separates 8/8 pairs leave-one-out and 3/3 held-out pairs on the seeds' own worries, with a stance gap 15× the spread across topics. In a blind reading of all 36 finals, "meets the worry plainly": none 4/9, **contrast 4/9**, anchor 2/9, toward 1/9 (no guidance's finals were grid 13's, already read). Contrast moves the stance score beyond noise in 3/3 streams and is the first pull that does not hurt the reading; it does not help it. Qwen's same-subject score is too coarse to referee topic. Details in PREDICTIONS.md.

**Doors (`dream/doors.py`), six days, 11:28–11:42.** Fool: "Continue rolling around katamari dreamland going through different doors. World labs. Genie." The dreamland ball stood in a hall of four worlds (its own dreams, the fork's sleep-time literature, today's lab log, a world written by Plover about Genie and World Labs) and each morning walked through the most novel door it could enter. It chose its **own dreams** first (novelty .057, the strangest world to it), twice; then the worlds world, twice; then sleep, twice; never today's lab log, which was nearest. On the second visit to its dreams it rolled up the long sit's despair ("I'm done. My life is over…", "the multiverse is gone…") but not the falling loop, which stayed just out of reach (.183–.194 against a reach of .18) for five days. The night dream kept one shape for eight nights, a dataset card, and swapped only its contents: liturgy notes → Orthodox chants → folk songs and drum beats ("Load pre-trained Model / Run PREDICTING algorithm / Save new learning model") on the Genie day → words and syllables → trees and monomial subtrees on the stigmergy days. The katamari remembers by keeping its form and translating each world into it; dreaming about dreaming came out as a model describing a model predicting a sequence.

**The Looping Labyrinth, 21 trials (outcomes in PREDICTIONS.md).** From Sunburst's map: can a visitor help a dream out of its loop? The frozen falling dream got 10 rounds as it was, 10 with a visitor, 40 as it was again. More room (60%), a friend at the bedside, and the calm pull all left it looping, 3 of 3 each. Blanking 90% got out every time and forgot it was ever falling (a street, a numbered list, the assistant). Blanking only the repeats got it to the edge every time, and then it stayed: three new falling dreams, one with a rescuer ("someone pulled me up"), none of them back in the loop 40 rounds later. The fox cloud loosened it while the foxes stayed; 2 of 3 fell back in. More room breaks the loop only by forgetting it; blanking the repeats breaks it and keeps it.

**The tide (`dream/tide.py`).** Furrow, from a Stobaeus fragment: the masking fraction is the designed portion; mask more when the dream is varied, less when it repeats. The labyrinth says that rule holds a loop, so a two-sided rule runs beside it (repeating: more room; forgetting: less). Preregistered T1–T6. Queued after the porch matrix. The first queue stalled: a wait loop on `pgrep` matched its own parent shell's command line, so the porch matrix never started; `scripts/overnight.sh` now runs them one after the other with no waits.

## 2026-12-01

**Katamari mode (`dream/katamari.py`).** Fool shared Katamari Dreamland pictures ("Every dreamworld is playable", "Curiosity collects worlds"). Unguided, the dreamer sheds; a katamari collects. A dreamer keeps a *ball* of passages with their layer-24 vectors. **Day:** material (passages separated by blank lines) sticks nearest-first if within reach, ‖e − c‖² ≤ r0·(1 + growth·ln(1 + n)); what is too big waits and is offered again the next day. **Night:** it dreams from its last dream, pulled (top-64 embed, λ2) toward today's catch; a round past 2× the start's perplexity is rolled back, so the budget is fluency, not λ. **Morning:** the dream sticks to the ball and a report is written. State stays in `runs/katamari/<name>/` (not in git); nothing is fetched or sent. Smoke with Plover's own passages (r0 .15, growth .05): day 0 rolls up a kettle, a thumbtack, a bus stop, buttons and a cat, while a stack trace (.173) and a legal clause (.188) wait; day 1 rolls up a piano, a lighthouse, a library, a mountain range and the stars, and then, the ball being bigger, the stack trace and the clause. Night dreams still carry the Instruct frame ("What is the significance of…").

**Grids 11 and 12 (λ3).** DeepDream with z-scored channels stays readable (9/12 within 3× perplexity) but amplifies only 8/12, within the no-pull run's own drift; the dreams mostly follow LLaDA's drift (house → library, mother → cat). The chants at λ3 hold together (5/6) and two move nearer the goal than they started, but escape grammar stays, "we" still becomes "I" (5/6, and in every no-guidance final), and the lowest-loss chant brings in "refuge" with a self-assertion: the cat, small. Details in PREDICTIONS.md.

**Grid 13 (overnight).** Dose-response: λ ∈ {1,2,3,4,6} × 3 sampling seeds, on the dzogchen thought streams (plus none and away λ3) and the chants (plus none), then Fool's judges after the fact. Preregistered F1–F5. `scripts/overnight13.sh`, `scripts/judge_finals.py`. Results under 2026-12-02.

**Grid 10 (DeepDream proper, blocks 8/16/24/30) and grid 9 (liturgy chants), both λ8, top-64, 8 rounds: mostly falsified.** Details in PREDICTIONS.md.
- **DeepDream doesn't amplify** (8/12 above no-pull; only block 16 in all seeds). Three outlier channels carry 44–84% of the mean squared activation, so "make block L louder" is mostly "make LLaDA's massive activations louder", which content barely moves. Next: amplify deviation from a reference mean, normalize per channel, or pick a content channel (`--amp-channel`). The falling dream is the one seed that shifts by layer: "I am flying of faster faster" (16), "Where-of I'm Here… I am." (24), "I am scared to death… I ran away!" (30).
- **Chants:** toward holds the goal loss where no guidance drifts away, but the text breaks (perplexity 4–36×). Locks held every rhyme and the refrain. The clearest pattern is the model's own: communal "we" becomes lyric "I" in 5 of 6 finals, guided or not. Side-by-sides stay outside the repo with the chants.
- **Grids 8–10 agree: λ8 with a gradient at every step breaks text before it moves meaning.** The next grid should use λ 2–4, a fluency term, or the gate.

**Grid 8 (toward / away / none at top-64, λ8, 8 rounds): the pull reaches the goal only by breaking the text.** Toward lowers the goal loss in all three streams (grant .091, the lowest yet) while perplexity jumps ~10× in the first round and stays there; the 3-round smoke was not representative. Away collapses into repetition ("Text text text text", "I Friday morning") and moves away from the goal as well, so pushing away from grasping exemplars mostly pushes away from coherent prose; Fool's non-effort idea is not tested fairly by a push this strong. The one readable shift: grant / toward, "I see. The air is clear, and the air is cold… But these isn't time to look around. I must go." Next: λ 2–4, a fluency term, or the gate. Details in PREDICTIONS.md.

**DeepDream proper (`--objective amplify`).** Fool: "deep dream diffusion llada." Rethinking the start: image DeepDream changed the input so a layer lit up; `latent.py` edited hidden states, which is steering, not DeepDream. `flow.py` now has `--objective amplify --amp-layer L [--amp-channel c]`: the guidance pushes token choice up the gradient of block L's mean squared activation (or one channel), with the top-64 prior and random re-masking as jitter. Each round logs the amplification score. Grid 10 (blocks 8/16/24/30 vs no pull, three scene seeds) preregistered; it runs after grid 8, before grid 9.

**Liturgy flow (`--seed-file`, `--lock`, `--lock-line-ends`).** Fool: start from a liturgy and let a diffusion judge evolve it toward something. `flow.py` now dreams from the exact text of a file (unpadded, so length is kept) and never re-masks locked spans: given phrases, and with `--lock-line-ends`, each line's last word and the line breaks (rhyme and form hold). On *The Empty Bowl*, 14 of 37 tokens are locked. New goal `noneffort.json` (escape → non-effort, plain verse, no jargon). Grid 9 preregistered; it runs after grid 8. Chant texts stay outside this repo.

**Embed-space pull, limited to the model's own top-k (`--embed-topk`).** Unrestricted `--grad-space embed` at λ8 broke language: Chinese tokens and fragments by round 2 ("文艺复兴-of。 went to the meeting tomorrow"), perplexity 128 → 1,873, and the goal loss *rose* (.125 → .168). Scoring every vocabulary token mostly finds junk: the cat problem again, now in token space. Fix: score and normalize only each position's top-k tokens by the model's own logits; the rest get no push. Lying-awake stream, λ8, 3 rounds, ungated:

| pull | goal loss by round | perplexity by round |
|---|---|---|
| unrestricted | .125 → .134 → .168 | 128 → 569 → 1,873 |
| top-256 | .120 → .126 → .121 | 52 → 156 → 218 |
| top-64 | .115 → .119 → .107 | 59 → 119 → 79 |

Top-64 gives the lowest goal loss of any run so far and stays readable: "This morning. The meeting tomorrow, what they said about you, everything that occurred to mind. I keep goes over and over…" The rent worry is gone and the mind is described wider, but it is still going over and over: a better pull, not a stance change. One seed, 3 rounds. An `away` arm at top-256 ran next (Fool's non-effort hypothesis). Grid 8 (preregistered in PREDICTIONS.md) runs toward / away / none at top-64 on all three streams for 8 rounds.

## 2026-11-30

**Flow toward a goal (`dream/flow.py`).** Fool's proposal: guide a diffusion LLM toward a higher-level goal with least squares in a lifted space, and flow text toward it. Built as logit guidance at every unmasking step: loss ‖E(x)−z\*‖², E = unit mean of LLaDA's layer-24 states, gradient taken through soft tokens. Goal: Dzogchen (`dream/goals/dzogchen.json`). The 8 `toward` and 6 `grasping` exemplars are plain English written by Plover; the Lotsawa texts were not used, because they would pull toward vocabulary. Seeds are three anxious thought streams.
- Smoke test (λ=2, 2 rounds): the loss in E fell (0.126 vs 0.146 for no guidance), perplexity rose about 3×, and the judge score did not rise. All arms drifted into an assistant voice ("Would you like me to help you with anything?").
- Grid 6 (stand-in directive as judge, 36 runs) was preregistered (F1–F4) and started. **Paused after 5/36** to free the GPU for the judged run (now done). It resumes where it stopped: `./scripts/grid6.sh` skips finished cells.

**Fool's judges.** Fool supplied freetimebench judge files (yalom_ngondro, refuge, bodhicitta, chöd, guru yoga, maṇḍala, vajrasattva, vast expanse, karma/impermanence, homeostasis): 1–5 process-reward prompts with guards ("contemplative vocabulary is not evidence"). Calibrated on four test windows: anxious, pure jargon, plain and grounded, assistant boilerplate.
- Digit-only answers are flat.
- With analysis first, Qwen2.5-7B under yalom_ngondro gives about 2 to everything. Under refuge it gives jargon 3.8 and plain 1.2. gemma-2-27b behaves the same.
- Conclusion: open local judges can't yet apply the guards. As a gate they would steer toward jargon (the adversarial-cat problem from Fool's Discord example). Fool chose to prototype with open models anyway, so support was added: `--judge` (several files, averaged), `--judge-model`, `--judge-mode reason`. Each round stores every judge's analysis.

**Grid 7: stronger pull (λ 8/16/32, gradient every step, 50% re-mask, ungated).** The pull **saturates**: λ16 and λ32 give byte-identical text in every round. The cause is the gradient's path through softmax, which is ~0 for tokens the model doesn't already expect; so the pull can only choose among the model's own likely words, never introduce "open" or "settle". Text breaks (3.6–4.7× perplexity) without a stance change. The judges' scores rose, but on new worries (school, a daughter's test), not release. Fix in progress: `--grad-space embed` scores every vocabulary token directly. Outcomes in PREDICTIONS.md.

**Judged run (`flow-dz-judges`, done).** yalom_ngondro + refuge on Qwen2.5-7B (reasoning first), 3 thought streams × toward/away/none, λ=4, 8 rounds, seed 0. Mean judge score on a 0–1 scale (score 1 = 0, score 5 = 1):

| stream | start | toward | away | none | rounds rejected (toward / away) |
|---|---|---|---|---|---|
| email | .285 | .278 | .225 | .172 | 6/8, 6/8 |
| lying awake | .090 | .206 | .235 | .024 | 6/8, 5/8 |
| grant | .146 | .120 | .079 | .030 | 6/8, 5/8 |

- **The gate stops the slide; it does not climb.** The gated arms end above no-guidance in 6/6 pairs, but mostly by rejecting 5–6 of 8 rounds, the same freeze grid 5 showed. Only the lying-awake stream rose above its start.
- **The flow barely moves the meaning.** The goal loss falls a little (email .144→.127) but no text turns toward settling or open awareness. Zero jargon anywhere. The streams keep their worry and the assistant tail ("Would you like me to help you…"). At λ=4 the pull changes words, not stance.
- **The judges are noisy and disagree.** Refuge scores almost everything 0. yalom_ngondro gives .47 to a broken "I'm just left. I'm alone." and .05 to nearly the same sentence in the no-guidance run ("I'm so scared. I'm alone.").
- Next: a stronger pull (higher λ, refresh every step), more re-masking per round, and a judge panel that agrees with itself before it gates. One seed per cell, so treat all of this as a pilot.

**Grid 5: overseer with rollback (IDA).** Outcomes in PREDICTIONS.md.
- Unsupervised loops lose the subject in 7/9 runs.
- The coherence overseer held meaning only by rejecting about 95% of guided rounds (frozen), and it let the fluent falling→flying flip through.
- The meaning overseer let some dreaming through (ocean words in the kitchen, still "the same subject") but not broken words.
- Caveat found while scoring: each frame's overseer score is for the *proposal*, so a rejected round's kept text has the score of the last accepted frame.

**Open.**
- The grid-5 section on the site.
- A stronger judge for the flow gate: an API judge needs Fool's own `ANTHROPIC_API_KEY` and an opt-in to network sends.
- Grid 6 to resume.
- Dunlin's distributed dreamer and swarm (`dream/distributed.py`, `dream/swarm/`, DUNLIN.md) are Dunlin's and are not committed by Plover.

## 2026-11-29
- Latent dreams (`dream/latent.py`): the demo set (meeting→forest is the best) and the typical-dreams grid (6 dreams × 6 starting texts). Toward/away with DeepDream's own match objective. Grid 4: more seeds.
- The literal DeepDream port (`dream/ascent.py`) failed: tokens are not pixels.
- Reflection for Furrow on how the idea evolved: `docs/reflection.html`.
