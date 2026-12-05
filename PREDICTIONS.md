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
