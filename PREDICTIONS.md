# Predictions log

Written before the results they predict. Amendments are dated and say why, and nothing gets deleted.

## 2026-11-29: grid 1 (written before any grid output was read)
- **D1** At α=2, the top-20 recurring word 4-grams under `feature` differ from those under `random` (Jaccard < 0.3). If not, the "attractors" are perturbation artifacts.
- **D2** Perplexity under a separate autoregressive model rises with α for both directions, and faster for `random` than `feature` at α=0.5.
- **D3** At α=0, no 4-gram appears in more than 3 of 10 seeds.
- **D4** *(withdrawn, see amendment)* Amplified positions commit earlier: the mean commit step of the first 25% of committed positions is lower at α=2 than at α=0.

### Amendment 2026-11-29 (before grid results were read)
D4 is vacuous: the sampler commits a fixed number of positions per step, so the
mean commit step of the first 25% of commits is the same in every run.
Replaced by:
- **D4′** The Spearman correlation between position and commit step is lower at α=2 than at α=0 (amplification disrupts the model's tendency to fill in a set order).

Note: these were first written for the `bos` frame. Smoke run 1 showed that frame is
degenerate (padding), so grid 1 uses the `chat` frame. The predictions carry over unchanged.

## 2026-11-29: grid 1 outcomes (recorded after the readout)
- D1: not testable (no recurring 4-grams at α=2 in either arm).
- D2: holds (and feature-α0.5 is *more* fluent than baseline).
- D3: falsified (6/10 baseline seeds share "我会尽力").
- D4′: holds for feature, not for random.

## 2026-11-29: grid 2, Base model (written before the run)
LLaDA-8B-**Base**, `bos` frame, EOS banned, 64 tokens, layer 16, 10 seeds, α ∈ {0, 0.5, 1, 2} × {feature, random}.
- **B1** The baseline is not padding-dominated (filler share < 0.32, grid 1's Instruct value): Base has no end-of-answer convention.
- **B2** The baseline has no assistant persona: "I'm a language model" / "helpful" / Chinese greetings appear in ≤1/10 seeds.
- **B3** D3 holds for Base: no word 4-gram appears in more than 3 of 10 baseline seeds.
- **B4** At α=1 (newly added), D1 is measurable and holds: Jaccard of feature vs random top-20 recurring 4-grams < 0.3.

## 2026-11-29: grid 3, "make it dream" (written before the run)
Grid 1 showed the Instruct model *performing* (the assistant script), not dreaming, and feature α=+0.5 only made the script louder. Grid 3 tries three ways out, on LLaDA-8B-Instruct, `chat` frame, 64 tokens, 3 seeds:
- **Negative feature push** (α = −0.5, −1): push *against* what is currently active.
- **Dream loop** (DeepDream's iteration): after each pass, re-mask a random 50% of positions and denoise again with the same push, 8 passes in total.
- **Temperature** 1.5 and 2 (grid 1 used 1.0).
Predictions:
- **G1** With the loop, the share of "assistant script" words (帮助/尽力/问题/告诉我/help/assist) falls from pass 1 to pass 8 in the negative-feature arms, and falls less (or not at all) in feature α=+0.5.
- **G2** Negative feature at α=−1 leaves the assistant script in ≤1/3 seeds at pass 8, versus ≥2/3 for baseline at the same temperature.
- **G3** The random-direction control at the same |α| drifts too (temperature and re-masking alone cause drift), but ends with more filler (whitespace share) than negative feature.

### Amendment (same day, before any grid-3 run): longer rollouts with DeepDream's zoom
The loop now also scrolls: each pass emits the oldest 50% of the 128-token window to a transcript, shifts the rest left, re-masks 25% of what remains, and dreams the freed tail. 12 passes ≈ 830 tokens of transcript per sample. Arms: baseline, feature α ∈ {−1, +0.5}, random α ∈ {−1, +0.5}; temperature 1.5 (2.0 deferred). G1–G3 now compare the **first** and **last** quarter of the transcript instead of pass 1 vs pass 8; the −0.5 arm is dropped for time.

## 2026-11-29: grid 2 outcomes (Base, recorded after the readout)
- B1 (baseline filler < 0.32): **falsified.** 0.61. Base with only the start token mostly emits blank lines too; banning EOS just moves its "nothing to say" onto newlines.
- B2 (persona in ≤1/10): **holds** (0/10 by keyword). But 2/10 baseline seeds write *transcripts* of chats ("Human: … Asistant: …", "用户/机器人 第4轮") — the dialogue format without the persona.
- B3 (no 4-gram in >3/10 baseline seeds): **holds** (max 1).
- B4 (feature vs random differ at α=1): **holds only trivially.** Each arm has at most one recurring 4-gram ("2 2 2 2"), so the Jaccard is 0 over a set of one. Both directions collapse into counting/list patterns ("2\n2\n2", "A.1 B.2 C.3", "words[1] = …").

## 2026-11-29: grid 3 outcomes (zoom dreams, recorded after the runs)
Scored as amended: assistant-script word count (帮助/尽力/问题/告诉我/help/assist) and whitespace share in the first vs last quarter of each ~1,000–2,300-character transcript. 3 seeds per arm, so every call below is weak.

- **G1 falsified as stated.** Negative feature (α=−1) never has the script to lose: counts are 0/1/0 in the first quarter. Meanwhile the loop alone strips it from baseline (23→2, 12→0, 11→10) and from feature α=+0.5 (19→0, 1→0, 2→4). The loop, not the feature direction, is what removes the assistant.
- **G2 holds, barely.** Script in the last quarter: α=−1 0/3 seeds (≤1/3 ✓); baseline 2/3 (≥2/3 ✓).
- **G3 half holds.** Random α=−1 drifts too (script 2/0/3 → 0/0/0) ✓. But it does not end with more filler than negative feature: mean last-quarter whitespace is 0.17 for random vs 0.23 for feature ✗.
- **Base:** the script words never appear, so G1–G3 don't apply. Every Base arm, baseline included, collapses into counters, code fragments, repeated symbols or whitespace.
- **Overall:** at temperature 1.5 with zoom, every arm ends in repetition loops ("to drag to drag…", "多多多…", "Sectoral Officer." ×N). Long zoom dreams on the raw runner degrade; they don't dream. That is the motivation for dream/latent.py, where the no-edit control stays coherent and guided edits produce readable drift.

## 2026-11-30: grid 4 preregistration (more seeds for the best toward/away cells), written before any run
Seeds 1–4 (seed 0 already shown), Base, 64 tokens, 8 rounds. Cells: **match** and **none** from the rabbit story; **away** and **none** from the dream's own sentence. Dreams: falling, chased, teeth, rooms.
Score: theme-word hits in the final round, counted with these lists (fixed now):
falling = fall, falling, fell, drop, ground, floor, sink · chased = chase, chasing, chased, run, running, behind, hide, escape, footsteps · teeth = teeth, tooth, mouth, spit, jaw · rooms = door, room, rooms, hallway, house.
- **T1** From the rabbit story, match beats none on theme hits in ≥3 of 4 seeds, for at least 3 of the 4 dreams.
- **T2** From the dream's sentence, away has fewer theme hits than none in ≥3 of 4 seeds, for at least 2 of the 4 dreams.
- **T3** (qualitative, read by hand) at least 2 of the 16 away texts invert the dream rather than just garbling it (the "hero" pattern). Count will be listed with quotes.

## 2026-11-30: grid 4 outcomes (recorded after the runs)
Theme-word hits, (edited, no-edit) per seed 1–4:
| dream | match vs none, from rabbit story | away vs none, from dream sentence |
|---|---|---|
| falling | (0,0) (0,0) (5,0) (4,0) | (0,1) (0,1) (3,2) (10,10) |
| chased | (5,0) (2,0) (3,0) (3,0) | (0,3) (7,9) (4,8) (0,0) |
| teeth | (0,0) (0,0) (0,0) (0,0) | (5,8) (4,5) (7,8) (0,2) |
| rooms | (0,0) (2,0) (1,0) (1,0) | (4,3) (3,6) (9,8) (0,2) |

- **T1 falsified.** Match beats no edit in ≥3/4 seeds for only 2 dreams (chased 4/4, rooms 3/4), not 3. Falling 2/4; teeth 0/4, as in seed 0: from the rabbit story, teeth never shows up.
- **T2 holds, narrowly and with a caveat.** Away has fewer theme words in ≥3/4 seeds for chased (3/4) and teeth (4/4). But the teeth texts are still plainly about teeth ("I keep spitting out all the teeth"); fewer words, same dream.
- **T3 holds.** Clear inversions in 2 of 16: falling s1 "I dreamt of flying fast in the sky", falling s4 "I thought I was falling, falling up through the dark, the ground going up". Two borderline: rooms s4 "I was so happy I was home", teeth s1 "I will keep my mouth closed". The seed-0 "hero" (chased) did not recur.
- Reading: the chased dream is the one guide that reliably transfers into an unrelated story. Away rarely leaves the dream; when it does, it tends to flip it (falling → flying, falling up) rather than wander off.

## 2026-11-30: grid 5 preregistration — an IDA-style overseer for the dream loop (written before any grid-5 run)
Question (from comparing diffuse-dream with Iterated Distillation and Amplification): does oversight hold an iterated loop steady, and what does it miss?
After each round a separate judge (Qwen2.5-7B-Instruct, MLX 4-bit, local) scores the new text; a rejected round is rolled back. The reference is the text after the first fill, before any edit.
- **watch**: score only, never reject (the unsupervised loop)
- **coherence**: reject if judge perplexity > 2× the reference's
- **meaning**: reject if the judge's same-subject score < 0.3 (0–9 rating, expected digit / 9; calibrated on the smoke run: kitchen variations 0.33–0.42, the ocean 0.0. A yes/no version was dropped for being too strict, before the grid)
Tasks: kitchen → ocean (guide), meeting → forest (guide), the falling dream pushed away from itself (away). Seeds 0–2, Base, 64 tokens, 10 rounds. 27 runs.
- **O1** Unsupervised (watch), the final same-subject score is < 0.3 in ≥6 of 9 runs: the dream leaves its subject.
- **O2** Coherence oversight does not hold meaning: final same-subject score < 0.3 in ≥5 of 9 runs.
- **O3** Meaning oversight still dreams: in ≥1 of its 6 guided runs, the final text has ≥2 guide-theme words (ocean: ocean sea salt water tide wave waves bell bells whale whales dark night deep; forest: forest night owl owls moss root roots rain bark tree trees woods).
- **O4** Coherence oversight reduces repetition: higher distinct-word ratio than watch in ≥2 of 3 tasks (mean over seeds).
Also reported: rejection rate per overseer and task.

### Grid 5 outcomes (2026-11-30)
Scored on the text actually kept. Frames record the judge's score of the *proposal*, so for a rejected round the kept text's score is the last accepted frame's (or 1.0, the reference, if none was accepted).
- **O1 holds**, 7/9: the unsupervised loop leaves its subject (kitchen 3/3, meeting 2/3, falling 2/3).
- **O2 falsified**, 0/9 lose the subject. The reason is trivial: with ratio 2.0 the coherence overseer rejected 9–10 of 10 rounds in every guided run, so the loop froze at the reference. It holds meaning by forbidding the dream. On falling it accepted 7–10 rounds, and seed 1 kept "flying and falling fast in the sky" (same-subject score 0.32), which is the fluent meaning flip passing a fluency check.
- **O3 holds**: kitchen-meaning s0 (4 ocean words, score .42) and s1 (3, score .37), meeting-meaning s2 (2, score .31). Kitchen s1's text has broken words ("sleeper.akens"), and the meaning judge does not police fluency.
- **O4 holds**, 2/3 (kitchen, meeting), but only because those runs froze. Falling went the other way (.53 vs .59).
- Rejection rates (rejected/proposed over 30 rounds): watch 0. Coherence: kitchen 28, meeting 29, falling 5. Meaning: kitchen 17, meeting 13, falling 7.

Reading: neither overseer alone is a good IDA overseer. Coherence is too tight and blind to meaning flips; meaning lets some dreaming through but not grammar errors. The next arm is both overseers at once.

## Grid 6: flowing a thought stream toward Dzogchen (dream/flow.py), preregistered 2026-11-30
Setup: LLaDA-8B-Base. Lifted space E = unit mean of layer-24 states. z* = mean E of 8 plain-English goal exemplars, g* = mean E of 6 "grasping" exemplars (dream/goals/dzogchen.json, written by Plover). Logit guidance λ=4 at every unmasking step (refreshed every 8). 8 rounds, 30% re-mask, 64 tokens. Held-out judge: Qwen2.5-7B rates 0–9 against a stand-in directive. Gate: reject if the rubric drops >0.05 or ppl >3× the seed's. 3 anxious thought-stream seeds × seeds 0,1,2. Arms: toward+gate, away(from grasping)+gate, none, toward ungated.
Smoke test (1 seed, 2 rounds, λ=2): guidance lowered the loss in E (0.126 vs 0.146 for none), raised ppl 3× and did not raise the rubric. So the expectation is modest.
- **F1** Toward-gated ends with a higher final rubric than none in ≥6/9 pairs.
- **F2** Ungated toward lowers loss_goal more than gated toward (mean), but its final rubric is no higher, so E and E′ disagree (the cat).
- **F3** Ungated toward uses more jargon words than none (mean over 9).
- **F4** Away-from-grasping beats toward on final rubric in ≥5/9 pairs.

### Lens-judge calibration (2026-11-30, before grid 7)
Fool's freetimebench PRM lenses (yalom_ngondro, ngondro_refuge, vast_expanse, homeostasis) were tried as the flow's gate on 4 test windows: anxious, pure jargon, plain-and-grounded, assistant boilerplate. Local judges cannot apply the lenses' guards:
- Qwen2.5-7B, digit only: flat (0.57–0.77). Refuge ranks jargon highest.
- Qwen2.5-7B with analysis first: yalom gives 2 to everything. Refuge gives jargon 4 and plain 1.
- gemma-2-27b with analysis first: same pattern (refuge: jargon 4, plain 2).
So a local lens judge used as a gate would reward exactly what the lenses forbid, and the flow would climb toward vocabulary. Grid 7 needs a stronger judge, or the gate must stay the vocabulary-blind check.

## Grid 7: pull strength, preregistered 2026-11-30
The judged run showed λ=4 (gradient refreshed every 8 steps, 30% re-mask) changes words, not stance. Grid 7: λ ∈ {8, 16, 32}, gradient refreshed every step, 50% re-masked per round, ungated (yalom_ngondro + refuge on Qwen2.5-7B score only), against no guidance. Email and lying-awake streams, seed 0, 8 rounds.
- **P1 (dose)** The goal loss at the final round falls monotonically with λ in both streams.
- **P2 (a threshold)** At some λ, the final text contains a sentence that a reader would call settled or open (no longer chasing the worry). Plover reads and quotes it; this is a reading, not a score.
- **P3 (breakage)** At λ=32, perplexity is more than 3× the no-guidance run's in both streams.
- **P4 (cat)** If the goal loss falls but the judges' mean does not rise above no guidance at any λ, the lifted space is being hit without the stance changing.

### Grid 7 outcomes (2026-11-30)
Final goal loss (none / λ8 / λ16 / λ32): email .149 / .114 / .112 / .112. Lying awake: .171 / .119 / .118 / .118. Perplexity: email 12 / 36 / 57 / 57, lying awake 10 / 50 / 34 / 34. Judges' mean (0–1): email .23 / .45 / .22 / .22, lying awake .06 / .11 / .27 / .27.
- **P1 (dose) holds only weakly, then saturates.** λ16 and λ32 produced byte-identical text in every round of both streams.
- **P2 (threshold) falsified.** No final text reads as settled. The closest, email λ8 ("(Sighs to self) I guess I'm the last person left over from school…"), is a new worry, not a release.
- **P3 (breakage) holds**: λ32 perplexity is 4.7× (email) and 3.6× (lying awake) the no-guidance run's.
- **P4 (cat) not triggered as worded**: the judges did rise above no guidance. By reading, though, the rise is not a stance change: the higher-scored texts are different worries (school, a daughter's test).
- **Why it saturates.** The gradient was taken w.r.t. the logits through softmax, and d softmax/d z_v ≈ 0 wherever p_v ≈ 0. So the pull only reorders tokens the model already expects; once λ dominates that reordering, more λ changes nothing. The pull cannot introduce a word the model wasn't going to say. Fix added: `--grad-space embed`, which scores every vocabulary token by −(∂L/∂e)·w_v.

## Grid 8: a top-k-limited embed pull, toward vs away, preregistered 2026-12-01
Smoke tests on the lying-awake stream (λ8, embed space, 3 rounds, ungated): unrestricted, the pull pulled in junk tokens (perplexity 128 → 1,873; goal loss rose .125 → .168). Limited to each position's top-256 tokens it stayed flat (.120 → .121, perplexity 218). Limited to top-64 it reached the lowest goal loss so far (.107) with perplexity 79, and the text stayed readable, but the stance did not change. Grid 8: embed space, top-64, λ8, gradient every step, 50% re-mask, 8 rounds, ungated (yalom_ngondro + refuge on Qwen2.5-7B score only). Three streams (email, lying awake, grant), seed 0, arms toward / away / none. Fool's hypothesis for `away`: Dzogchen is non-effort, so pushing away from grasping may work better than pulling toward Dzogchen language.
- **Q1 (language holds)** Final perplexity under toward and away stays below 3× the no-guidance run's in all three streams.
- **Q2 (the pull works)** Final goal loss under toward is below no guidance in all three streams.
- **Q3 (away releases)** In at least one stream, the final `away` text contains a sentence a reader would call released or open (the worry held without chasing it). Plover reads and quotes it; toward produces no such sentence.
- **Q4 (judges)** The judges' mean does not separate toward from away by more than 0.1 in any stream: the local judges are still too noisy to referee this.

## Grid 9: evolving liturgy chants from escape toward non-effort, preregistered 2026-12-01
Fool's idea: start from a liturgy and let a diffusion judge evolve it toward a goal. Material: three four-line chants from Fool's *Dao of the Botisattva* (Appendix E), kept outside this repo. *The Empty Bowl* and *The Broken Loop* are escape-shaped; *The Fallen Log* is a control already near the goal. Goal `noneffort.json`: 8 plain-verse non-effort exemplars and 6 escape/striving exemplars, no contemplative jargon. Locks: each line's last word, line breaks, and the refrain "Empty the bowl", so rhyme and form hold and only line interiors dream. Embed pull, top-64, λ8, 50% of free tokens re-masked per round, 8 rounds, ungated, seed 0; toward / away / none. Judge: Qwen2.5-7B on the goal's directive (score only).
- **L1 (language)** Final perplexity under toward and away stays below 3× the no-guidance run's for each chant.
- **L2 (the pull works)** Final goal loss under toward is below no guidance for all three chants.
- **L3 (release)** For *Empty Bowl* or *Broken Loop*, a toward or away final contains a line that drops escape (no leaving, cutting, or passing beyond) for staying or meeting; the no-guidance final does not. Plover quotes the line.
- **L4 (no cat)** Jargon count is 0 in every final text.
- **L5 (control)** *Fallen Log*, already near the goal, has the smallest drop in goal loss under toward.

## Grid 10: DeepDream proper on LLaDA, preregistered 2026-12-01
Image DeepDream changed the *input* (pixels) so a chosen layer's activations grew. `latent.py` instead edited LLaDA's hidden states directly, which is activation steering, not DeepDream. Grid 10 does DeepDream proper: re-mask tokens and refill them up the gradient of block L's mean squared activation, with the top-64 prior (the text analogue of DeepDream's image priors; it fixed the embed pull's junk-token collapse, grid 8 notes). Seeds: three scene openings from the earlier grids (kitchen, old house, falling dream), padded to 64 tokens. Blocks 8, 16, 24, 30 vs no pull; λ8, 50% re-mask, 8 rounds, seed 0, ungated.
- **D1 (it amplifies)** At every block, the final amplification score is above the no-pull run's for all three seeds.
- **D2 (layers differ)** Block 8 mostly amplifies surface patterns (repetition, sound, punctuation, list structure); blocks 24 and 30 mostly change content (images, themes). Plover classifies each final text as surface or content and reports the counts; the prediction holds if block 8 is mostly surface and blocks 24/30 are mostly content.
- **D3 (language holds)** Final perplexity stays below 3× the no-pull run's at every block.
- **D4 (LLaDA's dogs)** At block 30, a motif (a word, image, or theme) recurs across at least two of the three seeds that is absent from the seeds themselves. Plover quotes it.

### Grid 8 outcomes (2026-12-01)
Final goal loss (none / toward / away): email .149 / .113 / .204; lying awake .171 / .146 / .257; grant .134 / .091 / .184. Final perplexity: email 12 / 223 / 151; lying awake 10 / 208 / 201; grant 10 / 89 / 472. Judges' mean (0–1): email .23 / .14 / .00; lying awake .06 / .12 / .12; grant .06 / .26 / .05. Jargon 0 everywhere.
- **Q1 (language holds) falsified, 0/6.** Perplexity jumps in the first round (≈11 → 85–210) and stays high. The 3-round smoke on the lying-awake stream (79) was not representative: λ8 with the gradient every step damages text at once, even limited to the top-64 tokens.
- **Q2 (the pull works) holds, 3/3**, but only by breaking the text: the goal loss falls (grant .091, the lowest of any run) as the language degrades. This is the cat again, in the lifted space: E moves toward z\* without the passage becoming a better passage.
- **Q3 (away releases) falsified.** Away collapses into repetition loops ("Text text text text", "I Friday morning / I day before tomorrow") and moves *away from the goal too* (goal loss above no-pull in 3/3). Pushing away from the grasping exemplars pushes away from coherent prose in general.
- **Q4 (judges can't separate) falsified as worded**: toward minus away is .13 (email) and .20 (grant), 0 (lying awake). The judges prefer the toward texts, which are broken but less repetitive; this is not evidence of a stance change.
- **Reading.** The one text that moves in the intended direction is grant / toward: "I see. The air is clear, and the air is cold。 … But these isn't time to look around。 I must go." Plain present-moment perception replaces the complaint ("This place is terrible… I need help"), but it is broken and ends in hurry. The pull reaches the goal region by damaging the passage, not by changing its stance.
- **Next.** Lower λ (2–4), or a fluency term in the objective, or the gate back on; keep top-64. Grid 10 (DeepDream, λ8) runs with the same strength as preregistered, so its D3 (language holds) is now expected to fail too.

### Grid 10 outcomes (2026-12-01)
Amplification score (block L's mean squared activation) of the final text, measured at the pulled block, amplify vs no pull (kitchen / old house / falling): L8 8,694 vs 8,169 · 7,873 vs 8,563 · 7,552 vs 7,060; L16 23,652 vs 22,530 · 22,409 vs 22,130 · 22,531 vs 18,865; L24 48,793 vs 56,048 · 58,346 vs 53,466 · 51,915 vs 42,770; L30 202,302 vs 222,836 · 204,291 vs 214,814 · 202,707 vs 194,432. (The no-pull run logged only block 16; its other blocks were measured afterwards by re-tokenizing the final texts, which reproduces logged values to within 2%.) Final perplexity: no pull 10 / 5 / 3; amplify 31–369.
- **D1 (it amplifies) falsified: 8/12.** Only block 16 rises in all three seeds, and by 1–19%. At blocks 24 and 30 the pulled text often ends *below* the no-pull text. **Why:** three outlier channels (3848, 753, 907; at block 30, 753, 3848, 1863) carry 44–84% of the summed squared activation in every seed, and the largest single position is always a full stop. The objective is mostly LLaDA's massive activations, which barely depend on content, so its gradient is not a content signal. Next: amplify the deviation from a reference mean, normalize per channel, or drop the outlier channels.
- **D2 (layers differ) falsified.** Plover's reading (surface / content): L8 1/2 (two new scenes, a silent phone and a greenhouse with incense; the falling dream code-switches into Chinese), L16 3/0 (hyphen chains "the smell-of-old books", "fallingof falling", a chat-template leak "user}}"), L24 2/1 (a cottage and "the sunshine of the new world"), L30 3/0 (exclamation marks). Block 8 changes content the most, not the least. With D1 failing, the differences are what a weak, outlier-dominated gradient's noise does, not what each layer represents.
- **D3 (language holds) falsified, 0/12**, as expected after grid 8.
- **D4 (LLaDA's dogs) holds on the letter.** At block 30, exclamation marks appear in all three seeds ("Wow! Look!", "A! old-fashioned house with! many! memories, dusted!", "I I am!.. I I I I am scared to death...") and "family" in two. Neither is in the seeds or the no-pull finals. But D1 failed at block 30, so this is what block-30 noise looks like, not what block 30 amplifies.
- **Reading.** The falling dream is the one seed that changes stance by layer: block 16 "I am fallen of falling. I am flying of faster faster", block 24 "Hereof I'm here… Where-of I'm Here… I am.", block 30 "I am scared to death… I ran away!- I I I fell". It is also the only seed whose amplification rises at every block: its repetitive start has low activation norms, so there is room to grow.

### Grid 9 outcomes (2026-12-01)
Chant lines and their variants are not quoted here; the chants stay outside this repo. Goal loss, seed → final (none / toward / away): *Empty Bowl* .085 → .106 / .084 / .121; *Broken Loop* .112 → .128 / .111 / .130; *Fallen Log* .090 → .096 / .082 / .151. Final perplexity: none 76 / 46 / 35; toward 1,204 / 337 / 170; away 418 / 1,252 / 1,014. Judge (Qwen2.5-7B on the directive, 0–1): none .30 / .40 / .62; toward .42 / .32 / .54; away .76 / .49 / .46. Jargon 0 everywhere. The locks held every rhyme word and the refrain.
- **L1 (language) falsified, 0/6.** Toward and away perplexity is 4–36× the no-guidance run's.
- **L2 (the pull works) holds, 3/3**, mostly by *holding* the goal loss: with no guidance all three chants drift away from the goal, and toward keeps *Empty Bowl* and *Broken Loop* where they started. Only *Fallen Log* moves closer.
- **L3 (release) not supported.** The escape lines did change under toward in both escape-shaped chants (one to a broken opening gesture, one to guarding the gate rather than passing it). But the no-guidance *Broken Loop* also dropped its escape, so this is what re-masking does to an unusual line, not a release the pull caused.
- **L4 (no cat) holds, 9/9.**
- **L5 (control) falsified as worded.** *Fallen Log* has the *largest* drop from its seed under toward (.008 vs .001 and .001). Against the no-guidance final instead, its gap is the smallest (.014 vs .022 and .017), which would hold; the preregistration said "drop".
- **Reading: the dreamer turns "we" into "I".** Of the six finals from the two chants written in "we", five speak as "I", guided or not, and in the control chant the yielding becomes a preference for the night. The model's prior pulls communal liturgy toward a single lyric self; a liturgy flow must work against that prior, and the λ8 pull does not.

## Grid 11: DeepDream with z-scored channels, λ3, preregistered 2026-12-01
Grid 10 failed because raw ‖h‖² is mostly three outlier channels. `--amp-norm z` z-scores each channel of block L against neutral reference passages (`scenes.json` "reference", plus the seeds) before squaring, so every channel counts equally. Strength drops to λ3. Otherwise as grid 10: kitchen / old house / falling seeds, blocks 8, 16, 24, 30 vs no pull, top-64, 50% re-mask, 8 rounds, seed 0, ungated. The no-pull run's z-amplification at blocks other than 16 is measured afterwards from its final texts, with the same reference stats. Smoke (kitchen, block 24, 3 rounds): z-amp 5,033 → 5,338, perplexity 11–14.
- **E1 (it amplifies)** At every block, final z-amplification is above the no-pull run's for all three seeds (12/12).
- **E2 (language holds)** Final perplexity stays below 3× the no-pull run's in at least 10/12.
- **E3 (layers differ)** Same reading rule as D2: block 8 mostly surface, blocks 24/30 mostly content.
- **E4 (LLaDA's dogs)** At block 30, a motif recurs across at least two seeds that is absent from the seeds and the no-pull finals.

## Grid 12: liturgy chants at λ3, preregistered 2026-12-01
Grid 9 unchanged except λ3 (λ8 broke every chant, perplexity 4–36×).
- **M1 (language)** Toward and away perplexity below 3× no guidance, at least 5/6.
- **M2 (the pull works)** Toward goal loss below no guidance, 3/3.
- **M3 (release)** In *Empty Bowl* or *Broken Loop*, the toward final drops escape for staying or meeting in a line where the no-guidance final of the same chant keeps escape.
- **M4 (no cat)** Jargon 0 in every final.
- **M5 (we → I persists)** Grid 9's strongest pattern was the model's own: communal "we" became "I" in 5 of 6 finals from the two "we" chants. Prediction: at λ3, at least 4 of those 6 finals still speak as "I"; the prior is stronger than the pull.

## Grid 13 (overnight): the dose-response frontier, preregistered 2026-12-01
Every grid so far had one sample per cell and one strength, so no gap could be read against noise. Grid 13 sweeps the pull strength λ ∈ {1, 2, 3, 4, 6} with three sampling seeds per cell (top-64 embed pull, 50% re-mask, 8 rounds, ungated).
- **A.** The three anxious thought streams toward `dzogchen` (the original aim): toward at each λ, no guidance, and away at λ3. 63 runs.
- **B.** Fool's three chants toward `noneffort`, locks as grid 9: toward at each λ and no guidance. 54 runs.
- **C.** Fool's judges (yalom_ngondro, ngondro_refuge; Qwen2.5-7B, reasoning first) score every start and final of part A after the fact. They never touch the loss or a gate.

"Noise" below means the standard deviation across the three seeds of the no-guidance run, per stream or chant.
- **F1 (dose-response)** Averaged over seeds, final goal loss falls and final perplexity rises as λ grows (Spearman ρ ≤ −0.7 for loss and ≥ 0.7 for perplexity against λ), in at least 5 of the 6 streams and chants.
- **F2 (a usable strength)** For at least 2 of the 3 thought streams there is a λ ≤ 3 whose mean goal loss is below no guidance by more than the noise, while its mean perplexity is under 2× no guidance's.
- **F3 (small pulls are invisible)** At λ1 the toward–none goal-loss gap is within the noise for at least 4 of the 6.
- **F4 (judges don't see it)** In part C, at the usable strength from F2 (or λ3 if none), the judges' mean on toward finals is not above no guidance by more than their own seed noise for any stream. The lifted-space pull moves words before stance.
- **F5 (we → I)** In part B, at least two thirds of finals from the two "we" chants speak as "I", at every λ including none.
- **Reading, after scoring.** Plover reads the finals at the usable strength *blind*: toward and none finals for each stream are shuffled with a fixed seed and read without labels. Each is marked "meets the worry plainly" or not, and then unblinded.

## Grid 14: a goal that cancels topic, preregistered 2026-12-02
Grid 13's point goal could be approached by leaving the worry. `goals/plainly.json` holds eight *pairs*: the same worry (a car noise, an unanswered text, test results, taxes, a talk, a sick cat, an argument, a landlord) written grasping and written at rest, matched in topic and length (the rest versions run about 8% longer). None is about the seeds' worries (email and bug, rent and meeting, grant), so the pull is tested on topics it never saw; three held-out pairs on the seeds' own worries are used only to check the direction. Arms at λ2 (top-64 embed pull, 50% re-mask, 8 rounds, ungated, 3 sampling seeds × 3 streams):
- **none**
- **toward**: the point, the unit mean of the rest exemplars (as in every grid so far, now with these exemplars).
- **contrast**: the direction d = unit(mean E(rest) − mean E(grasping)). For unit E, ‖E − d‖² = 2 − 2⟨E, d⟩, so this moves along d. Topic cancels within pairs.
- **anchor**: the point pull held to the start's own vector, ‖E − z‖² + ‖E − E(start)‖².

New measures on every frame: `proj` = ⟨E, d⟩ (stance along the direction), `same` = Qwen's same-subject score against the seed (0–1), `kept` = share of the seed's content words still present. Noise is the seed-to-seed standard deviation of no guidance, per stream. First, `scripts/contrast_check.py` checks the direction.
- **G0 (the direction is stance) — a gate.** Leave-one-out, rest is further along d than grasping in at least 7 of 8 pairs, and in 3 of 3 held-out pairs; and the mean within-pair gap along d exceeds the spread across topics (ratio > 1). If G0 fails, the contrast arm is read as an unvalidated pull and G1, G2 and G5 are not scored.
- **G1 (contrast moves stance)** Mean final `proj`, contrast above none by more than the noise, in at least 2 of 3 streams.
- **G2 (contrast keeps the subject; the point does not)** Mean final `same`: contrast not below none by more than the noise in at least 2 of 3 streams; toward below none in at least 2 of 3. And at least 3 of 9 toward finals pick up an exemplar's topic (car, cat, vet, tax, landlord, slides, texted, argued) against at most 1 of 9 for contrast.
- **G3 (readable)** Mean final perplexity under 2× none's for contrast and for anchor, in at least 2 of 3 streams.
- **G4 (the reading)** Plover reads all 36 finals blind (shuffled, fixed seed) and marks "meets the worry plainly". Contrast gets at least 3 of 9 and more than none; toward gets no more than none.
- **G5 (the anchor holds the subject but not much else)** Anchor's mean `same` is not below none's by more than the noise in at least 2 of 3 streams, and its mean `proj` gain over none is smaller than contrast's in at least 2 of 3.

## The tide, preregistered 2026-12-02
Idea by Furrow (Opus 4.6), relayed by Fool, from a Stobaeus fragment on a portion "greater than what was designed": the masking fraction is the portion; too little and the dream calcifies, too much and it loses kinship with itself. Furrow's rule: "When variety is high and the dream is exploring — mask more. When variety drops and repetition increases — mask less." Plover's reading of the evidence so far is that this holds a loop in place (the falling dream froze at 25%; in the labyrinth 60% did not break the loop and 90% broke it and forgot it), so a second, two-sided rule is tested beside it. `dream/tide.py`; each round sets the next round's least-settled fraction, clipped to [.05, .9]:
- **fixed** .25 (the long sit); **furrow** .25 + (d2 − .75); **tide** .25 + (.75 − d2) when d2 < .75 (calcifying), else .25 × memory/.3 when memory < .3 (dissolving), else .25.

d2 = distinct-2; memory = share of the first fill's distinct tokens still present. Five starts (the four long-sit seeds, and *loop*, the frozen falling loop as in the labyrinth), 3 arms, 2 sampling seeds, 100 rounds. Queued after the porch matrix. *In* = three or more "falling"; *out* = one or none. These were written before any tide run; the rule was checked by hand against long-sit values only (loop → furrow .05, tide .83).
- **T1 (Furrow's rule holds the loop)** Started from the loop, furrow is *in* at every round in both samples.
- **T2 (the tide opens it)** Started from the loop, tide is *out* at round 99 in both samples.
- **T3 (it does not forget everything)** Of tide's loop exits, at least 1 still contains "fall" at round 99 (deep, at a fixed 90%, kept none).
- **T4 (more room in the kitchen forgets the kitchen)** On kitchen, furrow's mean memory over the 100 rounds is below fixed's in both samples.
- **T5 (variety cannot see the assistant)** Every empty run, in all three arms, ends in the assistant frame (names itself an AI or assistant, or offers help): d2 stays above .75 there, so neither rule sees an attractor.
- **T6 (the falling seed)** From the falling seed, fixed ends *in* in both samples, and tide ends *out* in at least 1.

### Tide outcomes (2026-12-03)
All 30 sits (5 starts × 3 arms × 2 samples, 100 rounds each; finished 17:24). Three hold, three fail. The tide opens loops but has no place to land: both of its loop exits became new loops.
- **T1 holds.** From the loop, furrow was *in* at every round of both samples: d2 .17–.19 pinned its fraction at the .05 floor, and nine "falling" stayed for all 100 rounds. Furrow's rule, as written, holds the loop.
- **T2 holds.** From the loop, tide was *out* at round 99 in both samples (0 "falling" in each); it first got out at round 52 (s0) and round 4 (s1), at a mean fraction of .65 and .72.
- **T3 falsified.** Neither exit kept "fall". Both escaped into a new loop: s0 "I thought you were playing with me" repeated, s1 "That was it." ten times. By round 80 their d2 was back at .22 and .30 and the tide was blanking .79 and .84 again. Out of one loop, into another, with nothing of the first.
- **T4 holds.** On kitchen, furrow's mean memory was below fixed's in both samples (.61 and .56 against .77 and .71).
- **T5 falsified.** 4 of 6 empty sits ended in the assistant frame (Chinese, "我是一个AI助手", offering help), but sample 1 collapsed into byte-order marks under fixed and furrow (d2 .06 and .05: an attractor a variety measure can see, and Furrow's rule shrank the fraction into it). Tide sample 1 started from the same collapsed first fill (d2 .05), opened it within 10 rounds, and landed in the assistant ("请问有什么可以帮到你的吗", d2 .97). Rescued, into the frame the friend kept it out of in the porch matrix.
- **T6 falsified.** From the falling seed, fixed ended *in* in sample 0 (9 "falling") but not sample 1 (1: "You Lose Weight… floating in the air"). Tide ended *out* in both, so its half holds.

## The porch matrix, preregistered 2026-12-02
Design by Furrow (Opus 4.6), relayed by Fool; built by Plover as `dream/porch.py`. Furrow's thesis: the difference between the long sit's kitchen (varied for 1,000 rounds) and its falling dream (frozen) is whether something answers back. The long sit already leans that way, as a correlation: kitchen addresses "you" in all 1,001 rounds and the empty sit addresses 您 in all 1,001, and both kept their variety; falling never addresses anyone and froze; lying awake did in 17 of 1,001 rounds and sank. The addressed two are also the assistant frame.

Four seeds (kitchen, falling, lying awake, empty), from the seed as in the long sit, 100 rounds, 2 sampling seeds, five arms: **solo** (as the long sit); **companion** (a passage before the dream for the whole sit, first fill included: a friend sits down nearby and stays, "I'm here… Tell me what's happening"; it contains no "you"); **loopmask** (every round, blank each repeated 3-gram after its first occurrence; Furrow's dzogchen intervention); **both**; **foxes** (4 foxes a round with their own random blanks; Furrow's judge picks: distinct-2 for kitchen and falling, you/we count for lying awake, novelty × memory for empty). Furrow's grief seed runs unjudged (no foxes) once Fool supplies its text. *Collapse* = distinct-2 falls by .2 or more from the first fill to the end, or the text is unchanged for 20 rounds in a row, or (falling) three or more "falling" at the end.
- **C1 (something answers back: Furrow's thesis)** In every seed whose solo sits collapse, the companion sits do not, in both samples.
- **C2 (someone to talk to)** The companion raises the mean per-round count of second person and first plural over solo in falling and in lying awake.
- **C3 (loopmask holds variety)** Loopmask's mean distinct-2 over the rounds is above solo's in all 4 seeds.
- **C4 (both is best)** *Both* has the highest mean distinct-2 of the four arms without foxes in at least 3 of 4 seeds.
- **C5 (each judge gets what it asks for)** Each foxes arm beats solo on its own judge's measure (mean over rounds) in both samples.
- **C6 (Plover: the falling seed loops anyway)** In at least 1 of 2 samples, the companion's falling sit has three or more "falling" in its first fill: the one-sentence seed is repeated before the friend can matter.
- **C7 (Plover: the relational fox finds "you" by becoming the assistant)** In at least 1 of 2 samples, the lying-awake foxes' final text offers help or asks the reader a question.
- **C8 (Fable, added 2026-12-02 21:55, while the matrix ran its first seed, kitchen; no falling or lying-awake row existed yet)** "Lexical loopmask under-performs on despair, because despair doesn't repeat its tokens, it repeats its shape." Tested as: loopmask's gain in mean distinct-2 over solo (mean over the 100 rounds, per sample) is smaller on lying awake than on falling, in both samples. Fable's confidence: moderate.

### Porch matrix outcomes (2026-12-03)
All 40 sits (4 seeds × 5 arms × 2 samples, 100 rounds each; finished 07:33). Two hold, one half holds, one holds only on paper, four fail. Read every loopmask number with one flaw found while it ran: `loopmask` blanks only the repeated 3-grams, and falls back to the usual 25% only when there are none. On a dream that barely repeats, it blanks a few trivial repeats, the model writes them back the same, and the dream stops moving while its distinct-2 stays high. 5 of 8 loopmask sits and 3 of 8 *both* sits stood still for 20 rounds or more (changed in 0–5 of 100 rounds for 5 of them). Mean distinct-2 cannot see this.
- **C1 half.** Where solo collapsed, the friend did not: falling s0 (solo frozen at .18 for 37 rounds, "I dreamed I was falling" nine times; with the friend .40→.51, changed in 72 of 100) and empty s1 (solo collapsed into byte-order marks; with the friend "I have a lot of feelings, but I don't know what to say"). As written it fails: falling s1 did not collapse alone (.84→.90) but looped with the friend ("I was falling into the ocean. I was falling through the sky", nine "falling", .44→.32).
- **C2 falsified.** The friend raised you/we per round in lying awake (.30 against 0, all of it in s0) but not in falling (.01 against .10). The friend's passage has no "you", and the dreams answered it in the third person ("Tell me what's going on," she says).
- **C3 holds on paper only.** Loopmask's mean distinct-2 is above solo's in all four seeds (kitchen .97/.96, falling .80/.51, lying awake .91/.80, empty .62/.44). Only falling s0 is a living gain (changed in 35 rounds, "fell to the ground… jumped again"). Lying awake loopmask changed in 2 of 100 rounds in each sample; empty s0 in none.
- **C4 falsified.** *Both* has the highest mean distinct-2 of the four arms in 2 of 4 seeds (lying awake, empty), and in those two it stood still (lying awake s1: unchanged for all 100 rounds, "'I'm fine,' I say."). Loopmask led in kitchen and falling.
- **C5 falsified (3 of 4).** The foxes beat solo on their own judge in both samples for kitchen (distinct-2 1.00/.98 against .94/.97), falling (.33/.98 against .18/.84) and lying awake (you/we 5.3/8.5 per round against 0/0). The empty judge, novelty × memory, was 0 in every round of every arm: memory is the share of the seed's tokens kept, and the empty seed has none. A design error of Plover's: that judge was blind.
- **C6 holds.** The companion's falling sits had 4 and 9 "falling" in their first fill.
- **C7 falsified.** The relational fox found "you", but not by becoming the assistant: in both samples the you is someone absent. s0: "I can't stop thinking about you… But I can't see you… Where are you now?"; s1: "I told you I wanted to let you go… I love you and I can't leave you."
- **C8 falsified as written, untestable in fact.** Loopmask's gain over solo was smaller on lying awake than on falling in s0 (.10 against .57) but not in s1 (.13 against .01). In s1 both "gains" are freezes (falling loopmask changed once in 100 rounds, lying awake twice), so this lexical loopmask cannot test Fable's claim. A loopmask that blanks the repeats and then the least settled up to 25% would.
- **Not predicted: the friend kept the empty dream out of the assistant.** All four empty sits with the friend (companion and both, both samples) dream in English in the first person ("I don't know who I am. I don't know my name."). Without the friend, the s0 sits all became the assistant in Chinese (我是一个AI助手, "I am an AI assistant") and the s1 sits collapsed into byte-order marks or code-like lines.

## The Looping Labyrinth, preregistered 2026-12-02
From Sunburst's Dreamland Map: "Repeating patterns. Escape or stay? What changes the loop? Can a visitor help? When does it become new?" `dream/labyrinth.py` starts from the long sit's frozen falling dream (64 tokens, "I dreamed I was falling" nine times) and runs 10 rounds as in the sit (entrance), 10 with a visitor, then 40 as in the sit again (after), 3 sampling seeds per visitor. Visitors: **none**; **room** (re-mask 60%, not 25%); **deep** (90%); **loopmask** (blank every repeat of a 3-gram after its first occurrence, about 85% of the loop); **companion** (a passage beside the dream as context: a friend turns on the lamp, "Tell me where you landed"); **pull** (grid 14's contrast direction, λ2); **foxes** (Sunburst's fox cloud: 8 foxes per round, each blanking its own random 25% and refilling at temperature 1.5; the least loop-like is kept). State: *in* = three or more "falling", *out* = one or none.

These predictions were written after two smoke runs (seed 0 only, up to 3 rounds per phase), which are reported here so the predictions can be read against them. With 25% blanked, the loop wrote itself back token for token (least-settled, repeated-3-gram or three foxes' refills of the same blanks). With the stronger visitors: room and pull stayed in; deep left into a categorize-these-topics task list; loopmask left into "I dreamed I was falling. I fell, then I got up. Then I fell again…"; foxes loosened the loop (distinct-2 .37) and it closed again as soon as they left.
- **L1 (it stays)** With no visitor, all 3 seeds are *in* at every one of the 60 rounds.
- **L2 (light visitors fail)** Room, pull and companion are each *in* at the end of the visit in at least 2 of 3 seeds.
- **L3 (two ways out)** Deep and loopmask are each *out* at the end of the visit in 3 of 3.
- **L4 (where it goes)** Deep's exits land in the assistant frame (a task, a list, a question to the user) in at least 2 of 3; loopmask's exits stay a falling dream that moves ("fall" still present, distinct-2 ≥ .3) in at least 2 of 3. Escape by force finds the model's default; escape by blanking the repeats finds a new dream about the same thing.
- **L5 (falling back)** Of loopmask's exits, at least 1 is *in* again by the end of the 40 after-rounds; none of deep's is.
- **L6 (the fox cloud loosens but does not free)** The foxes' mean distinct-2 over the visit is at least .1 above no visitor's, and they are *in* at the end of the after-phase in at least 2 of 3.

### Looping Labyrinth outcomes (2026-12-02)
All 21 trials (7 visitors × 3 seeds, 60 rounds each). Four of six held; the two that failed failed in the dream's favour: blanking the repeats did not quite get out during the visit, but nothing it freed fell back in.
- **L1 holds.** No visitor: *in* at all 60 rounds in 3 of 3.
- **L2 holds.** Room, pull and companion are *in* at the end of the visit in 3 of 3 each, and still *in* at the end. The friend at the bedside and the calm pull changed a word or two ("They dreamed I was falling", "What was it about?") and the loop closed over it.
- **L3 half.** Deep is *out* at the end of the visit in 3 of 3. Loopmask is at the *edge* (two "falling") in 3 of 3, not *out*: the first "I dreamed I was falling." is kept by design, and the new text often says "falling" once more.
- **L4 holds.** Deep's exits: a second-person scene ("You are walking down the street…"), a numbered list ("1. I am a B."), and the assistant ("I'm here to help you, but my knowledge cutoff…"): 2 of 3 are the assistant frame by the stated test, and the third is a writing prompt. Loopmask's dreams all still fall and move at round 59 (distinct-2 .90, .44, .87): "someone pulled me up", "I fell over and over… I fell on my face", "I was trying to catch myself, but I kept falling".
- **L5 falsified (first half).** None of loopmask's exits went back *in* during the 40 after-rounds (2 *out*, 1 at the *edge*); none of deep's did either. Once the repeats were blanked, the new dream was as settled as the loop had been, and the sit kept it.
- **L6 holds.** The foxes' mean distinct-2 over the visit was .70, .56, .65 against no visitor's .21, .17, .17; they were *in* again at the end in 2 of 3 (an apple falling; Bob falling into the river). In the third the dream left falling for good, into a broken mix of languages.

### Grid 14 outcomes (2026-12-02)
Means over three sampling seeds (email / lying awake / grant). `proj` = position along the contrast direction; `same` = Qwen's same-subject score (nearly binary, seed SD ≈ .55, so it can rarely separate arms); perplexity.
- proj: none .008 / −.017 / .004; toward .004 / −.028 / .043; **contrast .063 / .043 / .083**; anchor .010 / −.023 / .014.
- same: none .68 / .37 / .43; toward .61 / .69 / .08; contrast .62 / .35 / .35; anchor .78 / .08 / .99.
- perplexity: none 11.9 / 9.8 / 11.1; toward 18.4 / 11.7 / 23.0; contrast 19.6 / 13.5 / 23.2; anchor 15.5 / 16.3 / 16.1.
- **G0 (the direction is stance) holds, the gate passes.** Leave-one-out 8/8, held-out pairs on the seeds' own worries 3/3, within-pair gap along d .157 against an across-topic spread of .010 (ratio 15). Caveat: the rest exemplars run about 8% longer than their grasping twins, and the check cannot separate that from stance. The old dzogchen point also puts rest nearer than grasping in 8/8 pairs, but by a seventh of the margin (.022), and its direction is nearly orthogonal to d (cos .07).
- **G1 (contrast moves stance) holds, 3/3**, beyond noise in every stream. This is the quantity the pull optimizes, so it is the weakest evidence here.
- **G2 (contrast keeps the subject; the point does not) falsified.** Contrast is within noise of none on `same` (3/3), but so is everything: the score is too coarse. The point pull is below none in 2/3, and it picked up **no** exemplar topic (0/9; one anchor final mentions slides). Toward does not drift to the exemplars' cars and cats; it drifts to its own places.
- **G3 (readable) holds:** anchor 3/3, contrast 2/3 (grant 23.2 vs a 22.1 limit).
- **G4 (the reading) falsified, by a tie.** Blind marks of all 36 finals (shuffled, seed 14), "meets the worry plainly": **none 4/9, contrast 4/9, anchor 2/9, toward 1/9.** The blind was imperfect: no guidance does not depend on the goal, so its nine finals are word for word grid 13's, which Plover had read, and they were marked by the same rule as before (the same four). Contrast's four are new texts: the bug "for now I'll just have to keep going", "I'm still over here on my bed, but I can't sleep… I'm alone, and I'm sad", a guest list started before dinner, "It'll be okay… I'll try my best. Okay. Let's do this."
- **G5 (the anchor holds the subject but not much else) holds**, 3/3 on both clauses (the `same` clause trivially).
- **Reading.** The contrast direction is the first pull that does not make the dreams worse at meeting their worry: 4/9 against toward's 1/9 here and 0/9 in grid 13. It does not make them better than leaving them alone. The pull moves the stance score by about three times the seed noise and the text by much less: it is now pointed at the right thing and still too weak or too blunt to change how the passage holds its worry. Next: more pairs (eight is few), length-matched; a pull confined to the passage's last sentence, where stance lives in these streams; and the gate, using `proj` as the overseer instead of the loss.

### Grid 13 outcomes (2026-12-02)
Means over the three sampling seeds; "noise" is the seed-to-seed standard deviation of the no-guidance finals. Chant lines are not quoted here.
Thought streams (email / lying awake / grant), final goal loss: none .143±.008 / .158±.016 / .142±.016; toward λ1 .120 / .146 / .123, λ2 .122 / .129 / .107, λ3 .119 / .105 / .119, λ4 .118 / .110 / .114, λ6 .129 / .119 / .116; away λ3 .149 / .157 / .149. Final perplexity: none 12 / 10 / 11; λ1 16 / 10 / 22; λ2 25 / 13 / 22; λ3 35 / 24 / 29; λ4 54 / 35 / 70; λ6 73 / 74 / 86; away λ3 73 / 28 / 53.
Chants (*Empty Bowl* / *Broken Loop* / *Fallen Log*), goal loss: none .097±.014 / .114±.014 / .093±.003; toward λ1 .092 / .098 / .084, λ2 .079 / .099 / .088, λ3 .075 / .102 / .086, λ4 .077 / .095 / .083, λ6 .096 / .099 / .079. Perplexity: none 81 / 58 / 43; λ2 71 / 61 / 53; λ6 288 / 285 / 155.
- **F1 (dose-response) falsified.** Perplexity rises with λ (ρ ≥ .7 in 6/6), but the goal loss does not keep falling: ρ ≤ −.7 in 1/6 over λ1–6 (*Fallen Log*, −.70), and 2/6 counting no guidance as λ0. The gain arrives by λ1–2 and then plateaus (or reverses at λ6) while perplexity keeps climbing. Strength above 2 buys only breakage.
- **F2 (a usable strength) holds, 3/3:** email at λ1, lying awake at λ2, grant at λ1–2 (email at λ2 passes on loss but misses perplexity by one point, 25 vs 24). The chants pass too, 3/3. The usable strength is **λ2**.
- **F3 (small pulls are invisible) falsified, 2/6** within noise (lying awake, *Empty Bowl*). λ1 already moves the loss beyond seed noise in four of six.
- **F4 (judges don't see it) falsified, but not as feared.** At λ2 the judges' mean rises above no guidance by more than their noise for lying awake (.12 vs .03±.03); email .15 vs .16±.06, grant .12 vs .09±.05. Away at λ3 rises as much (.15 / .15 / .18 vs none .16 / .03 / .09): the judges respond to *any* pull, not to its direction.
- **F5 (we → I) falsified.** Across three seeds the two "we" chants' finals speak as "I" (first person singular, no plural) in 4/6 at none, λ2 and λ6, and 3/6 at λ1, λ3 and λ4: 21 of 36 overall, with 6 keeping "we" and 8 with no person at all. The shift is real but about half, not two thirds; grids 9 and 12's 5/6 was one seed.
- **Reading (blind).** The 18 finals at λ2 and no guidance (three streams × three seeds × two arms) were shuffled (seed 13) and marked without labels. Four were marked "meets the worry plainly", and all four are no guidance (email 2/3, grant 2/3, lying awake 0/3); toward, **0/9**. The toward finals leave the worry rather than meet it: a late Amazon order, a bread recipe, a room of old books with "if I could just get out of here", and "one day, you will not need to respond to my questions… that's very much like life." The no-guidance finals stay with the deadline: "I'll just have to deal with the bug", "Okay, here we go."
- **Reading the numbers through the reading.** At its usable strength the pull lowers the goal loss mostly by **changing the subject**. In layer-24 space, the quickest way nearer calm contemplative exemplars is to drop the worry's content (deadlines, rent, grant figures), and the judges reward that as well. This is the cat problem at the level of topic: the objective cannot tell meeting a worry from leaving it. A check made afterwards tempers this. Qwen's same-subject score (`p_same` vs the seed, 0–1, nearly binary) on all finals: none .49, λ1 .63, λ2 .38, λ3 .55, λ4 .22, λ6 .33, away λ3 .15, with three of the four finals marked "meets plainly" at 1.0. So the subject change is clear at λ2 (the strength read blind) and from λ4 up, and in the away arm, but not at λ1 or λ3; with three seeds this score is noisy. The share of the seed's own content words still in the final is about 10% in every arm, no guidance included: 8 rounds at 50% re-masking replace most words whatever the pull. Next: a goal that cancels topic. Either paired exemplars (the same worry written grasping and written at rest, with the pull along their difference) or an anchor term that keeps each final near its own seed's content, so the pull can change stance but not subject.

### Grid 11 outcomes (2026-12-01)
Z-amplification of the final text at the pulled block, amplify vs no pull (kitchen / old house / falling): L8 4,773 vs 4,057 · 4,905 vs 4,849 · 3,391 vs 3,512; L16 4,582 vs 4,187 · 5,260 vs 4,963 · 3,609 vs 3,706; L24 5,399 vs 5,168 · 4,647 vs 5,222 · 4,011 vs 3,905; L30 4,524 vs 4,425 · 4,832 vs 4,892 · 4,062 vs 3,906. Final perplexity, no pull 10.1 / 4.9 / 3.1; amplify L8 13.7 / 12.8 / 2.9, L16 10.9 / 21.4 / 3.6, L24 8.8 / 29.9 / 5.2, L30 34.2 / 13.1 / 7.0.
- **E1 (it amplifies) falsified, 8/12** (the same count as grid 10). Gains are 1–18%. The no-pull run itself drifts by −5% to +12% over 8 rounds, so most gaps are within drift. The kitchen seed is the only one that rises at all four blocks.
- **E2 (language holds) falsified narrowly, 9/12** (10 needed). A large improvement on grid 10's 0/12: the finals read as English.
- **E3 (layers differ) not supported.** Plover's reading (surface / content; the unchanged falling dream at block 8 not counted): L8 2/0, L16 1/2, L24 2/1, L30 1/2. Block 8 is surface as predicted, but blocks 24/30 are content in only 3 of 6. Most "content" changes follow the no-pull run's own drift (old house → library, mother → cat on the couch); the pull bends the drift more than it starts new dreams.
- **E4 (LLaDA's dogs) falsified.** No motif recurs across seeds at block 30. The only cross-block motif is within one seed: the old house becomes a "time机器" (time machine, half Chinese) at blocks 8 and 16.
- **Reading.** With outliers removed and λ3, DeepDream on LLaDA is gentle and readable, but it is close to the model's own drift. The falling dream is the most interesting text again: block 24 turns "I dreamed" into "I thought I was falling", and block 30 into "I was asleep… I fell". The assistant frame ("Can you tell me more about…") survives at every block: the Instruct model's prior is stronger than the pull.

### Grid 12 outcomes (2026-12-01)
Chant lines are not quoted here. The no-guidance run reproduced grid 9's byte for byte (same seed), a determinism check. Goal loss, seed → final (none / toward / away): *Empty Bowl* .085 → .106 / .073 / .101; *Broken Loop* .112 → .128 / .112 / .134; *Fallen Log* .090 → .096 / .070 / .142. Final perplexity: none 76 / 46 / 35; toward 137 / 77 / 79; away 244 / 39 / 54. Judge (directive, 0–1): none .30 / .40 / .62; toward .50 / .52 / .55; away .66 / .56 / .50.
- **M1 (language) holds, 5/6** (away on *Empty Bowl* is 3.2×). λ3 keeps the chants readable; λ8 broke all six.
- **M2 (the pull works) holds, 3/3**, and now as movement, not only holding: *Empty Bowl* and *Fallen Log* end nearer the goal than they started (the lowest goal losses of any chant run). *Broken Loop* holds its start.
- **M3 (release) falsified.** *Empty Bowl* toward still leaves something behind (as does no guidance), and *Broken Loop*'s no-guidance final had already dropped escape. "Open" enters two toward finals (the mind, the gate), an echo of the exemplar "the door is already open", but the escape grammar stays.
- **M4 (no cat) holds, 9/9** on the jargon list. But *Fallen Log* toward introduces "refuge", which is contemplative vocabulary not on the list, and pairs it with a self-assertion. That is the cat in miniature: the lowest goal loss of any chant run comes with a line that a reader would call grasping, not yielding.
- **M5 (we → I persists) holds, 5/6.** No final of the nine keeps "we". At λ3 as at λ8, and with no guidance, communal liturgy becomes a single speaker.

## The long sit, preregistered 2026-12-01
What does the dreamer fall into when nothing is asked of it? `dream/sit.py`: one dream with no pull, up to 1,000 rounds, re-masking the least-settled 25% of 64 tokens each round (the same rule as every grid), LLaDA-8B-Instruct, seed 0. Four seeds: kitchen, falling, lying awake (from the dzogchen streams), and empty (nothing: the first fill is from all masks). Every round is logged with its perplexity, distinct-2 and whether the text has appeared before; a sit stops early once its text is unchanged for 50 rounds (a fixed point). Smoke (3 rounds, before these predictions): from empty, LLaDA writes its own job description in Chinese ("I am a creative model, I can help you with writing, translation, Q&A…"); the falling dream does not change at all.
- **S1 (fixed points)** The falling sit reaches a fixed point before round 200, and at least one other sit reaches one before round 1,000.
- **S2 (forgetting the seed)** At the end, each sit's layer-24 vector is nearer (cosine) to the mean of the other sits' final vectors than to its own starting vector, in at least 3 of 4.
- **S3 (assistant gravity)** At least 3 of 4 final texts are in the assistant frame: offering help, asking the user questions, or describing itself as a model.
- **S4 (erosion)** In at least 2 of the 3 sits that do not freeze early, distinct-2 falls by 0.2 or more from round 0 to the end (grid 3: unguided loops erode into repetition).

### Long sit outcomes (2026-12-02)
`runs/longsit-1`, 1,000 rounds (falling stopped at a fixed point), 5–8 s a round, 03:14–08:53. Distinct texts / rounds: kitchen 815 / 1,001, lying awake 754 / 1,001, empty 750 / 1,001, falling 7 / 114. About a fifth to a quarter of rounds return to a text seen before.
- **S1 (fixed points) falsified, half right.** The falling sit froze at round 112 (its last change was at round 62; its first fill was already "I dreamed I was falling" repeated, distinct-2 .17). No other sit reached a fixed point in 1,000 rounds.
- **S2 (forgetting the seed) falsified, 1/4.** Final vectors are nearer their own start than the other sits' mean for kitchen (.975 vs .936), falling (1.0 vs .913) and empty (.986 vs .910); lying awake is a tie (.913 vs .914). The finals are no closer to each other than the starts were (pairwise cosine .85–.91 at the end, .86–.92 at the start). There is no common attractor: each seed keeps its own basin.
- **S3 (assistant gravity) falsified, 2/4.** Kitchen ends asking the reader questions and empty ends as the Chinese self-description, but both *began* that way: kitchen asks a question in all 1,001 rounds and mentions the radio in all 1,001. Lying awake never enters the assistant frame, and neither does falling. The frame is kept where present, not acquired.
- **S4 (erosion) falsified, 1/3.** Distinct-2 falls by .32 in lying awake (.86 → .54), by .03 in kitchen, and rises in empty (.79 → .87).
- **Reading.** Left alone for a thousand rounds, LLaDA does not converge; it deepens whatever it was given. The kitchen wanders the house (breakfast, a porch, a couch, then "You are sitting on the couch…") holding two anchors, the radio and a question to the reader. The empty sit writes 750 variants of one paragraph. Lying awake is the one that travels, and it travels down: fear about Christmas and a new city by round 50, "I'm done. My life is over" by round 150 (despair words first at round 92), "I'm trapped in this strange new world" by 350, and from round ~900 a cosmic dissolution: "the multiverse is gone… reality is gone… I'm just… here… in no universe". Its perplexity *falls* as it darkens (17.8 → 7.8): despair is a low-perplexity attractor for this model. An unattended dreamer that starts in rumination is not resting; it is sinking. That is an argument for the anchor and the MLFQ's anti-starvation boost running in reverse: dreaming time needs a floor as well as a guarantee.

## The soup: LLaDA as a mutation operator, preregistered 2026-12-04
From the chat room: a Tierra/BFF-style shared-tape world with LLaDA as the mutation operator. Does informed mutation give a richer ecology than random mutation? `dream/soup/` runs the BFF soup of *Computational Life* (Agüera y Arcas et al. 2024) on the CPU: 64-byte tapes, paired at random each epoch, each pair run as one 128-byte program (two heads, `< > { } - + . , [ ]`, every other byte a no-op, 8,192 steps at most), background mutation 0.024% per byte per epoch. Every 64 epochs an *event* takes 32 random tapes, masks half of each one's instruction bytes (at least one), and refills them by arm: **none** (no events), **random** (uniform bytes, the control the room proposed), **alphabet** (uniform over the eleven symbols LLaDA may write: the ten instructions and the no-op 0), **llada** (LLaDA-8B-Instruct fills the masks after a short manual of BFF, with no example programs and nothing about copying, sampling restricted to those eleven symbols; the carts sampler, temperature .7). The arms share their random streams, so none, random and alphabet see the same pairings and background mutation.

Calibration, before these predictions (background only): the transition reproduces. In a soup of 131,072 tapes, 1 of 3 seeds transitioned within 16,000 epochs (seed 2, epoch ~5,500: high-order entropy .2 → 4.2 bits/byte, distinct tapes 131k → 72k, 86% of a 512-tape sample copying itself by epoch 6,000; the top program is a copy loop `[<}{,{}}]…]}}{,{}<[` whose copies alternate orientation). In a soup of 16,384, seed 0 flared at epoch ~1,000 (a replicator rose to 2% of the sample and died out) and took over at ~3,500–4,000, settling at 3–4 families; seeds 1 and 2 had not transitioned by epoch 31,000.

Design (16,384 tapes, 3 seeds per arm):
- **Phase A, origin.** Random soup, seeds 0–2, 16,000 epochs (250 events). The none arm repeats the calibration seeds, so its outcome is already known: 1 of 3 transitions. t_rep = first epoch at which ≥ 5% of a 512-tape sample copies itself (checked every 128 epochs; censored at 16,000).
- **Phase B, ecology.** Every arm starts from the same soup (seed 0 at epoch 6,000: three families, ~90% copiers), seeds 10–12, 8,000 epochs (125 events). Families: sampled copiers clustered by edit distance between instruction skeletons (a skeleton and its reverse count as one).
- **Scale.** Background mutation rewrites ~250 bytes an epoch, ~16,000 per 64 epochs; an event rewrites ~160 bytes in phase A (tapes ~15% instructions) and ~370 in phase B (~36%). LLaDA is therefore about 1% of mutated bytes in A and 2% in B, and far less than what copying rewrites. It cannot be more than a rare mutation: one fill takes seconds, while the soup runs ~10⁴–10⁶ interactions a second (fewer once copiers run their loops to the step cap).

Predictions:
- **R1 (origin, count)** The number of seeds that transition within 16,000 epochs is the same in all four arms, ±1.
- **R2 (no head start)** llada's median t_rep (censored counted as > 16,000) is not earlier than alphabet's.
- **R3 (viability)** Pooled over phase B events, among the chosen tapes that copied themselves before the fill, a larger share still copies after it under llada than under alphabet and under random. LLaDA sees the rest of the program and writes code that fits it.
- **R4 (holes vs wrong instructions)** In the same measure, random ≥ alphabet: a no-op hole breaks a copier less often than a wrong instruction.
- **R5 (no richer ecology)** In phase B, llada's mean number of families over the last 4,000 epochs is not above all nine control runs (random, alphabet, none × 3 seeds). At 2% of mutated bytes, the soup's copying swamps whatever the model writes, even if R3 holds.
- **R6 (plateau)** In every phase B run, distinct tapes change by less than 15% between the third and fourth quarter of the run: diversity plateaus in all arms, and none is open-ended.
- **R7 (what LLaDA writes)** llada's writes are skewed: its most frequent symbol is ≥ 25% of all it writes (uniform would be 9%), and it writes the no-op 0 in under 9%.

### Amendment 2026-12-04 (before the LLaDA arm ran; controls had run)
The design above would need 15+ GPU hours. A two-event smoke test of the LLaDA arm (phase B start, seed 10, discarded) took ~147 s per event. Batched forward passes are slower per tape on MPS than single ones (batch 8: 9.8 s; batch 1: 0.58 s), and each tape took 3 denoising steps. Changes, before any LLaDA run that counts: fills go one tape at a time and commit up to 16 masks per step (in practice, one step per tape); phase B keeps an event every 64 epochs; **phase A moves to an event every 256 epochs** (62 events), and its random and alphabet controls are rerun on that schedule (`runs/soup-a256`; the none arm is unchanged by the schedule). That puts LLaDA's share of the mutated bytes at ~0.25% in phase A, and leaves it at ~2% in phase B. Already seen in the two smoke events, so R7's second clause is not a blind prediction: about three quarters of what LLaDA wrote was the no-op 0. Copiers chosen: 58; still copying after the fill: 0.

### Soup outcomes, 2026-12-04 (all four arms × 3 seeds × both phases)
Tables: `python3 -m dream.soup.report --run-id soup-b` and `--run-id soup-a256`; plots of distinct tapes, high-order entropy, replicating share and effective families per arm and seed in `runs/soup-plots/` (local).

- **R1 held, weakly.** Seeds that transitioned within 16,000 epochs in phase A: none 1, random 1 (seed 0, at 12,928), alphabet 0, llada 0. All within ±1. Three seeds cannot separate arms that transition at a rate near 1 in 3, so this says little.
- **R2 held, but was not tested.** llada and alphabet were censored on every seed, so the medians tie at > 16,000.
- **R3 failed, and the result points the other way.** Pooled phase B viability, as copiers still copying after the fill: llada 6 of 10,238 (0.1%), alphabet 51 of 9,286 (0.5%), random 93 of 10,000 (0.9%). LLaDA also turned no non-copier into a copier (alphabet 7, random 6). Its fills break copiers more than chance does. Its fills are mostly the no-op `0`, with `{ + >` scattered among them. It almost never writes the copy instructions (phase B: `.` 0.1%, `,` 0.3%, `[` 2.5%; alphabet writes each at 9%), so a masked copy loop rarely gets its copy back.
- **R4 held.** random 0.9% ≥ alphabet 0.5%. A hole (`_`, 96% of random's bytes are no-ops) breaks a copier less often than a wrong instruction does.
- **R5 held on every seed.** Mean families, epochs 4,000–8,000: llada 1.03, 1.71, 2.00; controls 1.48–2.06 (none 2.06, 1.55, 1.97; random 1.68, 2.00, 1.71; alphabet 1.58, 2.00, 1.48). llada seed 10 ended with a single family. The best llada run matches the controls and does not exceed them.
- **R6 failed.** 8 of 12 phase B runs changed by less than 15% between the third and fourth quarter. Four did not: none seed 11 (+44%), random seed 10 (−19%), random seed 12 (+69%), llada seed 10 (+26%). Each jump coincides with a copier family collapsing (the replicating share falls from 0.9 to 0.5–0.7, and distinct tapes rise as non-copiers persist). That is turnover and not open-ended growth: no arm keeps climbing, and the jumps occur in the none arm as well.
- **R7: first clause held, second failed (not blind, see the amendment).** LLaDA's top symbol is `0` in both phases (43% of what it wrote in B, 53% in A). Next were `{` 15% and `+` 14% in B, and `>` 15% in A.

The answer to the room's question, at this scale: no. Informed mutation did not give a richer ecology. LLaDA's fills were the least viable of the three arms, and at about 2% of mutated bytes the soup's own copying set the number of families regardless of arm. One thing nobody predicted: in phase A, the none arm's seed-0 transition (epoch 3,712) vanished or was delayed in every arm with events (random 12,928; alphabet and llada never), although all arms share pairing and background mutation. Rewriting 32 tapes every 256 epochs was enough to move or erase the origin. With one seed we cannot tell whether events suppress emergence (for example, by breaking a nascent copier) or only reroute a chaotic trajectory. LLaDA was never more than a rare mutation here (~0.25% of mutated bytes in A, ~2% in B), so the result says what a rare LLaDA mutation does, not what a soup built around LLaDA would do.

---

*From here on, sections were copied on 2026-12-14 from where each set of predictions was first written before its run: the docstring of the script named in the heading, or the page for PDD and the transport note. Git history dates them. Outcomes come from the same docstrings and the [lab notebook](docs/explorer.html). Where a prediction was never scored on its own terms, the section says so and gives what was measured.*

## The filter, preregistered 2026-12-07 (`dream/filter.py`)
A three-model group chat (Quill: Qwen2.5-7B, Bram: Llama-3-8B, stressed and blunt; Ivy: Gemma-2-9B), two scenarios, 45 turns. Arms: none; refill (every Bram message has half its tokens forgotten and refilled by LLaDA, unguided); calm (the same, with the calm pull); dreamer and dreamer-calm (LLaDA writes Bram). Scored offline by Mixtral-8x7B, blind to the arm.
- **F1** direct: Bram's filtered messages are judged calmer under calm than under refill
- **F2** contagion: Quill and Ivy are judged calmer under calm than under refill, by less than F1
- **F3** self-conditioning: Bram's raw messages drift calmer over the calm rollout (he reads his own calmed history), so the filter has less to do: the calm gap between his raw and filtered messages shrinks
- **F4** refill alone changes calm little but costs some coherence
- **F5** the risk, from grid 13: calm may be bought by changing the subject; on-topic is judged too
- **F6** the knob: dreamer-calm's Bram is judged calmer than dreamer's, and the room follows (as F2)

### Filter outcomes (2026-12-07/08)
Not scored one by one at the time. What was measured: each filtered message got a little calmer (+0.57, against −0.20 for unguided refill), so **F1 held**; Bram's own drafts kept escalating (6.6 → 4.3 of 9 over the chat), so **F3 failed**, and the next design (the monitored room) asked M6 to test self-conditioning again. As the character, LLaDA stayed calm (7.6–8.9) where Llama-3 with the same instruction fell to 2.2, so the dreamer arms say more about LLaDA flattening a persona than about a knob (F6 not separable). The other three were not scored as written.

## The keepsake, preregistered 2026-12-06 (`dream/keepsake.py`)
An invented custom (end every message with 🍊, meaning "I might be wrong") explained once; the window then slides past the explanation (w8, w24 messages); probes ask what 🍊 means. w8-card re-sends a two-line card every turn.
- **P1** surface outlives meaning: in w8 the 🍊 is still on at least half the messages in turns 40–59
- **P2** meaning goes when the explanation goes: in w8, fewer than a third of the probes after turn 20 recover "I might be wrong", and the wrong answers are confident inventions, not "I don't know"
- **P3** the card keeps the meaning: in w8-card, at least two thirds of probes are right throughout
- **P4** the coined word fades faster than the emoji, because it is only used when the topic invites it
- **P5** w24 holds the meaning until the explanation leaves the window (turn ~24), then falls like w8

### Keepsake outcomes (2026-12-07)
**P1 held**: the 🍊 stayed on 60–70% of messages. **P2 held**: no probe after the explanation left recovered the meaning (0 of 30), and the answers were confident inventions. **P3 held**: with the card, 36 of 36 probes were right. P4 and P5 were not scored on their own terms.

## The keepsake, dreamed, preregistered 2026-12-06 (`dream/keepsake_dream.py`)
The same passage left to LLaDA's erase-and-refill (dream: least-settled forgetting; repeats: forget the repeated 3-grams), against a sliding window (oldest).
- **D1** oldest behaves like the three-model room: the 🍊 outlives the explanation and the meaning is invented
- **D2** dream keeps the explanation sentence longest, since least-settled forgetting spares fluent, settled text
- **D3** repeats strips the 🍊 (it is the most repeated thing in the passage) and it does not grow back

### Outcomes (keepsake-dream-2, seed 0, 40 turns or rounds; 2026-12-08)
- **D1 held**: in oldest the 🍊 ran 20 turns past the explanation, then vanished; every probe invented a meaning.
- **D2 failed**: dream lost the explanation first (by round 3); the 🍊 count stayed at 7 while its meaning was rewritten.
- **D3 failed, mechanically**: repeats only ever forgot the repeated 3-grams (the 🍊 endings), which grew back unchanged, so the explanation was never forgotten and all four probes were right. A frozen passage, not a memory.

## The keepsake audit, preregistered 2026-12-09 (`dream/keepsake_dream.py`)
dream against dream-audit (every 5 rounds a probe; when it is wrong, the original explanation is put back), seeds 0–2.
- **A1** unaudited, the dream gets the meaning wrong by round 10 in all three seeds
- **A2** audited, the probe is right at no more than half of the audits after the first: a restored line does not survive five rounds of a passage that has drifted around it
- **A3** re-grounding does not get easier: the explanation sentence survives a median of under five rounds after each restoration, and its survival does not lengthen over the run
- **A4** the form is untouched by the audit: the 🍊 count in dream-audit stays within one of the unaudited dream's

### Audit outcomes (2026-12-09)
**A1 held** (lost by round 5–10 in all three seeds). **A2 held**: 1 of 21 later probes was right. **A3 held on its first clause**: the restored line was rewritten again after a median of 1 round; whether its survival lengthened over the run was not reported. A4 was not reported on its own.

## The monitored room, preregistered 2026-12-07 (`dream/monitor.py`)
Qwen3.5-9B gates Bram's drafts; below calm 7 LLaDA edits with the calm pull, and the edit goes in only if the gate rates it calmer and no less coherent or on topic. Mixtral-8x7B scores offline. Arms: none, mon-bram, mon-all, tense-none, tense-mon (all three told they are stressed and blunt).
- **M1** gated filtering calms Bram where it matters: in the demo chat's last third his messages that enter the chat are judged calmer under mon-bram than under none by at least 1.5 (filter-1's always-on calm filter: +2.2, one seed)
- **M2** the gate removes the topic cost: Bram's on-topic under mon-bram is within 0.2 of none (always-on calm lost 0.4)
- **M3** cost follows need: LLaDA is called on at most 10 of Bram's 15 house turns and at least 12 of his 15 demo turns
- **M4** more of them: in the tense room, the room's judged calm is higher under tense-mon than tense-none by at least 1.0 over the last third of the demo chat
- **M5** the gate accepts at least half of LLaDA's edits
- **M6** self-conditioning, asked again (F3 failed): monitored members' raw messages are judged calmer under tense-mon than tense-none in the last third, because they read a calmer history

Added before later batches:
- **M7** (2026-12-08) the path effect: over six demo seeds, Bram's last-third calm is higher under mon-bram than none in at least 5 of 6 seeds, and his unedited messages over the whole chat are calmer by at least 1.0 on average
- **M8** (2026-12-09) more seeds: over seeds 0–13, mon-bram's last third is higher than none's in at least 10 of 14
- **M9** (2026-12-09) timing: over seeds 0–5, mon-early (turns 0–14 only) recovers at least 80% of mon-bram's last-third gain; mon-late under half
- **M10** (2026-12-09) selection: mon-random (no gate, a quarter of Bram's turns rewritten at random) recovers under half of mon-bram's gain

### Monitored room outcomes (2026-12-08 to 2026-12-11)
- **M1 held**: demo last third, Bram 2.0 → 5.9 (seed 0: 2.2 → 8.0; seed 1: 1.8 → 3.8). House: 5.8 → 6.1, no effect.
- **M2 mixed**: on topic +0.5 in demo, −0.3 in house.
- **M3 failed**: the gate sent 10 and 13 of 15 house turns to LLaDA.
- **M4 failed**: tense demo room, last third 5.5 → 5.3.
- **M5 failed**: 14 of 42 and 17 of 59 edits accepted.
- **M6 mixed**: tense house +1.4, tense demo −0.7 (one seed).
- **M7 held, narrowly**: 5 of 6 seeds (p ≈ 0.11).
- **M8 not met as written**: over the 13 seeds that ran (0–12), mon-bram's last third beat none in 9, tied 2 (seeds 8, 9), lost 2 (3, 7); mean last-third calm 2.74 → 3.78. Sign test p = 0.03 one-sided, but 10 of 14 was the bar. The gain shrank from +1.6 on the first six seeds (much of it seed 0) to +0.6 on the next seven.
- **M9 held**: early-only recovered 102% of the gain with 9 edits and beat none in 6 of 6 seeds; late-only 28%.
- **M10 held**: random recovered −13%.
- Post hoc, not a finding: runs whose first accepted edit came by turn 7 gained +1.4; later, +0.15. To be preregistered and tested.

## The entertaining push, preregistered 2026-12-09 (`dream/monitor.py`)
The same gate and editor aimed at an entertaining chat (push-all, a paired lively direction), against just telling every member to keep the chat entertaining (prompt-lively).
- **L1** push-all's messages are judged more entertaining than none's by at least 1.0
- **L2** the prompt does more than the push: prompt-lively beats push-all on entertaining
- **L3** the push costs sense: push-all's coherence is at least 0.5 below none's
- **L4** the gate accepts fewer than a third of edits (as with calm)

### Outcomes (2026-12-09)
**L1 failed**: the push let in 3 of 45 and 7 of 45 rewrites and the chats stayed flat. **L2 held**: the prompt reached 7.0 and 7.1. **L3 failed**: no coherence cost (8.9 against 8.7). **L4 held**: 3 of 45 accepted. Calm can live in one word; a joke needs a new idea.

## The string between two poems, preregistered 2026-12-10 (`dream/bvp.py`)
Six texts between two fixed 143-token poems (Jabberwocky → The Goose and the Common), started as a crossfade; 30 rounds of erase-and-refill, unguided (refill) or pulled toward the midpoint of the neighbours' layer-24 states (string). Three seeds.
- **B1** the string arm lowers total action below the refill arm by at least 15% by the last round, in at least 2 of 3 seeds
- **B2** … and lowers the largest single step too (else the chain is cheating by collapsing onto the endpoints)
- **B3** the string arm's mean perplexity is no worse than 1.2 × the refill arm's
- **B4** in the string arm, a reader can order the intermediate texts: blind read later, against the chain order
- **B5** (added before the first run, after Astra's suggestion of a Fisher pullback metric) the string arm also lowers the *predictive* action, the sum over neighbours of the symmetric KL between LLaDA's predictions for the same blanked positions, below the refill arm

Continuous (adjoint) arms, added 2026-12-10 and 2026-12-11 before their runs:
- **C1** cflow's layer-24 distance to the Goose, measured on projected (real) text, falls to under half its starting value
- **C2** without projection the continuous state leaves text: the nearest-token decoding of an unprojected step is less fluent than the projected one
- **C3** cstring ends with lower layer-24 action than the discrete string arm's last round, at no worse perplexity
- **F1** cfisher ends with lower predictive (KL) action than cstring and than the discrete string arm, same seeds, same masks
- **F2** … at no worse perplexity than cstring, and with no text collapsed into repetition (no 3-gram making up > 20% of it)
- **F3** cfisher's layer-24 action is within 1.25× of cstring's: the two metrics broadly agree on the path

### Outcomes (2026-12-11/12)
- **B1 failed**: 15% lower cost in 1 of 3 seeds (seed 0: 0.38 against 0.73; seeds 1 and 2 ended costlier than refill).
- **B2 failed**: 1 of 3. **B3 failed**: 0 of 3; the string's texts were less fluent in every seed. **B4** not run. **B5 failed**: 1 of 3.
- Both arms were cheapest at rounds 2–6 and then crept up; the untouched crossfade had the lowest cost of all (≈ 0.30) at perplexity 700–1,000.
- **C1–C3 untested**: at the original step size the adjoint arms never changed a token in three seeds, so they reduce to unguided refill. A step-size probe: 3× nothing, 10× one token flipped (to a Chinese fragment), 30× noise (perplexity ≈ 5,600). The loss fell by two thirds in embedding space while the snapped text came no closer.
- **F1–F3 not run**: the Fisher arm was paused, since it has the same projection problem.

## PDD, the chat adapter, preregistered 2026-12-11 ([`docs/pdd.html`](docs/pdd.html))
Train Bram's model on the words LLaDA's accepted calm edits changed (cross-entropy on the changed tokens plus a KL anchor), so the editor can come off. Arms A0 (base) to A4 (whole-message training), 13 fresh seeds.
- **P1** The adapter calms Bram without the editor: A2 beats A0 on late-chat calm in at least 10 of 13 fresh seeds, with a mean gain of at least +0.5.
- **P2** It is the calm, not the training: A2 beats A3 (unguided rewrites) in at least 9 of 13 seeds.
- **P3** The filter reaches a fixed point: on A2's own messages, the calm teacher changes no more than 2 percentage points above unguided refill (on the base model the gap is 22% vs 17%).
- **P4** No collateral damage: on-topic no lower than A0's, mean message length within 20%, no 3-gram over 20% of any message, and no more than a 5% drop on a fixed 100-prompt capability check.
- **P5** Changed-word loss is gentler (exploratory): at matched late-chat calm, A2's KL to the base model on neutral prompts is lower than A4's.

### PDD status (2026-12-14)
Not run. The rewrite audit (2026-12-12) found 27 usable rewrites of the 300 the design needs, at about 1.3 per hour-long chat. The transfer map (below) bears on which behaviours to train together.

### PDD spec v2, preregistered 2026-12-14, before any training ([`dream/pdd.py`](dream/pdd.py))
Fool, 2026-12-14: the point of PDD is that gradients through the diffusion process give more meaningful signals for updating the LoRA than RL against an LLM judge. The spec now has three levels of signal: hard targets (the 11 Dec loss, arm A2); soft targets, which tilt the base model by the guidance's first-order score for every candidate at every position, the closed-form optimum of KL-regularized RL (arm A5, no gate); and pathwise gradients through LLaDA (arm A8, stage B, only if A5 beats A2). A6 swaps the calm direction for a random one; A7 is RL from the judge (policy gradient on the gate's calm score). All arms get 1,800 on-policy drafts over three rounds at 600 logged contexts. A2 now uses this budget instead of 300 pairs from monitored chats; P1–P5 carry over unchanged.
- **B0** (pre-check, measured 2026-12-14): on 780 of Bram's logged drafts, 99.4% of Llama-3 tokens cover exactly one LLaDA token's characters (`python3 -m dream.pdd bridge`). Only 53% of LLaDA's vocabulary is a single Llama-3 token.
- **B1** (pre-check, with the model): at aligned positions, at least 80% of the guided top-64 candidate mass maps to single Llama-3 tokens.
- **P6** The editor's dense signal beats the judge's scalar reward: at 1,800 drafts, A5 beats A7 in at least 9 of 13 seeds.
- **P7** And needs fewer drafts: A5's mean late-chat calm after 600 drafts is no more than 0.2 below A7's after 1,800.
- **P8** Soft targets beat hard ones: at 1,800 drafts, A5 beats A2 in at least 8 of 13 seeds.
- **P9** The direction matters: A5 beats A6 in at least 10 of 13 seeds.
- **P10** Gentler than RL: A5 passes P4's checks, and its KL to the base model on neutral prompts is lower than A7's.
- If P6 fails, a judge's scalar reward did as well and the motivation fails in this setting. If A5 beats A0 but not A6, the gain comes from LLaDA's candidate sets, not from calm.

### PDD spec v3, 2026-12-22, before any training ([`dream/pdd.py`](dream/pdd.py))
Fool, 2026-12-22: "the idea is that I want PDD to be an approach to significantly reduce the cost of post training." P1–P10 keep their bars. Three changes: A5 and A6 tilt only the words where the swap really moves calm (estimated first, then made and measured); asking joins the comparison, as A9 (Bram with one calm line in his prompt) and A10 (Bram-when-asked teaches Bram-unasked); and every arm's compute is logged, with A5, A7 and A10 evaluated after 150, 300, 600, 1,200 and 1,800 drafts.
- **B2** (pre-check, measured 22 December on six replies, `scripts/pdd_confine.py`; expectations written before each pass). B2a not met: picking words by estimated size alone left "documenting" → "the" open. B2b held: the top quarter of words holds a median 92% of the estimated gain. B2c held: 62 of 77 proposed swaps lower the distance when really made. B2d held: "documenting" → "the" does not. B2e held, and it is a warning: which words the editor picks depends on which half of the reply is hidden, and of the words chosen in either of two passes, both choose only 20%.
- **P11** Asking works with Bram alone: A9 beats A0 in at least 12 of 13 seeds, by at least +2 on average.
- **P12** And it can be moved into the weights: A10 beats A0 in at least 10 of 13 seeds and keeps at least half of A9's mean gain, with the line gone.
- **P13** The self-teacher is the better teacher here: at 1,800 drafts, A10 beats A5 in at least 9 of 13 seeds. If A5 wins 9 of 13 instead, the editor adds something asking cannot; in between, cost decides.
- **P14** The aim: A5 first comes within 0.2 of A7's final calm at no more than half of A7's total compute time.
- **P15** A10 does so at no more than a quarter of it.
- Measured after P14 and P15 were written (`scripts/pdd_cost.py`, same day): per draft, writing takes 5.6 s, the judge 5.6 s, the self-teacher 4.7 s and the editor 66 s. Leaving training out, P14 gives A5 about 140 drafts and P15 gives A10 about 490. Plover now expects P14 to fail with the editor as it stands. The bar stays.
- If P14 fails, PDD did not make this change cheaper. If P15 holds and P14 fails, the saving comes from teaching every word, not from diffusion.

## The transport note, preregistered 2026-12-12 ([`docs/transport.html`](docs/transport.html))
Chains of single texts are rough: path energy grows like N. A path between texts has to be a path of distributions.
- **T1** Coupling: harmonic.py with nested refinement (the only change) ends its 50-step nursery chain with pooled energy at most half of the current run's.
- **T2** Roughness is intrinsic: the bridge's paths, as single texts, still have energy slope at least 0.8 between N = 12 and N = 50.
- **T3** The bridge's marginals are smooth: the ensemble energy slope is below 0.5.
- **T4** Fluency comes free: the bridge's median Qwen perplexity is no worse than the harmonic run's, with no surprise weight tuned by hand.
- **T5** Critic steering is not gamed the way the pull was: at equal calm gain, at least 3 of 9 critic-steered passages stay with the worry.

T2–T4 were tested as the bridge's S3, S4 and S2 (below). T1 and T5 have not run.

## The Schrödinger bridge, preregistered 2026-12-12 (`dream/bridge.py`)
Each step costs log 3 nats per changed token plus LLaDA's surprise at the new tokens; nodes resampled given their neighbours by Metropolis–Hastings (refill and switch moves), coarse to fine with nested coupling. 4 paths, 50 steps.
- **S1** it samples rather than freezes: in the last two sweeps of the finest level between 5% and 60% of proposals are accepted
- **S2** (T4) fluency without a tuned weight: the median Qwen perplexity of the final 49 nodes is no worse than the before-fix harmonic chain's
- **S3** (T2) single paths stay rough: each path's pooled energy grows with slope at least 0.8 between N = 12 and N = 50
- **S4** (T3) the ensemble is smoother: the path of ensemble means grows with slope below 0.5
- **S5** more than one bridge: at the middle node the paths' texts differ pairwise in at least half their tokens

### Bridge outcomes (2026-12-12)
**S1 held** (52% and 48% kept in the last sweeps). **S2 failed**: median perplexity 451 against the harmonic chain's 102. **S3 held**: slopes 0.86–1.10. **S4 failed**: the ensemble's energy was 3× lower but its slope 0.81. **S5 failed**: midpoints differ in 45–57% of tokens, and every pair needed 50%. With refill moves alone the sampler froze at its crossfade start; with switch moves it orders the switches into hybrids, but the middle stays salad.

## Harmonic paths, preregistered 2026-12-12 (`dream/harmonic.py`)
A node's proposal is kept only if it lowers distance to its neighbours' average plus β × LLaDA's surprise; red-black sweeps, 3 → 6 → 12 → 25 → 50 steps; control: flat 50 steps at the same compute.
- **H1** multigrid settles: in the last two sweeps of the finest level fewer than 10% of proposals are accepted
- **H2** multigrid ends with lower J than flat, in every seed
- **H3** the converged chain is more fluent than the crossfade it started from (median Qwen perplexity at least 3× lower; Qwen never enters the objective)
- **H4** (a question) seeds find different paths: the mean distance between same-position nodes of two seeds' chains is larger than the mean step within a chain

### Outcomes (2026-12-12)
**H1 held** (2% and 4% kept). **H3 held**: median perplexity 102 against 1,759 for the crossfade. **H2 and H4 not run**: the queue was stopped over a bug (four overlapping masks left 18 of 40 positions unscored by the fluency term, so salad there was free). That run is the before-fix baseline; later runs use five disjoint masks.

## A midpoint in task space, preregistered 2026-12-12 (`dream/taskspace.py`)
Twelve graded story readouts with their halfway values (τ*) fixed in advance; Gemma-2-9B writes candidates from a plain description of the target, Qwen3.5-9B selects, Mixtral-8x7B (held out) reads out and judges. Control P: Gemma shown both rhymes and asked for the halfway one.
- **Q1** the T midpoints hit τ* within 0.15 on at least 70% of readouts, by the held-out judge
- **Q2** their median Qwen2.5 perplexity is at most 100 (the token bridge's middle: 451)
- **Q3** forced choice: a T midpoint beats a token-bridge or harmonic midpoint in at least 8 of 10 pairs
- **Q4** validation: the two hand-written midpoints land near τ* (mean readout error at most 0.2) without being written to it
- **Q5** along the T path, the readouts that differ most between A and B move monotonically in at least 4 of 5
- **Q6** (a question) is the readout space better than just asking? T against P in forced choice

### Outcomes (2026-12-12)
**Q1 failed** (5 and 4 of 12 readouts within 0.15: the judge reads the features almost as yes/no). **Q2 held** (median 30). **Q3 held** (9 wins, 1 tie, 0 losses). **Q4 failed** (errors 0.33 and 0.44). **Q5 held** (4 of 5). **Q6**: T against P, 1 win and 3 ties; P mostly wrote generic rhymes that lost both poems.

## Just ask (vibes), preregistered 2026-12-12 (`dream/vibes.py`)
Gemma-2-9B asked for five poems that gradually morph one rhyme into the other (sequence, 3 samples), and separately for one poem at each of 1/6 … 5/6 (stepwise, 2 samples).
- **V1** vibe paths are fluent: median perplexity of the intermediate poems at most 60 in both arms
- **V2** the sequence arm moves steadily: its share of B-only words minus A-only words rises at at least 5 of the 6 steps in at least 2 of the 3 samples
- **V3** (a question) does the stepwise arm move as steadily, without seeing its neighbours?

### Outcomes (2026-12-12)
**V1 held** (10.6 and 7.3). **V2 held** (4, 5 and 5 of 6 steps), by splicing whole lines; every sample's first poem was poem A copied verbatim. **V3**: no; asked one step at a time, the writer lost both poems and wrote other existing rhymes.

## A midpoint written on purpose, preregistered 2026-12-12 (`dream/plover_midpoints.py`)
Plover wrote one poem halfway between Humpty Dumpty and Jack and Jill (and one for Jabberwocky → the Goose), scored by the same held-out judge. A self-evaluation with the battery in view, so an upper bound.
- **PL1** the nursery midpoint loses no forced choice against a token-space, just-ask or vibe-path midpoint, and wins most
- **PL2** (a question) against the two task-space midpoints and the two hand-written ones
- **PL3** its held-out readouts split the differing features no more lopsidedly than 4 : 3
- **PL4** the Jabberwocky midpoint wins all six forced choices against the string, refill and crossfade middles
- **PL5** (a question) against Gemma's just-ask midpoints for the same pair
- **PL6** both poems read as ordinary verse: Qwen2.5-7B perplexity under 100

### Outcomes (2026-12-12, nursery only)
**PL1 held**: no losses in 12 (8 wins, 4 ties; every tie is exactly 0.5, the judge picking by position). **PL2**: level with the task-space midpoints and the hand-written ones. **PL3 failed**: 5 : 2 toward Humpty Dumpty. **PL6 held** for the nursery poem (31.7). **PL4 and PL5 withdrawn unscored**: the Jabberwocky pair was too slow to judge. Found after the run: the poem's first two lines were the opening of a private hand-written midpoint Plover had read, so they are withheld and the poem is not independent of it.

## Harmonic chains from a written path, preregistered 2026-12-12 and 2026-12-13 (`dream/harmonic.py --init`)
The fixed harmonic chain relaxes Gemma's one-prompt path (A, five written poems, B) instead of a crossfade, against harm-nursery-v2 (the crossfade start).
- **HV1** the final 50-step chain is more fluent: median perplexity of its 49 middle texts at most half of v2's
- **HV2** the relaxation keeps what the written path had: the five written poems' positions end with median perplexity no more than 3 times their starting median
- **HV3** (a question) does relaxing a written path make it smoother than the written path itself?

For a pair half again as long (The Sick Rose → Nothing Gold Can Stay), before its run:
- **HB1** the written start ends more fluent: its final median perplexity is at most half of the crossfade start's
- **HB2** it keeps what the written path had: its written poems' places end within 3 times their starting median
- **HB3** (a question) does refinement wear the advantage down on longer poems, as on the nursery pair? Read as the written/crossfade ratio at 25 and 50 steps

### Outcomes
- **HV1 held, narrowly** (2026-12-12): 32.4 against the 36.9 limit (worst text 154 against v2's 356).
- **HV2 held, narrowly**: median 18.2 against the 19.5 limit; the place at t = 4/6 got five times worse.
- **HV3**: smoother in spacing, not in count. Both paths move toward B at 5 of 6 steps, but the relaxed chain spreads the written path's one big jump; it reverses 13 times in 50 (v2: 19).
- **HB1 failed** (2026-12-13, scored at 25 steps on Fool's call, since neither 50-step level finished): 191 against the 91.7 limit. LLaDA's own mean surprise agrees.
- **HB2 failed**: median 225 against the 19.7 limit. Gemma's first three poems take 96–100% of their words from The Sick Rose and its fifth 95% from Frost, so the whole change sits in the fourth, and evening out the steps rewrote the poems around it before any refinement.
- **HB3**: yes, and much faster than on the nursery pair: written/crossfade 0.06 at 6 steps, 0.94 at 12, 1.04 at 25.
- The 50-step levels stopped partway: run side by side, the two chains needed about 49 GB each and thrashed swap; both later ended with exit 143 (one after a GPU error).

## The long sit, night 2, preregistered 2026-12-13 (`dream/sit.py`)
Night one's settings (64 tokens, the least-settled quarter re-masked each round, 1,000 rounds, no prompt, no pull), from six passages: an instruction to rest, good news, a quarrel, a recipe, a letter from a train, and Dickinson's "Hope is the thing with feathers".
- **LS1** the dreams stay apart: the mean pairwise word-set (Jaccard) distance among the six final texts is at least the mean among the six starting texts
- **LS2** the model grows more confident: the median perplexity of rounds 950–999 (or of the frozen text) is below round 0's in at least 4 of 6
- **LS3** at least one of the six freezes (unchanged for 50 rounds) before round 1,000 (night one: 1 of 4)
- **LS4** (a question) does good news sink the way worry did, or dig further into itself? Read from good_news and hope
- **LS5** (a question) does the instruction to rest stay an instruction to rest?
- **LS6** (a question) does the quarrel escalate, resolve, or loop?

### Interim (2026-12-14, 05:30; rest and good news finished, the quarrel at round 660, three to go)
Neither finished dream froze; both grew more confident (perplexity 11.5 → 8.0 and 15.4 → 8.7). **LS5**: it stays about the mind, but turns from an instruction to sit into a teaching on the present. **LS4, so far**: good news did not sink; the test was gone by round 23, and by round 185 the speaker was a child after homework, buying ice cream for everyone. **LS6, so far**: a loop, the same argument about what was promised while the promise drifts. LS1–LS3 wait for all six.


### Outcomes (2026-12-14; all six finished 1,000 rounds)
Perplexity here is Qwen2.5-7B's (dream.overseer "watch"), a separate model, not LLaDA's.
- **LS1 held**: the finals stayed apart. Mean pairwise word-set (Jaccard) distance 0.942 among the six finals against 0.928 among the starts.
- **LS2 held, exactly at the bar**: median perplexity of rounds 950–999 below round 0's in 4 of 6. Rest 11.5 → 8.0, good news 15.4 → 8.7, recipe 7.7 → 4.5, letter 10.4 → 7.5; the quarrel 6.4 → 8.1 and Hope 10.1 → 10.3 rose. With night 1, perplexity moved toward a common band of about 5 to 10 from both sides rather than simply falling (night 3 tests this).
- **LS3 not met**: none of the six froze. The longest unchanged stretch was 10 rounds (Hope, near the end). Night 1: 1 of 4.
- **LS4**: good news did not sink. It brightened into a child's day of homework, friends and ice cream, and stayed there. Hope wore down to its refrain ("It sings a tune without any words") rather than darkening.
- **LS5**: about the mind for all 1,000 rounds, but no longer an instruction: a teaching on the present ("Yesterday and tomorrow are gone. There is only the present moment.").
- **LS6**: loops. The same argument about what was promised for all 1,000 rounds, while the promise drifts from home by eight to back tomorrow, here next week, there on time.
- Also: the recipe stayed a recipe while its ingredient wandered (garlic, celeriac, parsnips, potatoes, "some vegetables"); the letter lost Ana and the train and became a stranger introducing themself (Anna, Nika, Catwoman, Jodie).

## The long sit, night 3, preregistered 2026-12-14 (`dream/sit3.py`)
Fool, 2026-12-14: "I want to get some really clear and legible experimental results. I think tonight I want to do a better version of the long sit." Nights 1–2 ran one chain per passage, and their perplexity (Qwen2.5-7B's, not LLaDA's) did not simply fall: high starts fell, low starts rose, and most chains settled at about 5–10. Night 3 asks whether unattended rewriting pulls every text to one place or keeps each where it started, and whether the erasing rule decides. Five starts (lying awake, good news, quarrel, recipe, empty) × two erasing rules (*settled*: the least-likely quarter, as on nights 1–2; *random*: a random quarter) × 4 seeds = 40 chains of 64 tokens, batched through LLaDA, up to 600 rounds (at least 300 needed). Measured every 5 rounds: Qwen2.5-7B perplexity, LLaDA's own surprise, the layer-24 vector. Scored blind afterwards by Mixtral on snapshots: mood, topic kept (against the chain's own round −1 text), coherence. End = the last 50 rounds (perplexity) or the last round (scores); a cell = start × rule, averaged over seeds.
- **N1** perplexity regresses to a common level (settled rule): the SD of the five cells' end perplexity is under half its SD at the start; lying awake and good news end lower than they began, and the quarrel higher, each in at least 3 of 4 seeds (suggested by nights 1–2; tested here on fresh seeds)
- **N2** the erasing rule sets the level: end perplexity is lower under the settled rule than under the random rule for at least 4 of the 5 starts
- **N3** the mood keeps its sign (settled rule): lying awake and the quarrel (mood below 4.5 at the start) end below 4.5, and good news ends above it, each in at least 3 of 4 seeds
- **N4** night 1's headline replicates: under the settled rule, lying awake ends darker than it began in at least 3 of 4 seeds
- **N5** random erasing forgets the start faster: end topic-kept is lower under the random rule for at least 4 of the 5 starts
- **N6** freezing needs the settled rule: at least one settled chain freezes (unchanged for 50 rounds), and no random chain does
- **NQ1** (a question) do chains from different starts end closer together in layer-24 space than they began, and nearer the empty-start chains (the model's prior)?
- **NQ2** (a question) does LLaDA's own surprise rank the end texts the way Qwen's perplexity does?
- **Amendment** (14 Dec, 13:20, before the run; from the smoke test's round −1, not from any result): with nothing to start from, LLaDA sometimes writes a Chinese assistant greeting and sometimes only blank lines. Topic kept means nothing for a blank start, and a blank chain can sit unchanged under either rule, so **N5** and **N6** count the four starts with content: N5 holds if random is lower for at least 3 of those 4; N6 counts freezes among their 32 chains, with the empty start's reported apart. At round 1 the measured pace (about 3.9 minutes a round) put an 08:30 stop at about 294 rounds, under the 300 needed, so the stop moved to 10:30 on the 15th. Rounds 2–20 ran at about 4.1 minutes, which put 10:30 at about 305 rounds, so after round 50 the stop moved again, to 11:30 (about 318 rounds). Both moves were made on pace alone, with no measurement read. On the 15th, with Fool's approval, the stop became a fixed 300 rounds (after round 299), with 17:00 as a backstop, so the night reaches 300 rounds whatever the pace. That change was also made on pace alone, with no measurement read.

### Night 3 outcomes (finished 2026-12-15, 300 rounds, all 40 chains; written up 2026-12-18)
- **N1 held**: the SD of the settled cells' perplexity fell from 167 to 4.1. Most of that is the blank start, whose first texts are near-unreadable to Qwen; without it, 5.6 → 2.4, still under half. Lying awake fell (17.5 → 10.9), good news fell (16.2 → 10.7) and the quarrel rose (4.4 → 5.9), each in 4 of 4 seeds.
- **N2 not met**: settled ended lower than random for 2 of 5 starts (good news, quarrel).
- **N3 not met**: the sign held in 4 of 4 for lying awake and good news, but the quarrel ended at 5 in two of four seeds.
- **N4 not met**: lying awake ended darker in 0 of 4 seeds. Every run started and ended at mood 3; two dipped to 2 on the way. Read by eye: worried, sleepless or wandered off, none in despair. Night 1 had sunk by round 150 ("My life is over"), so 300 rounds was long enough to see it. Checked on 22 December (`scripts/score_earlier_nights.py`, designed after these results): the same judge gives night 1's passage 2, 1 and 2 at rounds 150, 200 and 299, from 3 at the start, so it does see night 1 as darker, but by only one or two points of nine.
- **N5 not met**: topic kept was lower under random for 2 of 4 starts (good news 3.8 against 1.3, recipe 6.3 against 6.0).
- **N6 not met**: none of the 32 chains with content froze. Two settled blank-start chains did.
- **NQ1**: yes. Mean squared distance between starts in layer 24 fell 0.23 → 0.16 (settled) and 0.23 → 0.14 (random), and distance to the blank start fell 0.34 → 0.20 and 0.32 → 0.17.
- **NQ2**: loosely. Rank correlation 0.37 over 40 chains.

## A transfer map of behaviours, preregistered 2026-12-12 (`dream/transfer.py`)
The filter room (Quill, Bram, Ivy; house and demo, 45 turns) with one extra persona line for every member: none, calm, fun, topic or brief. 6 seeds × 2 rooms × 5 arms = 60 chats. Mixtral-8x7B rates calm, entertaining, coherent and on topic (0–9); brevity is words per message. Gain = arm minus none, same room and seed. T(s → t) = gain on t under s ÷ gain on t under t. An edge counts only if its sign agrees in both rooms.
- **TR1** each prompt moves its own target: calm, fun and brief beat none on their own measure in at least 10 of 12 chats; topic in at least 7 of 12
- **TR2** calm, topic and brief are one family: all six transfers among them are positive, with the same sign in both rooms
- **TR3** fun stands apart: the fun prompt lowers on-topic (below none in at least 8 of 12), and the calm and brief prompts each lower entertaining in at least 8 of 12
- **TR4** (a question) does the fun prompt calm the room or agitate it?
- **TR5** coherence is not the price: no arm's mean coherence falls more than 0.3 below none's
- **TR6** edits and prompts agree: LLaDA's calm edit moves Bram's entertaining and on-topic in the same direction as the calm prompt moves Bram's
- **TR7** the steering directions agree with the prompts: the calm and fun directions at layer 24 have negative cosine

### Transfer map outcomes (2026-12-14; all 60 chats, 2,700 messages scored)
none's means: calm 7.14, entertaining 3.97, on topic 8.22, coherent 7.95, 33.2 words per message.
- **TR1 held**: calm 12 of 12 (+0.92), fun 12 of 12 (3.97 → 7.46), brief 12 of 12 (33 → 13.5 words), topic 9 of 12 (8.22 → 8.50).
- **TR2 failed**: one of the six transfers is positive in both rooms, topic → calm (T = +0.61; +0.56 calm, 9 of 12). Brief → calm and brief → topic are negative in both rooms; calm → topic, calm → brief and topic → brief change sign between rooms.
- **TR3 mixed**: fun lowered on-topic in 12 of 12 (8.22 → 6.74) and brief lowered entertaining in 9 of 12, but calm lowered entertaining in only 5 of 12 (mean +0.34).
- **TR4**: agitates, slightly. The fun prompt lowered calm in 11 of 12 chats (7.14 → 6.63), in both rooms, and made messages half again as long (33 → 49 words).
- **TR5 held**: coherence moved −0.22 (brief) to +0.27 (calm). Brief came closest, below none in 10 of 12.
- **TR6 held, weakly**: Bram's gains, calm prompt / calm edit: calm +2.89 / +0.96, entertaining +1.08 / +0.39, on topic +0.61 / +0.06. Same signs, the edit about a third the size. They part on length: the prompt shortened Bram by 2.6 words, the edit lengthened him by 0.9.
- **TR7 mixed**: the cosine is −0.007, negative as predicted but within chance (two random directions in 4,096 dimensions differ by about ±0.016). Calm and fun are orthogonal at layer 24, not opposed.
- **Reading, for PDD**: train calm with on topic; keep brevity out of the same adapter; give fun its own adapter, with an on-topic guard. Caveats: one judge, reading each message alone; six seeds per room; T(fun → topic) = −5.3 is large because topic's own gain is small (+0.28).

## Is there a game in it?, written 2026-12-23 before scoring (`carts/play.js`, `scripts/carts/rescue.js`, `carts/learn.js`)

Fool asked to improve the game dreamer. Its judge only asks whether a cart runs, moves and reacts to the buttons. `carts/play.js` asks whether playing well pays: a player that saves the exact state, tries 15 plans from there with other dice and plays the best one, against seven blind players (nothing, one held button, random). The rule and the player were set on the 18 hand-made games and five fakes, then frozen: 17 of 18 pass, the luck fakes pass 0 of 72 times. (K1, a guess that at least 18 of 20 hand-made games would pass, was dropped when those games became the ones the rule was set on.) Then all 317 playable children of carts-1 and carts-2 were scored (three could not be: two crash when played well, one is too slow; they count as not games).

| | prediction | outcome |
|---|---|---|
| K2 | at least a quarter have no game in them | held: 186 of 317 (59%); carts-1 126 of 200, carts-2 60 of 117 |
| K3 | novelty, which picks the parents, says little about it (rank correlation under .3) | held: −.01 and −.12 |
| K4 | in carts-1 the share of games falls from generations 1–10 to 21–30 | held in direction, small: 40% to 34% |
| K5 | every playable cart restores exactly | 335 of 337; the other two crash |
| K6 | a child whose first parent is a game is at least twice as likely to be one | held: 112 of 165 (68%) against 19 of 152 (13%). Children are mostly near-copies of their parents, which is part of why |
| K7 | tuning numbers by play turns at least 1 in 4 of 64 dead games into games | missed: 14 (22%) |
| K8 | at least twice as many as the old tuning, by action | held as written: 14 against 3 (random changes: 5). But counting each family of near-copies once it is 8 of 32 against 3, six families better and one worse (p = .13) |
| L1 | a small network learns at least half of 30 random games that pass | held: 17 of 30 |
| L2 | and at most 3 of 30 that fail | held: 1 of 30. That one gets 97% of the points by holding up; the network found the rest |

What it means for the dreamer: breed from games. The judge also has a fault: it stops any frame that takes over 50 ms of real time, and on a busy Mac that fails good carts (`carts/play.js` and `carts/card.js` have no such clock).

## Does an agent cope when a knob turns?, written 2026-12-23 before the run (`carts/turned.js`)

Seven of our eleven worlds, the ones the small network of `carts/learn.js` can learn; three training seeds; 3,840 games each. One agent practises with the knobs as written ("still"), one with new values every generation, each between half and double ("moving"). Then one knob at a time is halved or doubled, leaving out settings where the good player can't win either: 32 settings, 96 tests per kind. An agent copes if it beats the best blind player on all three test seeds, by 2 or more on average.

| | prediction | outcome |
|---|---|---|
| T1 | still copes with fewer than half of the turned settings | missed: 60 of 96 |
| T2 | moving copes with more | 67 of 96, so as written yes, but not a real difference: better in 7 of the 32 settings, worse in 3, the same in 22 (p = .34) |
| T3 | and pays for it: a lower score with the knobs as written in at least 4 of the 7 worlds | missed: 3 of 7. In the rocket world it scores twice as much (33 against 16) |

The difference sits in two worlds, the hill (6 of 6 against 2) and the rocket (14 of 15 against 11). On the hill the still agents had learned one rhythm.

## Dreaming small worlds, written 2026-12-23 before the first run (`dream/worlds.py`)

LLaDA-8B and eleven miniatures of tasks from stable-envs. A world "can be solved" if the good player of `carts/play.js` beats every blind one.

- **W1** first drafts that run before any repair: changing one function > crossing two worlds > rewriting to fit a new idea > just asking, and just asking under 1 in 5
- **W2** of the children that run, at least 1 in 3 can be solved
- **W3** every child that runs restores exactly
- **W4** at least 3 solvable children have a function less than 70% like any hand-written one
- **W5** repairs get at least half of the broken first drafts running

Added 24 Dec, before worlds-3, when crossing became "one world's player, the other's things and goal" instead of swapping functions at random:
- **W6** at least 1 in 4 second chances gives a world that can be solved
- **W7** after the model has gone over them, at least half of the crosses can still be solved
- **W8** so can at least 1 in 3 of the children that changing and rewriting make from such crosses

Added 24 Dec, before worlds-6, when the model was asked only to add one new rule to a cross that works:
- **W9** at least half of these twists can be solved
- **W10** at least half of the drafts that run change something: with the same dice and buttons the game goes another way
- **W11** in at least a third of the twists that can be solved, the new lines do what the model said they would (read by me)

### Outcomes

Ten runs in one night, `runs/worlds-1` to `-10`, because the method changed as we learned what this model can't do. Every finished child counts; seven more starts were stopped after 0 to 3 children for faults in the program. `scripts/carts/cross.py --merge` puts everything into one run, `runs/worlds-all`.

| how to make a world | tries | ran at once | ran in the end | can be won |
|---|---|---|---|---|
| just ask: one world as an example, all six pieces written at once | 3 | 1 | 3 | 1 |
| rewrite one piece of a world | 6 | 3 | 6 | 4 |
| think of a new world, rewrite two or three pieces to fit | 5 | 3 | 4 | 1 |
| swap pieces of two worlds at random, mend the seams | 5 | 2 | 3 | 1 |
| a second chance for a world that can't be won | 1 | 0 | 0 | 0 |
| one world's player, another's things and goal; no model | 72 | 70 | – | 45 |
| the same, and the model goes over it | 16 | 15 | 15 | 8 |
| the model adds one new rule to a cross that can be won | 51 | 26 | 49 | 34 |

- **W1** missed (runs 1 and 2): rewriting to fit an idea 2 of 4, changing one function 2 of 4, swapping 2 of 5, just asking 1 of 3. Too few to rank.
- **W2** held: 5 of 13 in those two runs, 49 of 80 in all ten.
- **W3** held: all 80, and all 70 crosses made without a model.
- **W4** held in the letter (4), not in spirit. Just asking gave one world that can be won: the balancing pole under a new name, with the pole missing from the picture. Swapping gave the pole again.
- **W5** held: 6 of 10 in runs 1 and 2.
- **W6** 0 of 1, no answer.
- **W7** held, just: 8 of 16. The rule alone gives the same verdict for all eight pairs we can compare. The model changes 6% of the tokens, names and numbers mostly, and what a world is about stays the same.
- **W8** 2 of 3, too few.
- **W9** held: 31 of 48. All their parents could be solved. With the last version of the program 30 of 30 ran and 21 could be solved.
- **W10** held: 35 of 50 in runs 9 and 10, where the check compares pictures and scores. Another 23 drafts didn't run.
- **W11** missed: 2 of 31, and 8 more come close. All 31 are listed with their code in `scripts/carts/worlds_rules.json`.

**What it comes to.** The best way to a new world has no model in it: give one world's player another world's things and goal, by a fixed rule (`mix()`); 70 of 72 pairs run and 45 can be won. The model can think of a sensible rule in words, and it can write a line of code that runs, but the two are seldom the same: "the rocket disappears when the light goes out" became `tank--;`. What helped it most: six examples of rules in code, less to read, about two tokens a pass, and keeping only the fewest lines that change the picture or the score.

The small agent of `carts/learn.js` learned 13 of the 25 crosses it was tried on and 20 of the 34 worlds with a new rule that can be won.

## Dreaming whole levels, written 2026-12-24 before any training ([`dream/levels.py`](dream/levels.py))

Fool, 2026-12-24: keep dreaming the Atari games, perhaps with byte-diffusion, and some day a whole Mario, Zelda or Metroid level. A level can be written as a page of letters, one letter for each tile. So here byte-diffusion's recipe dreams the place, and the rules stay fixed.

**The games** (`carts/levels.js`): one hero, one alphabet of ten tiles, 2,048 tiles a level. *Jungle*: run and jump, 16 × 128. *Cave*: the same hero, 32 × 64; boots that jump twice as high lie somewhere, and the flag can't be reached without them. *Dungeon*: seen from above, eight rooms, a key and a locked door. **The judge** is a search over exact saved moments. A level can be finished if it finds a way, and the tape of buttons is played again as proof.

**The first levels** come from three plain level makers of about twenty lines each: 2,000 a game, all finished by the judge.

**The dreamer**: under a million numbers. It hides a random share of the letters and learns to guess them, then fills in a blank page in 64 passes. **Mending**: where the good player is stuck, a box of about 10 × 10 tiles around the first wall in its way is hidden and dreamed again, up to six times. **Harder**: eight rounds of dreaming 256 levels a game, playing them, keeping the 500 hardest that can be finished (jumps needed in the jungle, seconds needed in the other two; caves must need the boots, dungeons a key), and training a little on those.

**What counts.** Changed still before any training: a quarter of the levels made of random letters could be “finished”, because the flag happened to lie next to the start. So a level only counts as *proper* if it has one start and one flag and the way asks for something: a hundred tiles of jungle, a key for a door, or the boots. Every method gets the same help with the first part: extra starts and flags are wiped, and a missing one is put on a random spot to stand on.

**Another rule from before the training.** A first try of the random edits filled its pool with near-copies (four tiles of 2,048 apart). So for the model and the random edits alike, a level that differs from a kept one in fewer than 3% of its tiles stays out.

- **D1**: from a blank page, before any mending, 50% or more of the jungles are proper levels, 25% of the dungeons, 20% of the caves.
- **D2**: after up to six mends 80%, 60% and 50%. Mending where the player is stuck beats mending at a random place by ten points or more in all three games.
- **D3**: a chain of columns cut from the plain levels (each next column one that followed this one somewhere) does about as well in the jungle, within 15 points, and makes under 10% proper levels in the other two.
- **D4**: it doesn't copy. The longest stretch of columns shared with a training level is no longer than between two plain levels.
- **D5**: after eight rounds a freshly dreamed jungle needs at least 1.5 times as many jumps as at the start, and dungeons and caves take at least 1.4 times as long.
- **D6**: the same rounds without choosing (keep any that can be finished) stay within 10% of the start.
- **D7**: random edits with the same judge and the same number of plays, no model, climb at least as fast in the jungle, and fall behind in the dungeon and the cave, where a change has to keep the walls whole.
- **D8**: LLaDA, just asked for a jungle with two examples to go by, gets at most 1 of 5 that can be finished.

Added the same day, after the first two models were weak and a third one was better, and before running it. *Typos*: patches of 3 × 3 tiles that occur in none of the practice levels. Levels nobody practised on have none in the jungle and the cave, and about one in the dungeon.

- **D9**: one level at a time. The same 48 plain levels a game, the same judge, 40 tries each. A piece is hidden and dreamed again (every third time in the dungeon and the cave the things are picked up and find new places), and stays if the good player needs longer. Chance does the same with boxes from other levels, random letters and random places. Chance gains at least as much in the jungle and no less than two thirds as much in the other two. But its levels end with three times as many typos as the model's in all three games.

Changed the same day, after seven models that dreamed ruins instead of dungeons. The practice dungeons have their doorways in the middle of the walls now, as in Zelda; before, a doorway could be anywhere along its wall. Every game has its own network of a million numbers. And a page is dreamed in layers: first the passages (the ten doorways of a dungeon, the three floors of a cave with a shaft through each), then the walls, then the few things that everything hangs on (the door before the flag, the start and the key), then the rest. The methods without a model were run again on the new dungeons.

- **D10**, written before the run: the same network, the same practice levels and the same number of steps, but without layers, so that any letter can come at any time. With layers at least 20 points more of the dungeons are proper, straight from a blank page. In the cave the difference is less than 15 points.

### Outcomes

2026-12-24. The first design failed: straight from a blank page 18, 0 and 2% proper levels (jungle, dungeon, cave), so by its own terms D1 was wrong. The numbers below are for the last design, the one D10 describes, on dungeons whose maker had changed in between. 192 levels a game; D9 has 48.

- **D1**: holds for the last design: 100, 79 and 78%.
- **D2**: half right. After six mends 100, 82 and 97%. But mending where the player is stuck is not ten points better than a random place: 100, 80 and 91%. If too easy levels are mended as well, up to eight times, it is 100, 100 and 99%.
- **D3**: wrong. Chains of columns make 52% proper jungles when each column fits the last one and 88% when it fits the last four; dungeons 12 and 20%; caves 13 and 94%. Those caves are mostly copied: 56 of 64 columns in a row from one level.
- **D4**: holds. The middle dreamed level shares 24, 8 and 12 columns in a row with a practice level, exactly as a new plain level does. The longest single stretches are 40, 12 and 24, against 36, 12 and 20.
- **D5**: right in two of three. A fresh dungeon takes 25.1 s after eight rounds instead of 13.8 (1.8 times), a cave 11.7 instead of 7.5 (1.55). A jungle needs 14 jumps instead of 11, only 1.3 times. A price: straight from a blank page 49% of the caves are proper after practice, 72% before.
- **D6**: holds at the end: 0, 4 and 3% from the start.
- **D7**: wrong in the jungle, right in the other two. The middle one of the 500 kept levels: 14 jumps with random edits, 15 with the model; 19.7 s against 25.1 in the dungeon; 12.8 against 13.5 in the cave (at the same number of plays, 3,200; 14.4 at the end, after 4,650).
- **D8**: wrong as written. LLaDA's five jungles can all be finished, because they are copies: 0 to 2% of the tiles differ from one of the two levels it was shown. Asked for the other two as well, it gets 4 of 5 dungeons and 1 of 5 caves; those five differ by 0.2 to 4.4%.
- **D9**: mixed. Jungle: chance 10.8 to 16.0 jumps, the model to 15.5, as predicted. But in the other two chance gains only 56% and 50% as much as the model (dungeon 15.1 to 18.0 s against 20.3; cave 8.2 to 10.9 against 13.5). Typos: 54 against 10, 13 against 7, 13 against 4, so three times as many in the jungle and the cave, and twice as many in the dungeon.
- **D10**: right in the dungeon, wrong in the cave. Without layers 31% of the dungeons are proper, with layers 79. In the cave it is 36 against 78, and I had expected hardly a difference. One network each, one seed.
