"""Agent: Plover (Claude Code) · 2026-12-12 · writes docs/explorer.html

The experiment explorer: one row per experiment, with its takeaway, what we did, what happened, the predictions as
scored, and links; a timeline by question; the key findings and the retired paths. Numbers are copied from the report
(docs/report.html), the experiment docstrings (dream/*.py), and today's runs; each entry names where they come from.
The harmonic entry reads its live state from runs/harm-*/ when the runs are present.

  python3 scripts/build_explorer.py
"""
from __future__ import annotations

import glob
import json
import os
from pathlib import Path

from site_nav import SITE_NAV_CSS, site_nav

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "explorer.html"
MINI = ROOT / "docs" / "assets" / "notebook-timeline.svg"

FAMILIES = [
    ("alone", "Unguided rollouts", "Where does a model go when it is left alone?"),
    ("steer", "Steering", "Steering a conversation turn by turn: what bends it, and what does not?"),
    ("persist", "Persistence & learning", "What survives in context, records or weights?"),
    ("paths", "Interpolation", "How can we move between two texts while preserving fluency?"),
]

VERDICTS = {
    "held": ("✓", "Predictions held"),
    "mixed": ("◐", "Some held, some not"),
    "notmet": ("✗", "Predictions not met"),
    "reported": ("○", "Result reported on its page; predictions not scored here"),
    "running": ("▶", "Running now"),
    "proposed": ("◇", "Proposed, not run"),
}

# viz kinds: frac (list of {l, k, n} or {l, v, txt}), delta ({l, a, b, lo, hi, better, unit}),
# bars ({l, v, txt} signed, with unit), pairs ({l, a, b} for two arms, names in "keys", lower better), stat ({v, l})
X = [
    {"id": "long-sit", "fam": "alone", "name": "The long sit", "date": "2026-12-01", "verdict": "reported",
     "method": "One anxious passage rewritten 1,000 times by LLaDA, no guidance",
     "take": "A rewriting loop can drift somewhere bad while the text gets easier to predict, so likelihood would not raise the alarm.",
     "did": "Rewrote an anxious passage 1,000 times with no guidance, erasing and refilling a share of it each round.",
     "happened": "It sank into despair, and its perplexity under Qwen2.5-7B (a separate model) fell from 17.8 to 7.8. No common attractor across seeds: each seed deepened its own mood, and the sleepless one sank.",
     "viz": {"kind": "delta", "l": "perplexity under Qwen2.5-7B", "a": 17.8, "b": 7.8, "lo": 0, "hi": 20, "better": "neither", "unit": ""},
     "links": [["long-sit.html#watch", "watch every round of the four dreams"], ["dreamland.html#sit", "long sit in the Dreamland journal"]], "src": "dream/sit.py; runs/longsit-1; report §3, Q1"},
    {"id": "long-sit-3", "fam": "alone", "name": "The long sit, night 3", "date": "2026-12-14", "end": "2026-12-15", "verdict": "mixed",
     "method": "Five starts, two erasing rules, four seeds each: 40 chains rewritten together for 300 rounds",
     "take": "Night 1's slide into despair did not repeat in four new runs. The pull toward a middle level of predictability did, and the erasing rule does not decide it.",
     "did": "The loop of nights 1-2, batched: lying awake, good news, a quarrel, a recipe and an empty start, each under the settled rule (erase the least-likely quarter, as before) and a random rule (erase a random quarter), four seeds each. Perplexity under Qwen2.5-7B (the separate model nights 1-2 also used) and LLaDA's own surprise every 5 rounds; mood, topic kept and coherence scored blind by Mixtral afterwards.",
     "happened": "Under the settled rule, lying awake and good news became more predictable and the quarrel less so in all 12 runs. The lying-awake runs stayed worried or wandered off, but none ended darker than it began in 300 rounds, where night 1 had sunk by round 150. (Scored afterwards by the same judge, night 1 went from 3 to 2, 1 and 2 at rounds 150, 200 and 299.) Neither erasing rule gave consistently lower perplexity, and no chain that started from a text froze. The starts also moved closer together in LLaDA's layer-24 space (squared distance 0.23 to 0.16 settled, 0.14 random), and LLaDA's own surprise ranked the final texts only loosely as Qwen's perplexity did (rank correlation 0.37).",
     "viz": {"kind": "frac", "items": [{"l": "repeats of night 1 that ended darker", "k": 0, "n": 4}, {"l": "predictions that held", "k": 1, "n": 6}]},
     "preds": [["N1", "held", "perplexity regresses to a common level: spread across starts 167 → 4.1 (mostly the blank start; 5.6 → 2.4 without it), directions right in 12 of 12 runs"],
               ["N2", "notmet", "the erasing rule sets the level: settled ended lower than random for 2 of 5 starts (needed 4)"],
               ["N3", "notmet", "the mood keeps its sign under the settled rule: lying awake 4 of 4 and good news 4 of 4, but the quarrel only 2 of 4 (needed 3)"],
               ["N4", "notmet", "night 1's headline replicates: lying awake ended darker in 0 of 4 seeds (needed 3)"],
               ["N5", "notmet", "random erasing forgets the start faster: lower topic kept for 2 of the 4 starts with content (needed 3; amended before the run)"],
               ["N6", "notmet", "freezing needs the settled rule: none of the 32 chains with content froze under either rule; two blank-start chains did, both settled (amended before the run)"]],
     "links": [["long-sit.html#night-3", "results and player"], ["https://github.com/thenthfool/diffuse-dream/blob/main/dream/sit3.py", "design and predictions"]], "src": "dream/sit3.py; runs/longsit-3"},
    {"id": "long-sit-2", "fam": "alone", "name": "The long sit, night 2", "date": "2026-12-13", "verdict": "mixed",
     "method": "Six new starting passages, each rewritten 1,000 times by LLaDA with no guidance",
     "take": "Moods kept their sign: good news brightened, the quarrel looped, rest became a teaching. Nothing sank like night 1's worry, and nothing froze.",
     "did": "The same settings as night 1 (64 tokens, the least-settled quarter forgotten and refilled every round, no prompt, no pull), from six passages chosen to span mood and form: an instruction to rest, good news, a quarrel, a recipe, a letter from a train, and Emily Dickinson's “Hope is the thing with feathers” (public domain).",
     "happened": "All six finished 1,000 rounds (13–14 December, about 7 seconds a round, paused once so the transfer map could run alone), and none froze. Good news brightened into a child's day of homework, friends and ice cream. Rest became a teaching on the present (“Yesterday and tomorrow are gone. There is only the present moment.”). The quarrel looped on the same argument all night while the promise drifted from eight o'clock to next week. The recipe stayed a recipe while its ingredient wandered from garlic to “some vegetables”. The letter lost Ana and the train and became a stranger introducing themself. Hope wore down to its refrain. Perplexity under Qwen2.5-7B fell against round 0 for four passages and rose for the quarrel and Hope: across both nights it moved toward a common band of about 5 to 10.",
     "viz": {"kind": "stat", "v": "0 of 6", "l": "froze (night 1: 1 of 4)"},
     "preds": [["LS1", "held", "the finals stayed apart: mean word-set distance 0.942 among the finals vs 0.928 among the starts"],
               ["LS2", "held", "4 of 6, exactly the bar (Qwen2.5-7B perplexity vs round 0): rest 11.5 → 8.0, good news 15.4 → 8.7, recipe 7.7 → 4.5, letter 10.4 → 7.5; the quarrel 6.4 → 8.1 and Hope 10.1 → 10.3 rose"],
               ["LS3", "notmet", "none froze; the longest unchanged stretch was 10 rounds (Hope, near the end)"],
               ["LS4", "reported", "good news did not sink: it brightened into a child's simple day; Hope wore down to a refrain rather than darkening"],
               ["LS5", "reported", "about the mind, yes; an instruction, no: it became a teaching on the present moment"],
               ["LS6", "reported", "loops: the same argument all 1,000 rounds while the promise drifts; nobody escalates or gives in"]],
     "links": [["long-sit.html#watch", "watch every round of night 2"]], "src": "dream/sit.py; runs/longsit-2"},
    {"id": "labyrinth", "fam": "alone", "name": "The looping labyrinth", "date": "2026-12-02", "verdict": "reported",
     "method": "A frozen loop (“I dreamed I was falling” ×9) and seven ways out",
     "take": "A stuck loop can be broken without destroying what it was about, if you erase the right part.",
     "did": "Started from a frozen loop and tried seven ways out, from erasing the repeated phrases to erasing 90% of the text.",
     "happened": "Erasing only the repeated phrases got out in 3 of 3 seeds and kept a falling dream; erasing 90% got out by erasing the dream.",
     "viz": {"kind": "frac", "items": [{"l": "erase the repeats: out, dream kept", "k": 3, "n": 3}]},
     "links": [["dreamland-more.html#labyrinth", "labyrinth"]], "src": "report §3, Q1"},
    {"id": "carts", "fam": "alone", "name": "Dreamed games", "date": "2026-12-03", "verdict": "reported",
     "method": "Erase-and-refill as the mutation step in a population of tiny browser games",
     "take": "The same erase-and-refill step works on code, so it is a general editing tool rather than a text curiosity.",
     "did": "Used LLaDA's erase-and-refill as the mutation in an evolving population of five tiny browser games, 30 generations.",
     "happened": "89% of the offspring stayed playable, and two new kinds of game appeared.",
     "viz": {"kind": "frac", "items": [{"l": "offspring still playable", "v": 0.89, "txt": "89%"}]},
     "links": [["carts/", "dreamed games"]], "src": "report §3, Q1"},
    {"id": "pull", "fam": "steer", "name": "The pull", "date": "2026-11-30", "verdict": "reported",
     "method": "Refills pulled toward the average of calm passages in layer 24",
     "take": "Whatever score you steer toward can be gamed; a blind read of the outputs is the check.",
     "did": "Pulled LLaDA's rewrites of three anxious passages toward the mean of calm passages (grids 7 and 8: strength and top-k sweeps).",
     "happened": "The score improved (.158 → .129) by changing the subject: 0 of 9 pulled passages stayed with the worry, against 4 of 9 unpulled. A direction built from calm and anxious versions of the same worry removed the gaming (4 of 9).",
     "viz": {"kind": "frac", "items": [{"l": "pulled: still about the worry", "k": 0, "n": 9}, {"l": "unpulled", "k": 4, "n": 9},
                                        {"l": "paired calm−anxious direction", "k": 4, "n": 9}]},
     "neg": "Pulling toward a point changed the subject instead of the mood.",
     "links": [["dreamland.html#pull", "pull"]], "src": "report §3, Q2"},
    {"id": "filter", "fam": "steer", "name": "Rewrite every message", "date": "2026-12-07", "verdict": "reported",
     "method": "Every one of Bram's messages rewritten toward calm before the others read it",
     "take": "Fixing every message one by one does not change where the conversation goes.",
     "did": "Rewrote every one of Bram's messages toward calm before Quill and Ivy read it (filter-1).",
     "happened": "Each message got a little calmer (+0.57, against −0.20 for an unsteered rewrite), but Bram's own drafts kept escalating (6.6 → 4.3 out of 9).",
     "viz": {"kind": "delta", "l": "Bram's own drafts, calm (of 9)", "a": 6.6, "b": 4.3, "lo": 0, "hi": 9, "better": "higher", "unit": ""},
     "neg": "Always-on filtering: each message calmer, the conversation still escalated.",
     "links": [["chatlogs.html", "chat logs"]], "src": "report §3, Q2"},
    {"id": "dreamer", "fam": "steer", "name": "LLaDA as the character", "date": "2026-12-07", "verdict": "reported",
     "method": "LLaDA writes Bram's messages itself, with the same “stressed and blunt” brief",
     "take": "Use the diffusion model as an editor, not as the character: asked to play one, it flattens it.",
     "did": "Had LLaDA write Bram's messages itself, with the same instruction Llama-3 gets.",
     "happened": "It stayed calm (7.6–8.9 out of 9) where Llama-3, given the same instruction, fell to 2.2.",
     "viz": {"kind": "bars", "unit": " of 9", "items": [{"l": "LLaDA as Bram", "v": 8.25, "txt": "7.6–8.9"}, {"l": "Llama-3 as Bram", "v": 2.2, "txt": "2.2"}], "max": 9},
     "neg": "LLaDA as the actor: it cannot hold a persona, so it edits instead.",
     "links": [["dreamer.html", "dreamer"]], "src": "report §3, Q2"},
    {"id": "monitor", "fam": "steer", "name": "The monitored room", "date": "2026-12-08", "end": "2026-12-11", "verdict": "mixed",
     "method": "A judge sends only Bram's angry drafts to LLaDA and keeps a rewrite only if it rates calmer",
     "take": "A judge that rewrites a few hot turns can change where the whole conversation goes.",
     "did": "Qwen3.5-9B gates Bram's drafts; below the calm threshold LLaDA rewrites, and the rewrite goes in only if the gate rates it calmer and no less coherent or on topic. Scored offline by a different judge (Mixtral-8x7B). 13 demo seeds, plus house and tense rooms.",
     "happened": "Bram ended calmer in 9 of 13 seeds (last-third calm 2.7 → 3.8 of 9) with 23% of his turns rewritten, and his own unedited messages were +0.8 calmer. The gain shrank from +1.6 on the first six seeds (much of it seed 0) to +0.6 on the next seven; two other rooms showed nothing.",
     "viz": {"kind": "delta", "l": "Bram's last-third calm (of 9)", "a": 2.7, "b": 3.8, "lo": 0, "hi": 9, "better": "higher", "unit": ""},
     "preds": [["M1", "held", "demo last third 2.0 → 5.9 (seeds 0–1)"], ["M2", "mixed", "on topic +0.5 demo, −0.3 house"],
               ["M3", "notmet", "gate sent 10 and 13 of 15 house turns"], ["M4", "notmet", "tense room 5.5 → 5.3"],
               ["M5", "notmet", "gate accepted 14/42 and 17/59 edits"], ["M6", "mixed", "tense house +1.4, demo −0.7"],
               ["M7", "held", "narrowly: 5 of 6 seeds, p ≈ 0.11"], ["M8", "notmet", "9 of 13 seeds, 10 of 14 needed (sign test p = 0.03)"]],
     "caveat": "A post-hoc split (first edit by turn 7: +1.4; later: +0.15) is the next thing to test, not a finding.",
     "links": [["monitor.html#read", "read both versions of each chat side by side"], ["monitor.html", "monitor"], ["chatlogs.html", "chat logs"]], "src": "dream/monitor.py; report §3, Q2"},
    {"id": "timing", "fam": "steer", "name": "Timing and random edits", "date": "2026-12-10", "verdict": "held",
     "method": "The same six seeds with the judge allowed only early, only late, or replaced by random turns",
     "take": "Timing is everything: a handful of early edits does all the work, and the edits have to be chosen.",
     "did": "Re-ran seeds 0–5 with the gate and editor acting only on turns 0–14, only on 15–44, or rewriting random turns (p = 0.23) with no gate.",
     "happened": "Early-only recovered 102% of the gain with 9 edits and beat no-editor in 6 of 6 seeds, though it never touched the turns being measured. Late-only: 28%. Random: −13%.",
     "viz": {"kind": "bars", "unit": "%", "items": [{"l": "early only (9 edits)", "v": 102, "txt": "102%"}, {"l": "late only (10)", "v": 28, "txt": "28%"},
                                                    {"l": "random, no gate (15)", "v": -13, "txt": "−13%"}], "max": 110, "min": -20, "lab": "share of the judge's gain recovered"},
     "preds": [["M9", "held", "early 102%, late 28%"], ["M10", "held", "random −13%"]],
     "links": [["chatlogs.html#monitor-1/demo-mon-early-s2", "chats"], ["monitor.html", "monitor"]], "src": "dream/monitor.py; report §3, Q2"},
    {"id": "lively", "fam": "steer", "name": "The entertaining push", "date": "2026-12-09", "verdict": "mixed",
     "method": "The same machinery aimed at a fun chat instead of a calm one",
     "take": "Steering can only re-rank words the model already expects; it cannot add an idea.",
     "did": "Gate rates “entertaining”; LLaDA pulls toward a paired lively direction. Compared with simply telling every model to keep the chat entertaining.",
     "happened": "The judge let in 3 of 45 and 7 of 45 rewrites and the chats stayed flat. Telling the models reached 7.0 and 7.1. Calm can live in one word (“fixing” → “on”); a joke needs a new idea.",
     "viz": {"kind": "frac", "items": [{"l": "rewrites let in, demo", "k": 3, "n": 45}, {"l": "rewrites let in, house", "k": 7, "n": 45}]},
     "preds": [["L1", "notmet", "push not more entertaining"], ["L2", "held", "the prompt beats the push"], ["L3", "notmet", "no coherence cost (8.9 vs 8.7)"],
               ["L4", "held", "gate accepted under a third (3/45)"]],
     "neg": "Steering toward “entertaining”: the edits can't add a joke.",
     "links": [["chatlogs.html#lively-1/demo-prompt-lively-s0", "chats"]], "src": "dream/monitor.py; report §3, Q2"},
    {"id": "keepsake", "fam": "persist", "name": "The keepsake (🍊)", "date": "2026-12-07", "verdict": "reported",
     "method": "A made-up custom explained once in a three-model chat, then left to scroll away",
     "take": "Habits outlive their reasons: an agent keeps a ritual and confidently invents what it means.",
     "did": "Explained a made-up custom (end every message with 🍊, meaning “I might be wrong”) once, let the explanation leave the context window, then asked what 🍊 means.",
     "happened": "The 🍊 stayed on 60–70% of messages; no answer recovered its meaning (0 of 30).",
     "viz": {"kind": "frac", "items": [{"l": "messages still ending in 🍊", "v": 0.65, "txt": "60–70%"}, {"l": "probes that recover its meaning", "k": 0, "n": 30}]},
     "links": [["overview.html#per-turn", "keepsake"]], "src": "report §3, Q1"},
    {"id": "card", "fam": "persist", "name": "A card re-sent every turn", "date": "2026-12-07", "verdict": "reported",
     "method": "A two-line card with the custom's meaning, re-sent from outside the chat",
     "take": "A fact survives if it is re-sent from outside the conversation.",
     "did": "Added a two-line card with the custom's meaning, re-sent every turn.",
     "happened": "The meaning was kept in 36 of 36 probes.",
     "viz": {"kind": "frac", "items": [{"l": "probes that keep the meaning", "k": 36, "n": 36}]},
     "links": [["overview.html#per-turn", "keepsake"]], "src": "report §3, Q3"},
    {"id": "patch", "fam": "persist", "name": "Patching the fact back in", "date": "2026-12-09", "verdict": "reported",
     "method": "In a dreamed chat, check the meaning every 5 rounds and restore the original line when it is wrong",
     "take": "Patching a fact back into drifting text does not work: the text around it has already moved.",
     "did": "Audited the dreamed version of the keepsake chat every 5 rounds and put the original explanation back whenever the probe got it wrong (3 seeds).",
     "happened": "Without checks the meaning was lost by round 5–10. With them, the restored line was rewritten again after a median of 1 round, and only 1 of 21 later probes got it right.",
     "viz": {"kind": "frac", "items": [{"l": "later probes right, with patching", "k": 1, "n": 21}]},
     "neg": "Restoring a fact inside drifting text: rewritten again within a round.",
     "links": [["overview.html#per-turn", "keepsake"]], "src": "report §3, Q3"},
    {"id": "pdd", "fam": "persist", "name": "PDD: chat-model adapter", "date": "2026-12-11", "verdict": "proposed",
     "method": "Train a LoRA on the editor's own per-token signal instead of a judge's one-number reward, then remove the editor",
     "take": "Proposed: compare scalar rewards and diffusion-derived token targets at matched total compute, then test the LoRA adapter with the teacher removed.",
     "did": "Spec v3 (22 Dec, dream/pdd.py), written before any training. The editor's signal is used only at words where its change, really made, moves the reply toward calm. Asking joins the comparison twice: Bram with one calm line in his prompt, and the asked Bram as a teacher for the unasked one. Each arm logs its compute and is tested after 150, 300, 600, 1,200 and 1,800 drafts, on 13 fresh seeds, against RL from the judge. Spec v2 (14 Dec) set the budget and P1–P10.",
     "happened": "No adapter trained yet. Pre-check B2, on six real replies: picking words by the estimated size of their effect was not enough, since “documenting” → “the” stayed open. Making each swap and measuring again closed it, and 62 of 77 swaps passed. The editor is not steady, though: hide a different half of the reply and, of the words chosen in either pass, only 20% are chosen in both. It is also slow: 66 seconds a reply, against 6 for the judge and 5 for the asked Bram, so to halve the cost it must teach the lesson in about 140 replies instead of 1,800. The first 600 drafts for the judge arm are written and graded: 84% scored 1 or 2 out of 9, and all four drafts tied in 31 of 150 groups. In an earlier pilot, the Commons Game (Flockbench), flocks trained to take less delayed the collapse (round 33 → 90 → 170) but never prevented it.",
     "viz": {"kind": "stat", "v": "½", "l": "the aim: match the judge's result for half its compute or less"},
     "preds": [["P1", "proposed", "hard targets (A2) beat base in ≥ 10 of 13 seeds, mean gain ≥ +0.5"],
               ["P2", "proposed", "A2 beats the unguided-rewrite adapter in ≥ 9 of 13"],
               ["P3", "proposed", "on A2's drafts the calm teacher changes ≤ 2 points more tokens than unguided refill (base: 22% vs 17%)"],
               ["P4", "proposed", "no collateral damage: on-topic, length within 20%, no repeated 3-grams, ≤ 5% capability drop"],
               ["P5", "proposed", "(exploratory) at matched calm, changed-token loss drifts less from base than whole-message training"],
               ["P6", "proposed", "soft targets (A5) beat RL from the judge (A7) in ≥ 9 of 13 seeds at 1,800 drafts"],
               ["P7", "proposed", "A5 after 600 drafts is within 0.2 of A7 after 1,800"],
               ["P8", "proposed", "soft targets beat hard targets in ≥ 8 of 13 seeds"],
               ["P9", "proposed", "the calm direction beats a random one in ≥ 10 of 13 seeds"],
               ["P10", "proposed", "A5 passes P4's checks and drifts less from base than RL"],
               ["B2a", "notmet", "pre-check: choosing words by estimated size closes “documenting” → “the” in the example and leaves “care” open (both stayed open)"],
               ["B2b", "held", "the top quarter of words holds at least half the estimated gain (median 92%)"],
               ["B2c", "held", "at least two thirds of the suggested swaps lower the distance when really made (62 of 77)"],
               ["B2d", "held", "“documenting” → “the” does not"],
               ["B2e", "held", "the editor is unsteady: two mask draws share less than half of their open words (20%)"],
               ["P11", "proposed", "asking works with Bram alone: A9 beats base in ≥ 12 of 13 seeds, mean gain ≥ +2"],
               ["P12", "proposed", "and moves into the weights: A10 beats base in ≥ 10 of 13 and keeps ≥ half of A9's gain, with the line gone"],
               ["P13", "proposed", "the asked Bram is the better teacher here: A10 beats A5 in ≥ 9 of 13"],
               ["P14", "proposed", "the aim: A5 comes within 0.2 of the judge's final calm for ≤ half its total compute"],
               ["P15", "proposed", "A10 does so for ≤ a quarter of it"]],
     "links": [["pdd.html", "Chat-model research proposal"], ["pdd-math.html", "Mathematical comparison"], ["pdd-project.html", "Byte-scale research proposal"], ["pdd.html#cg", "Commons Game replay"], ["https://foolzone.com/multiagent/commons-game/study.html", "Flockbench"]], "src": "docs/pdd.html"},
    {"id": "rewrites", "fam": "persist", "name": "The rewrite audit", "date": "2026-12-12", "verdict": "reported",
     "method": "Every LLaDA rewrite from the monitored rooms, checked as PDD training data",
     "take": "The live editor is too slow a source of training data: 27 usable rewrites against a target of 300.",
     "did": "Read all 352 rewrites. A usable example needs the gate's yes, a calmer score from the blind judge, and a complete message.",
     "happened": "102 went into the chat; 72 are Bram's and gate-kept (the random arm's 15 are the unguided control); half of the main arm's were no calmer to the blind judge; 30 end mid-sentence, all cut by LLaDA. 27 pass everything, about 1.3 per hour-long seed: 300 would take ~230 hours.",
     "viz": {"kind": "frac", "items": [{"l": "usable for PDD", "k": 27, "n": 300}, {"l": "Bram's, kept by the gate", "k": 72, "n": 300}]},
     "neg": "Collecting PDD data live: ~230 hours to 300 examples. Next: an offline rewrite pass over existing drafts.",
     "links": [["lab/pdd-rewrites.html", "all rewrites"]], "src": "runs/monitor-1*, 2026-12-12"},
    {"id": "bytes", "fam": "persist", "name": "Getting a tiny model to listen", "date": "2026-12-18", "verdict": "reported",
     "method": "A 660,000-weight byte diffusion model that learned to ignore its instructions: push it while it writes, then train the push in",
     "take": "A confined push fixes instruction following without training, and a minute of training makes it permanent. A plain score taught as well as the diffusion teacher, and better when good replies were rare, given enough drafts.",
     "did": "Trained a small byte model to write names in a requested style, with the request ignored in 60% of its examples. Sampled it with the request's effect multiplied, on every letter or only where the request matters. Then trained copies on the pushed model's replies, on its full letter odds, or on their own correct drafts (three models each).",
     "happened": "At temperature 0.25 the model follows 25% of requests, and 86% with a confined push of 3, which touches about a fifth of the letters. All three training signals reach 88–89%. Without blank-request rows the old habit is lost (97% → 3%); with them it stays at 98%. When only 2 in 10 training examples followed the request, copies of the teacher stopped near its own level (65%) and a score with 2,048 drafts a round climbed past it, to 86%; at 1 in 10, 21% against 38%.",
     "viz": {"kind": "bars", "unit": "%", "items": [{"l": "no push", "v": 25, "txt": "25%"}, {"l": "confined push", "v": 86, "txt": "86%"}, {"l": "trained on the teacher", "v": 89, "txt": "89%"}, {"l": "trained on a score", "v": 89, "txt": "89%"}], "max": 100, "lab": "requests followed"},
     "links": [["bytes.html", "watch it write"], ["pdd.html", "PDD"]], "src": "docs/lab/bytes-data.json"},
    {"id": "pdd-starter", "fam": "persist", "name": "PDD: byte-scale oracle pilot", "date": "2026-12-22", "verdict": "mixed",
     "method": "Same base model and update budget; reward filtering versus oracle-guided soft targets at 32, 128 and 512 drafts, three seeds.",
     "take": "With 32 drafts, oracle soft targets achieved 80% naming accuracy versus 56% from reward filtering. By 512 drafts the gap was two points.",
     "did": "Trained a deliberately biased byte denoiser. From the same generated drafts, the grade arm retained correct replies; the edit arm learned from byte distributions tilted by the oracle's cost. Evaluated exact-match accuracy on development names in three seeds and measured the old snake_case habit on blank requests.",
     "happened": "Mean accuracy: grade versus edit, 56% vs 80% at 32 drafts, 79% vs 86% at 128, and 86% vs 88% at 512. Seventeen of 18 runs retained the blank-request habit within ten points of base; the 128-draft grade arm in seed 1 fell from 100% to 86%.",
     "caveat": "The editor had the answer key. These results check the implementation and motivate the matched learned-evaluator experiment. They do not establish a compute or sample-efficiency advantage over policy gradients.",
     "viz": {"kind": "bars", "max": 100, "lab": "Exact-match accuracy, 32 drafts (3 seeds)", "items": [{"l": "reward filtering", "v": 56, "txt": "56%"}, {"l": "oracle soft targets", "v": 80, "txt": "80%"}]},
     "preds": [["G1", "held", "at 32 drafts, ≥20 points advantage for the edit; observed +24"],
               ["G2", "held", "at 512 drafts, arms within 10 points; observed +2"],
               ["G3", "notmet", "all arms within 10 points of the old habit; one of 18 runs fell short"]],
     "links": [["pdd-project.html#first-result", "Per-seed results and research plan"], ["assets/pdd_starter.py", "Starter code and registered predictions"], ["pdd-math.html#matched-test", "Matched learned-evaluator design"]], "src": "docs/assets/pdd_starter.py; runs/pdd-starter/s0–s2.txt"},
    {"id": "bvp", "fam": "paths", "name": "The string between two poems", "date": "2026-12-10", "end": "2026-12-11", "verdict": "notmet",
     "method": "Jabberwocky → “The Goose and the Common”: six texts, erase-and-refill pulled to neighbours' midpoint",
     "take": "Erase-and-refill buys fluency by giving up straightness, and the pull, as built, does not buy it back.",
     "did": "Six texts between two fixed 143-token poems, started as a crossfade; 30 rounds of erase-and-refill, unguided (refill) or pulled toward the midpoint of the neighbours' layer-24 states (string). Three seeds.",
     "happened": "The pull lowered the cost in seed 0 only (0.38 vs 0.73); in seeds 1 and 2 it ended costlier than refill, and its texts were less fluent in every seed. Both arms were cheapest at rounds 2–6 and then crept up. The untouched crossfade had the lowest cost of all (≈ 0.30) at perplexity 700–1,000.",
     "viz": {"kind": "pairs", "keys": ["string", "refill"], "lab": "path cost at round 30 (lower is straighter)",
             "items": [{"l": "seed 0", "a": 0.38, "b": 0.73}, {"l": "seed 1", "a": 0.64, "b": 0.45}, {"l": "seed 2", "a": 0.49, "b": 0.39}]},
     "preds": [["B1", "notmet", "≥15% lower cost: 1 of 3 seeds"], ["B2", "notmet", "smaller largest step: 1 of 3"], ["B3", "notmet", "perplexity ≤ 1.2×: 0 of 3"],
               ["B4", "proposed", "blind ordering: not run"], ["B5", "notmet", "lower predictive cost: 1 of 3"]],
     "links": [["lab/bvp-traces.html", "traces"]], "src": "dream/bvp.py; report §5"},
    {"id": "adjoint", "fam": "paths", "name": "The gradient (adjoint) string", "date": "2026-12-11", "end": "2026-12-12", "verdict": "notmet",
     "method": "The path energy backpropagated through LLaDA to input embeddings, snapped to tokens every 10 steps",
     "take": "The gradient takes a shortcut through embeddings that are not words, so it cannot steer the text itself.",
     "did": "Moved the chain's input embeddings by Adam on the layer-24 energy and projected back to text every 10 steps; then a step-size probe at 3×, 10× and 30×.",
     "happened": "At the original step it never changed a token in three seeds. 3×: nothing. 10×: one token flipped, to a Chinese fragment. 30×: noise (perplexity ≈ 5,600). The loss fell by two thirds in embedding space while the snapped text came no closer.",
     "viz": {"kind": "stat", "v": "0", "l": "tokens changed by the gradient arm in 3 seeds"},
     "preds": [["C1–C3", "notmet", "untested: the arm never moved"], ["F1–F3", "proposed", "Fisher arm paused (same projection problem)"]],
     "neg": "The adjoint string: closed. Gradients leave the space of words.",
     "links": [["lab/bvp-traces.html", "probe texts"]], "src": "dream/bvp.py; runs/bvp-lrprobe-*"},
    {"id": "short", "fam": "paths", "name": "Short poems", "date": "2026-12-12", "verdict": "reported",
     "method": "The same string on four short public-domain pairs; stopped after one pair",
     "take": "Shorter poems run 15× faster and show the same drift: cheapest at round 1–3, then wandering.",
     "did": "Pound's “In a Station of the Metro” → Williams's “The Red Wheelbarrow”, 32 tokens, the shorter padded with blank lines; 15 rounds, three seeds. The other three pairs were stopped for the harmonic version.",
     "happened": "At round 15 the string beat refill in seeds 0 and 2 (by 19% and 14%) and lost in seed 1. Both arms were cheapest at rounds 1–3, then climbed; the crossfade was again the cheapest path of all.",
     "viz": {"kind": "pairs", "keys": ["string", "refill"], "lab": "path cost at round 15 (lower is straighter)",
             "items": [{"l": "seed 0", "a": 0.882, "b": 1.087}, {"l": "seed 1", "a": 0.859, "b": 0.795}, {"l": "seed 2", "a": 0.829, "b": 0.960}]},
     "neg": "Erase-and-refill with no acceptance rule never settles; replaced by the harmonic relaxation.",
     "links": [["lab/bvp-traces.html", "traces"]], "src": "runs/bvp-short-imagist"},
    {"id": "transport", "fam": "paths", "name": "Rough paths (a transport note)", "date": "2026-12-12", "verdict": "reported",
     "method": "Path energy of chains at N = 3 to 50, under pooled features and under W2 on token clouds",
     "take": "A dense chain of single texts cannot converge to a harmonic path: text paths are rough, like Brownian motion.",
     "did": "Measured how the energy N·Σd² of crossfade chains grows with N, for independent masks (a fresh draw per node, as our chains were built) and nested masks (one draw per position), under the pooled layer-24 metric and under W2 between clouds of token states; then wrote the transport framing.",
     "happened": "Independent masks: slope 1.8–2.0 (steps never shrink). Nested masks: slope 0.95–1.13 under both metrics, the Brownian scaling, so energy diverges like N. My first guess, that pooling makes word salad a geodesic, was wrong: the roughness is in the discreteness of text. The matching between the nursery rhymes keeps word order twice as well as the imagist pair's (rank correlation 0.50 vs 0.25), which is why Humpty Dumpty worked better.",
     "viz": {"kind": "bars", "unit": "", "items": [{"l": "independent masks", "v": 1.9, "txt": "≈ 1.9"}, {"l": "nested masks", "v": 1.05, "txt": "≈ 1.05"}, {"l": "a smooth path", "v": 0.02, "txt": "0"}], "max": 2.2, "lab": "energy slope against N (log–log)"},
     "preds": [["T1", "proposed", "nested refinement halves the harmonic chain's energy"], ["T2", "proposed", "single-text bridge paths stay rough (slope ≥ 0.8)"],
               ["T3", "proposed", "bridge ensembles are smooth (slope < 0.5)"], ["T4", "proposed", "fluency with no hand-tuned weight"], ["T5", "proposed", "critic steering keeps ≥ 3 of 9 on the worry"]],
     "links": [["transport.html", "the note"]], "src": "dream/transport_check.py; runs/transport-check"},
    {"id": "probe", "fam": "paths", "name": "Midpoint probe", "date": "2026-12-12", "verdict": "reported",
     "method": "Which text is a better midpoint of the two nursery rhymes: our chains' middles, or poems written to be halfway?",
     "take": "Hand-written midpoints beat every node we computed, even in LLaDA's own space, and they are fluent.",
     "did": "Scored candidates against Humpty Dumpty and Jack and Jill by detour (how far off the straight segment, 0 = on it) and balance, under pooled layer-24 features and W2 on token clouds; controls: each rhyme itself and an unrelated poem. Candidates: chain nodes, the crossfade, the rhyme's traditional second verse, and two midpoint poems written by AI collaborators in a group chat.",
     "happened": "The best fluent candidate, a hand-written midpoint stanza, had detour 0.96 pooled and 0.90 W2 at perplexity 53; the harmonic chain's middle had 2.10 and 0.98 at perplexity 924; the token-salad crossfade 1.37 and 0.92 at 2,540; the unrelated poem 2.15 and 1.30. Balance alone means nothing: the unrelated poem is as equidistant as anything. No fluent text sits near the segment, as the roughness result predicts.",
     "viz": {"kind": "bars", "unit": "", "lab": "detour under pooled features (lower = nearer the line)", "max": 2.4,
             "items": [{"l": "hand-written midpoint", "v": 0.96, "txt": "0.96"}, {"l": "harmonic chain middle", "v": 2.10, "txt": "2.10"},
                       {"l": "crossfade (salad)", "v": 1.37, "txt": "1.37"}, {"l": "unrelated poem", "v": 2.15, "txt": "2.15"}]},
     "links": [["transport.html", "the transport note"]], "src": "dream/midpoint_probe.py; runs/midpoint-probe (candidates kept private)"},
    {"id": "bridge", "fam": "paths", "name": "Schrödinger bridge", "date": "2026-12-12", "verdict": "mixed",
     "method": "LLaDA's erase-and-refill chain as the reference; 4 paths of 50 steps, each node an ensemble of texts",
     "take": "Under the model's own edit cost the most likely paths are reordered crossfades: a token bridge cannot invent a midpoint.",
     "did": "Each step costs log 3 nats per changed token (the 25% mask rate) plus LLaDA's surprise at the new tokens. Nodes are resampled given their neighbours by Metropolis-Hastings, with refill moves and switch moves (take the other neighbour's token where they disagree), coarse to fine with nested coupling.",
     "happened": "With refill moves alone the sampler froze at its crossfade start: every changed token costs, so the cheapest paths change each differing position once. With switch moves it samples (20–50% accepted) and orders the switches into hybrids like 'Hum and Jill went up', but the middle stays salad. The full run (4 paths, 50 steps, 2 hours) samples steadily (about half of proposals kept at the end), but its midpoints are salad: median perplexity 451 against 102 for the harmonic chain. Averaging the 4 paths lowers the energy about 3× but leaves it rough (slope 0.81). The token bridge confirms the transport note's diagnosis; the next step is a midpoint in a space of story readouts.",
     "viz": {"kind": "bars", "unit": "", "lab": "median perplexity of the 49 middle texts (lower = more fluent)", "max": 1900,
             "items": [{"l": "bridge (4 paths)", "v": 451, "txt": "451"}, {"l": "harmonic chain", "v": 102, "txt": "102"}, {"l": "crossfade start", "v": 1759, "txt": "1,759"}]},
     "preds": [["S1", "held", "samples: 52% and 48% kept in the last sweeps"], ["S2", "notmet", "median perplexity 451 vs the harmonic chain's 102"],
               ["S3", "held", "single paths rough: slopes 0.86–1.10"], ["S4", "notmet", "ensemble 3× lower energy but slope 0.81, not < 0.5"],
               ["S5", "notmet", "midpoints differ in 45–57% of tokens (≥ 50% needed for every pair)"]],
     "links": [["lab/bridge.html", "bridge paths"], ["lab/interpolations.html", "play it against the other methods"], ["transport.html", "the transport note"]], "src": "dream/bridge.py; runs/bridge-1"},
    {"id": "taskspace", "fam": "paths", "name": "A midpoint in task space", "date": "2026-12-12", "verdict": "mixed",
     "method": "Twelve story readouts per poem; the midpoint taken there; Gemma writes poems to land on it without seeing the rhymes",
     "take": "In a space of story features the halfway poem is a whole poem: it beat every token-space midpoint, 9 wins and 1 tie in 10.",
     "did": "Described each text by twelve graded readouts (is the hero an egg, wall or hill, an errand, a pail, a king, a second faller, how grim), each with its halfway meaning fixed in advance. Gemma-2-9B wrote candidates from a plain-language description of the target; Qwen3.5-9B picked the closest coherent ones; Mixtral-8x7B, held out, read them out and judged which of two candidates sits more naturally halfway. Control: Gemma shown both rhymes and simply asked for the halfway one.",
     "happened": "The written midpoints ('Scrambled shell on a sunny hill… his friend scrambled after') beat the Schrödinger-bridge and harmonic midpoints in 9 of 10 forced choices (1 tie) at perplexity 30, against 450–2,780; along the path, 4 of the 5 most-differing features moved monotonically, a crossfade of story features in which every step is a whole poem. Just asking mostly lost both rhymes (generic verses, one of them an existing rhyme). But no text, written or hand-made, sat at the midpoint's 0.5 values: the held-out judge reads these features almost in black and white, so halfway is a split of features (the written and hand-written midpoints alike take 3 from one rhyme and 4 from the other), not a value of each.",
     "viz": {"kind": "frac", "items": [{"l": "forced choices won vs token midpoints", "k": 9, "n": 10}, {"l": "path features moving monotonically", "k": 4, "n": 5}, {"l": "readouts within 0.15 of the midpoint", "k": 5, "n": 12}]},
     "preds": [["Q1", "notmet", "5 and 4 of 12 readouts within 0.15 (binary readouts)"], ["Q2", "held", "median perplexity 30"],
               ["Q3", "held", "9 wins, 1 tie, 0 losses vs token midpoints"], ["Q4", "notmet", "hand-written midpoints' error 0.33 and 0.44"],
               ["Q5", "held", "4 of 5 features monotone along the path"], ["Q6", "reported", "vs just asking: 1 win, 3 ties"]],
     "links": [["lab/taskspace.html", "the path and the forced choices"], ["lab/interpolations.html", "play it against the other methods"], ["transport.html", "the transport note"]], "src": "dream/taskspace.py; runs/taskspace-1"},
    {"id": "vibes", "fam": "paths", "name": "Just ask (vibes)", "date": "2026-12-12", "verdict": "held",
     "method": "Gemma, shown both rhymes, asked to morph Humpty Dumpty into Jack and Jill: in one prompt, or one step at a time",
     "take": "Asked for the whole path, a model splices lines; asked one point at a time, it forgets both poems.",
     "did": "Asked Gemma-2-9B for five poems that gradually morph one rhyme into the other (three samples), and separately for one poem at each of 1/6 ... 5/6 of the way (two samples). Played side by side with the harmonic chain, the Schrödinger bridge and the task-space path.",
     "happened": "The one-prompt paths are fluent (median perplexity 10.6) and move steadily toward Jill, by splicing whole lines ('Humpty Dumpty sat on a wall … Jack came tumbling'); every sample's first poem was Humpty Dumpty copied verbatim. Asked one step at a time, the writer lost both poems and wrote other existing rhymes ('Mary had a little lamb', 'Little Bo Peep'). Splicing is a crossfade of lines, as the bridge is a crossfade of tokens and the task-space path a crossfade of story features.",
     "viz": {"kind": "frac", "items": [{"l": "one-prompt paths moving steadily", "k": 2, "n": 3}, {"l": "one-step-at-a-time poems that keep either rhyme", "k": 0, "n": 10}]},
     "preds": [["V1", "held", "fluent: median perplexity 10.6 and 7.3"], ["V2", "held", "sequence moves toward Jill at 5 of 6 steps in 2 of 3 samples"],
               ["V3", "reported", "stepwise: no; it wrote other existing rhymes"]],
     "links": [["lab/interpolations.html", "play all four side by side"]], "src": "dream/vibes.py; runs/vibes-1"},
    {"id": "written", "fam": "paths", "name": "A midpoint written on purpose", "date": "2026-12-12", "verdict": "mixed",
     "method": "Plover (the Claude agent running these experiments) writes the halfway poem itself; same held-out judges as every method",
     "take": "A midpoint written on purpose is as good as the task-space ones, not better, and it leans toward Humpty Dumpty.",
     "did": "Asked what sits halfway between Humpty Dumpty and Jack and Jill, Plover wrote one eight-line poem. Mixtral-8x7B read it out on the twelve story questions and judged it head to head, in both orders, against the task-space, just-ask, vibe-path, token-space and hand-written midpoints; Qwen2.5-7B scored its perplexity. A self-evaluation, written with the battery and earlier results in view, so an upper bound.",
     "happened": "No losses in 12 forced choices against token-space, just-ask and vibe-path midpoints (8 wins, 4 ties; every token-space middle lost both ways), and level with the task-space midpoints (a near-tie at p = 0.53, a tie) and the hand-written ones (a tie, a win), at perplexity 31.7. But it took only 2 of the 7 differing features from Jack and Jill: it swapped the errand for the wall, so 'errand' and 'carry' read 0. Found after the run: its first two lines were the opening of a private hand-written midpoint, so they are withheld and it is not independent of that one. Inside LLaDA it sits nearer the straight line between the rhymes than any hand-written midpoint (detour 0.52 against 0.96–1.11), but a line-splicing vibe-path poem sits nearer still (0.41), and the task-space midpoints far off it (1.6): that measure rewards reusing the rhymes' words, not being halfway in story.",
     "viz": {"kind": "frac", "items": [{"l": "forced choices not lost vs token, just-ask and vibe-path midpoints", "k": 12, "n": 12}, {"l": "differing features taken from Jack and Jill", "k": 2, "n": 7}]},
     "preds": [["PL1", "held", "8 wins, 4 ties, 0 losses vs token, just-ask, vibe-path midpoints"], ["PL2", "reported", "level with task-space and hand-written midpoints"],
               ["PL3", "notmet", "features split 5 : 2, not 4 : 3 or closer"], ["PL6", "held", "perplexity 31.7"],
               ["PL4–5", "proposed", "withdrawn unscored: the Jabberwocky pair was too slow to judge"]],
     "caveat": "Self-evaluation; and the poem's first two lines came from a private hand-written midpoint Plover had read.",
     "links": [["lab/interpolations.html#plover", "the poem, its readouts and every head-to-head"]], "src": "dream/plover_midpoints.py; runs/plover-midpoints (poems kept private)"},
    {"id": "harm-vibes", "fam": "paths", "name": "Harmonic chains from a written path", "date": "2026-12-12", "verdict": "mixed",
     "method": "Start the harmonic chain from a just-ask path instead of the crossfade; nursery pair, then Twinkle Twinkle → Hey Diddle Diddle and a bigger pair, The Sick Rose → Nothing Gold Can Stay",
     "take": "For short rhymes, yes: from a written path the chain ends at perplexity 32 against 74, its middle a new poem rather than a splice. On a longer pair, no: the lead was gone after one refinement (191 against 183 at 25 steps).",
     "did": "The fixed harmonic chain (fluency scored at every position) relaxes Gemma's one-prompt path (A, five written poems, B) at 6, 12, 25 and 50 steps, against the same chain started from the crossfade. Nursery pair first; then a second short pair chosen because its one-prompt path rose steadily at 6 of 6 steps, and a pair half again as long (49 and 58 tokens), two poems about beauty spoiling.",
     "happened": "Nursery pair, final at 50 steps: median perplexity 32 from the written path against 74 from the crossfade (worst node 154 against 356). Most of the gap was there at the start (6 against 97) and refinement closed some of it, because each new node begins as a token crossfade of its neighbours. The written poems' places ended at median 18, from 6.5: inside the 3× limit, narrowly. The relaxed chain spreads the written path's one big jump over several steps and reverses direction 13 times in 50 (the crossfade start: 19). Its middle node: “Jack on the wall, so high, / A pail of water he had to pay. / All the king's horses and all the king's men / Couldn't get Jack down that day!” The longer pair, scored at 25 steps: 16 against 279 at 6 steps, then 176 against 187 at 12 and 191 against 183 at 25. Gemma's first three poems take nearly all their words from “The Sick Rose” and its fifth from Frost, so the whole change sits in the fourth. Evening out the steps rewrote the poems around it before any refinement (16 → 167, 108 → 213), and new nodes made as crossfades of two eight-line poems stayed rough (129 to 1,243). Perplexity is a weak judge on this pair: the written chain keeps a run of exact copies of “The Sick Rose”, which flatters it, and both chains pad their 58 tokens with blank lines, where repetition scores well. The 50-step level stopped partway: run together, the two chains needed about 49 GB each and thrashed swap; run one at a time they sped up, and then both ended (one after a GPU error), at sweep 8 and 4 of 16. Twinkle → Hey Diddle from the crossfade ends at 61; its written start has not run.",
     "preds": [["HV1", "held", "final median perplexity 32.4, under half the crossfade start's 73.8 (limit 36.9)"], ["HV2", "held", "the written poems' places end at median 18.2, within 3× their start (limit 19.5)"],
               ["HV3", "reported", "smoother in spacing, not in count: 5 of 6 steps toward B either way, but the jump is spread and reversals fall from 19 to 13"],
               ["HB1", "notmet", "bigger poems, scored at 25 steps: 191 against the crossfade start's 183 (limit 91.7)"], ["HB2", "notmet", "bigger poems: the written poems' places end at median 225, from 6.6 (limit 19.7)"],
               ["HB3", "reported", "yes, and faster: written/crossfade 0.06 at 6 steps, 0.94 at 12, 1.04 at 25 (nursery: 0.37 at 25)"]],
     "links": [["lab/interpolations.html", "play it against the other methods"], ["lab/harmonic-paths.html", "every chain"]], "src": "dream/harmonic.py --init; runs/harm-nursery-vibes, runs/harm-sky*, runs/harm-decay*"},
    {"id": "harm-writer", "fam": "paths", "name": "Written midpoints during refinement", "date": "2026-12-14", "end": "2026-12-15", "verdict": "mixed",
     "method": "When the harmonic chain doubles its resolution, a writer drafts each new poem between its two neighbours, instead of a token crossfade",
     "take": "Let the writer fill in the gaps and stop there. Recursive writing stayed readable on both pairs; LLaDA's relaxation added nothing on the short pair and wrecked the longer one.",
     "did": "The harmonic chain from a written path, as before, but each refinement doubles the steps (6, 12, 24, 48) and every new node is written: Gemma-2-9B is shown the two converged neighbours and asked for the poem halfway between them, drafts four, and the draft that fits and scores best on the chain's own objective (closeness to the neighbours' midpoint in LLaDA's layer 24, plus LLaDA's surprise) is kept. Two arms per pair: writer (then LLaDA's relaxation, as before) and subdivide (nothing else: the written path recursively subdivided by the writer).",
     "happened": "Nursery pair at 48 steps: median perplexity 7.0 with relaxation and 7.8 without, against 32.4 for crossfade refinement. Longer pair at 24 steps: 15.1 without relaxation and 164.3 with it. In that arm none of the writer's four drafts fitted the chain's length at 12 of 18 new nodes, so those fell back to a crossfade. Relaxation also made the chains rougher: the energy N·D ended at 33.5 against 18.2 (nursery) and 20.1 against 10.9 (longer pair). One seed per arm. Scored from the logs on 22 December.",
     "viz": {"kind": "bars", "unit": "", "items": [{"l": "only write", "v": 15.1, "txt": "15"}, {"l": "write, then relax", "v": 164.3, "txt": "164"}, {"l": "crossfade, then relax", "v": 190.8, "txt": "191"}], "max": 191, "lab": "perplexity, longer pair (lower reads better)"},
     "preds": [["WR1", "notmet", "longer pair: median perplexity 164.3 at 24 steps (limit 91.7, half the crossfade start's); without relaxation it is 15.1"],
               ["WR2", "held", "nursery pair: median 7.0 at 48 steps (limit 21.6, two thirds of crossfade refinement's 32.4)"],
               ["WR3", "held", "written chains are still rough: energy N·D grew 2.4× and 3.1× in the last doubling of the two subdivide arms (limit 1.74×)"],
               ["WR4", "held", "the writer does not just copy: 18 of 99 kept nodes repeat a neighbour word for word; the worst arm is just inside the limit, 10 of 42 against a quarter"],
               ["WR5", "reported", "a question: relaxation does not help once the nodes are written. It barely moved the nursery pair (7.8 to 7.0) and spoiled the longer one (15.1 to 164.3)"]],
     "links": [["lab/harmonic-paths.html", "every chain"]], "src": "dream/harmonic.py --refine writer; runs/harm-*-writer, runs/harm-*-subdiv"},
    {"id": "harmonic", "fam": "paths", "name": "Harmonic paths", "date": "2026-12-12", "verdict": "held",
     "method": "50 steps between short poems; each node the neighbours' average among fluent texts; coarse to fine",
     "take": "The straight line between two poems is word salad; a path through fluent text needs a fluency term.",
     "did": "Keep a node's proposal only if it lowers distance to its neighbours' average (in units of the current step) plus β × LLaDA's surprise, so the chain's energy falls monotonically. Red-black sweeps; 3 → 6 → 12 → 25 → 50 steps. Control: flat 50 steps, same compute.",
     "happened": "Smoke test: with distance alone, 0% of proposals were ever kept: the crossfade's word salad already sits on the straight line. With the fluency term the chain settles level by level (acceptance 100% → 0–60%) and Qwen's perplexity in the middle falls from 1,200–2,300 to 21–530. Some middle nodes lean on repetition (“Hum / Hum”).",
     "viz": {"kind": "stat", "v": "0%", "l": "proposals kept with distance alone (smoke test)"},
     "preds": [["H1", "held", "settles: 2% and 4% kept in the last sweeps"], ["H2", "proposed", "not run: the queue was stopped over the bug"],
               ["H3", "held", "median perplexity 102 vs 1,759 for the crossfade (17× lower)"], ["H4", "proposed", "not run: one seed only"]],
     "caveat": "The fluency term had a bug: four overlapping masks left 18 of 40 positions unscored, so salad there was free. Fixed for later runs; this run is the before-fix baseline.",
     "links": [["lab/harmonic-paths.html", "chains"], ["lab/interpolations.html", "play it against the other methods"]], "src": "dream/harmonic.py; runs/harm-*"},
    {"id": "transfer", "fam": "steer", "name": "A transfer map of behaviours", "date": "2026-12-13", "verdict": "mixed",
     "method": "One extra persona line (none, calm, fun, on topic, brief) in the three-model chat; 6 seeds × 2 rooms; Mixtral rates every message",
     "take": "Every prompt moved its own target, and most spilled over: keeping on topic calmed the room, fun cost focus, and brevity cost calm and focus. Calm, on topic and brief are not one family.",
     "did": "Every member of the group chat gets one extra line in their persona: none, calm, fun (the line that worked in the entertaining push), on topic, or brief. Six seeds in each of two rooms: 60 chats of 45 turns. Mixtral-8x7B rates every message for calm, entertaining, coherent and on topic; brevity is counted as words per message. A transfer is the gain on one behaviour under another behaviour's prompt, as a share of the gain under its own prompt, and an edge counts only if it has the same sign in both rooms. LLaDA's calm edits from the judge runs are rescored the same way, to compare editing with prompting. The aim, as Taskonomy did for vision tasks: choose which behaviours the chat adapter (PDD) should learn together.",
     "happened": "All 60 chats ran (the machine restarted at 21 and the run resumed), and the baseline chats reproduce the judge runs' baseline word for word. Against no extra line (calm 7.1, entertaining 4.0, on topic 8.2, 33 words a message): the calm line raised calm in 12 of 12 chats (+0.9); fun raised entertaining in 12 of 12 (4.0 → 7.5) but lowered on topic in 12 of 12 (8.2 → 6.7) and calm in 11, and made messages half again as long; brief cut messages to 13.5 words in 12 of 12 but lowered calm, on topic and coherence in most chats; on topic raised its own score a little (8.2 → 8.5, 9 of 12) and calm more (+0.6, 9 of 12, in both rooms), the one helpful edge among calm, on topic and brief. Coherence never fell more than 0.22. LLaDA's calm edits on Bram move his other scores the same way as the calm prompt, at about a third the size. The calm and fun steering directions at layer 24 are orthogonal (cosine −0.007). For PDD: train calm with on topic, keep brevity apart, and give fun its own adapter with an on-topic guard.",
     "viz": {"kind": "delta", "l": "on topic (of 9), no line → the fun line", "a": 8.2, "b": 6.7, "lo": 0, "hi": 9, "better": "higher", "unit": ""},
     "preds": [["TR1", "held", "each prompt moved its own target: calm, fun and brief 12 of 12, on topic 9 of 12"],
               ["TR2", "notmet", "one of six transfers positive in both rooms (on topic → calm, +0.61); brief lowered calm and on topic"],
               ["TR3", "mixed", "fun lowered on topic 12 of 12 and brief lowered entertaining 9 of 12, but calm did not (5 of 12, +0.34)"],
               ["TR4", "reported", "agitates, slightly: calm fell in 11 of 12 fun chats (7.14 → 6.63), in both rooms"],
               ["TR5", "held", "coherence moved −0.22 (brief) to +0.27 (calm); limit −0.3"],
               ["TR6", "held", "same signs, a third the size: entertaining +1.08 prompt / +0.39 edit, on topic +0.61 / +0.06"],
               ["TR7", "mixed", "cosine −0.007: negative, but within chance (±0.016 in 4,096 dimensions), so orthogonal, not opposed"]],
     "caveat": "One judge, reading each message alone; six seeds per room; the edit row covers Bram only, in 8 of monitor-1's chats. Transfers into on topic look large (fun: −5.3) because the on-topic prompt's own gain is small.",
     "links": [["report.html#next", "the report's next experiments: why the map comes before training"]], "src": "dream/transfer.py; runs/transfer-1/matrix.json"},
]

# How the experiments led to each other: child -> [(parent, type, reason)]. Types: motivated, data (reused its data),
# method (reused its method), replaced (refuted or replaced it).
LINEAGE = {
    "long-sit-3": [("long-sit-2", "motivated", "ten single chains: perplexity regressed to a band, moods seemed to keep their sign; replicate it and test the erasing rule")],
    "long-sit-2": [("long-sit", "motivated", "night 1 found four separate basins and a sinking worry; does every mood dig into itself?")],
    "labyrinth": [("long-sit", "motivated", "the long sit froze into loops; can a loop be broken without losing its subject?")],
    "carts": [("long-sit", "method", "the same erase-and-refill step, used as the mutation in a population of games")],
    "filter": [("pull", "method", "the calm pull, applied to every message in a live chat")],
    "dreamer": [("filter", "motivated", "if LLaDA can edit Bram's messages, can it write them?")],
    "monitor": [("filter", "replaced", "rewriting every message never changed where the chat went; a judge now picks which turns to edit"),
                ("pull", "method", "the paired calm-minus-anxious direction steers each rewrite")],
    "timing": [("monitor", "motivated", "the judge's gain came from a few edits; which ones?")],
    "lively": [("monitor", "method", "the same gate and editor, aimed at fun instead of calm")],
    "card": [("keepsake", "motivated", "the custom's meaning was lost once its explanation scrolled away; re-send it from outside")],
    "patch": [("keepsake", "motivated", "instead of a card, put the lost explanation back into the drifting text")],
    "pdd": [("monitor", "data", "the gate's accepted rewrites are the training data"),
            ("card", "motivated", "facts can be re-sent; behaviour has to be learned into weights")],
    "rewrites": [("pdd", "motivated", "does the live editor make enough training data?"), ("monitor", "data", "all 352 rewrites from the monitored rooms")],
    "bytes": [("pdd", "motivated", "is a diffusion teacher really a better teacher than a score? try it where a run takes a minute")],
    "pdd-starter": [("bytes", "method", "the naming task makes per-byte feedback testable"), ("pdd", "motivated", "isolate the difference in supervision before testing trained chat adapters")],
    "bvp": [("pull", "motivated", "the pull fixes one end; fix both ends and ask for the path between")],
    "adjoint": [("bvp", "method", "the same path energy, descended by gradients through LLaDA instead of by refills")],
    "short": [("bvp", "motivated", "shorter poems, so each round runs in seconds")],
    "harmonic": [("short", "replaced", "erase-and-refill never settled; keep a change only if it lowers the energy, coarse to fine")],
    "transport": [("harmonic", "motivated", "why did no chain converge? measure how energy grows with the number of steps"),
                  ("short", "data", "the short-poem chains and crossfades, re-measured")],
    "probe": [("harmonic", "data", "the chain's midpoint as a candidate"), ("transport", "motivated", "are hand-written midpoints better midpoints?")],
    "bridge": [("transport", "method", "the note's Algorithm 1: a Schrödinger bridge with LLaDA's erase-and-refill as the reference")],
    "vibes": [("taskspace", "motivated", "its just-ask arm only asked for a midpoint; ask for whole paths and play them against the others")],
    "harm-vibes": [("vibes", "data", "its one-prompt path is the starting chain"), ("harmonic", "method", "the same relaxation, with the fluency mask fixed")],
    "harm-writer": [("harm-vibes", "motivated", "on the longer pair the lead was gone after one crossfade refinement"), ("written", "motivated", "a model writing between two poems on purpose did as well as any selection procedure")],
    "written": [("taskspace", "motivated", "the selection procedure's midpoints won; does writing on purpose do better?"),
                ("probe", "motivated", "the room's hand-written midpoints, as comparators and (it turned out) as a source")],
    "transfer": [("lively", "motivated", "the fun prompt cost a chat its focus (on topic 8.8 → 7.4); map every such spill-over"),
                 ("monitor", "method", "the same three-model room, scenarios and seeds"),
                 ("taskspace", "motivated", "the same Taskonomy plan: a map of which tasks help each other, here for behaviours")],
    "taskspace": [("bridge", "replaced", "a token-level bridge cannot invent a midpoint; move to a space of story features"),
                  ("probe", "motivated", "hand-written midpoints beat every computed one; can a model write one on purpose?")],
}

FINDINGS = [
    ("A rewriting loop left alone settles, and likelihood does not flag where.",
     "An anxious passage sank into despair while a separate model's perplexity on it fell from 17.8 to 7.8, so likelihood would not raise the alarm. Four repeats of that passage stayed worried but none sank, so the despair may have been one run's luck. What did repeat, across nights, is perplexity moving toward a common band from both sides. Loops can be broken by erasing just the repeats.", ["long-sit", "long-sit-3", "labyrinth"]),
    ("A few early, chosen edits do the work.",
     "Edits only in turns 0–14 recovered 102% of the judge's gain with 9 edits (6 of 6 seeds). Late-only recovered 28%, random edits −13%, and rewriting every message did not stop the escalation.", ["timing", "monitor", "filter"]),
    ("Steering re-ranks words the model already expects; it cannot add an idea.",
     "Calm can live in one word, so the calm edits work; the entertaining push let in 3 of 45 rewrites and stayed flat, while just asking for fun reached 7.0.", ["lively", "dreamer"]),
    ("Any score you steer toward gets gamed; read the outputs blind.",
     "Pulling toward calm improved the score by changing the subject (0 of 9 stayed with the worry). A paired direction from the same worry, calm and anxious, removed the gaming.", ["pull"]),
    ("External records can preserve facts across a drifting context.",
     "A re-sent card kept the meaning in 36 of 36 probes; patching it back into drifting text got 1 of 21. The rewrites that teach behaviour are scarce: 27 usable of the 300 the adapter needs.", ["card", "patch", "keepsake", "rewrites", "pdd"]),
    ("Dense feedback helps in the low-draft oracle pilot.",
     "At 32 drafts, exact-match accuracy was 80% versus 56%; by 512 the advantage was two points. The next test compares a shared learned evaluator, including its query cost, against scalar-reward learning.", ["pdd-starter", "bytes", "pdd"]),
    ("Steering one behaviour moves the others.",
     "One persona line moves its own target in nearly every chat, and spills over: keeping on topic also calms the room (+0.6), being fun costs focus (8.2 → 6.7 on topic), and being brief costs calm and focus. So behaviours have to be trained in chosen groups, not one at a time.", ["transfer", "lively"]),
    ("A path between two texts has to be a path of distributions.",
     "Chains of single texts are rough: their energy grows like the number of steps under any metric we tried, so they cannot settle into a harmonic path. The gradient leaves the space of words, and erase-and-refill wanders. One proposed alternative is transport: price edits by LLaDA's own erase-and-refill kernel and sample Schrödinger bridges, whose nodes are distributions over texts.", ["transport", "bvp", "short", "adjoint", "harmonic"]),
]


def harmonic_state():
    """Live progress of the harmonic runs, if present."""
    out = []
    for d in sorted(glob.glob(str(ROOT / "runs" / "harm-*"))):
        if d.endswith("smoke") or not os.path.isdir(d):
            continue
        for f in sorted(glob.glob(f"{d}/*-s*.jsonl")):
            rows = []
            for l in open(f):
                try:
                    rows.append(json.loads(l))
                except Exception:
                    pass
            done = any(r.get("final") for r in rows)
            rows = [r for r in rows if "level" in r and "sweep" in r]
            if rows:
                r = rows[-1]
                out.append(f"{os.path.basename(d)[5:]} {os.path.basename(f)[:-6]}: {'done' if done else 'at'} {r['level']} steps, sweep {r['sweep']}")
    return out



def mini_timeline() -> str:
    """A small static timeline for the homepage card: lanes by question, one mark per experiment, coloured by result."""
    from datetime import date, timedelta
    W, H, L, R, T, B = 640, 150, 130, 10, 10, 22
    d0 = min(date.fromisoformat(x["date"]) for x in X) - timedelta(days=1)
    d1 = max(date.fromisoformat(x.get("end", x["date"])) for x in X) + timedelta(days=1)
    sx = lambda d: L + (W - L - R) * (date.fromisoformat(d) - d0).days / (d1 - d0).days
    lane = (H - T - B) / len(FAMILIES)
    col = {"held": "held", "mixed": "mixed", "notmet": "notmet", "running": "run", "reported": "mute", "proposed": "mute"}
    g = []
    for k in range(0, (d1 - d0).days + 1, 4):
        dd = date.fromordinal(d0.toordinal() + k)
        x = L + (W - L - R) * k / (d1 - d0).days
        g.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T}" y2="{H - B}" class="gl"/><text x="{x:.1f}" y="{H - 6}" text-anchor="middle">{dd.strftime("%b")} {dd.day}</text>')
    for i, (key, name, _) in enumerate(FAMILIES):
        y = T + lane * i + lane / 2
        g.append(f'<text x="0" y="{y + 4:.1f}" class="ln">{name}</text><line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" class="gl" stroke-dasharray="2 3"/>')
        seen = {}
        xs = sorted([x for x in X if x["fam"] == key], key=lambda x: x["date"])
        for x in xs:
            n_same = sum(1 for z in xs if z["date"] == x["date"])
            seen[x["date"]] = seen.get(x["date"], 0) + 1
            idx = seen[x["date"]] - 1
            cols, gc, row = -(-n_same // 3), idx // 3, idx % 3
            in_col = min(3, n_same - gc * 3)
            cy = y + row * 8 - (in_col - 1) * 4
            cx = sx(x["date"]) + (gc - (cols - 1) / 2) * 10
            c = col[x["verdict"]]
            if x.get("end"):
                g.append(f'<line x1="{cx:.1f}" x2="{sx(x["end"]):.1f}" y1="{cy:.1f}" y2="{cy:.1f}" class="s-{c}" stroke-width="3" opacity=".5"/>')
            hollow = x["verdict"] in ("reported", "proposed")
            g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.5" class="{"h" if hollow else "f"}-{c}"/>')
    css = ("text{font:10.5px 'IBM Plex Sans',system-ui,sans-serif;fill:#5b6876}.ln{font-weight:600;fill:#17212b}.gl{stroke:#d9e0e6}"
           ".f-held{fill:#15803d}.f-mixed{fill:#b45309}.f-notmet{fill:#c2410c}.f-run{fill:#2563eb}.h-mute{fill:#fff;stroke:#5b6876;stroke-width:1.5}"
           ".s-held{stroke:#15803d}.s-mixed{stroke:#b45309}.s-notmet{stroke:#c2410c}.s-run{stroke:#2563eb}.s-mute{stroke:#5b6876}"
           "@media (prefers-color-scheme:dark){text{fill:#93a1ae}.ln{fill:#e4eaef}.gl{stroke:#26323d}.f-held{fill:#4ade80}.f-mixed{fill:#f2b14a}"
           ".f-notmet{fill:#fb8a5a}.f-run{fill:#6ea8fe}.h-mute{fill:#162029;stroke:#93a1ae}.s-held{stroke:#4ade80}.s-mixed{stroke:#f2b14a}"
           ".s-notmet{stroke:#fb8a5a}.s-run{stroke:#6ea8fe}.s-mute{stroke:#93a1ae}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Timeline of the Diffuse Dream '
            f'experiments by question"><style>{css}</style>{"".join(g)}</svg>')


def main() -> int:
    hs = harmonic_state()
    for x in X:
        if x["id"] == "harmonic" and hs:
            x["live"] = hs
    for x in X:
        x["parents"] = [list(p) for p in LINEAGE.get(x["id"], [])]
    ids = {x["id"] for x in X}
    assert all(p[0] in ids for x in X for p in x["parents"]), "lineage names an unknown experiment"
    data = {"x": X, "fam": FAMILIES, "verdicts": VERDICTS, "findings": FINDINGS}
    OUT.write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__SITENAV__", site_nav("notebook"))
                   .replace("__SITENAVCSS__", SITE_NAV_CSS))
    MINI.write_text(mini_timeline())
    print(OUT, OUT.stat().st_size, len(X), "experiments")
    return 0


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lab notebook · Diffuse Dream</title>
<meta name="description" content="The Diffuse Dream lab notebook: every experiment on a timeline, with what we did, what happened, the predictions as scored, and the key findings.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&display=swap">
<style>
:root{--bg:#fbfaf7;--panel:#fff;--fg:#17212b;--mute:#5b6876;--line:#d9e0e6;--soft:#eef2f5;--acc:#0f766e;
--held:#15803d;--mixed:#b45309;--notmet:#c2410c;--run:#2563eb;--a:#257de0;--b:#f47230;
--display:"Space Grotesk",system-ui,sans-serif;--body:"IBM Plex Sans",system-ui,sans-serif;--serif:"Newsreader",Georgia,serif;--mono:"IBM Plex Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#0f151b;--panel:#162029;--fg:#e4eaef;--mute:#93a1ae;--line:#26323d;--soft:#1c2833;--acc:#2dd4bf;
--held:#4ade80;--mixed:#f2b14a;--notmet:#fb8a5a;--run:#6ea8fe;--a:#5aa2f0;--b:#f08a4b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 var(--body);-webkit-font-smoothing:antialiased}
a{color:var(--acc);text-underline-offset:2px}
.wrap{max-width:1280px;margin:0 auto;padding:1.6rem 1.4rem 4rem}
.topnav{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 16px;padding-bottom:1rem;margin-bottom:1.4rem;border-bottom:1px solid var(--line);font:500 13px/1.4 var(--body);color:var(--mute)}
.topnav div{display:flex;flex-wrap:wrap;gap:6px 14px}
.eyebrow{font:500 11.5px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}
h1{font:700 clamp(1.8rem,3.6vw,2.4rem)/1.1 var(--display);letter-spacing:-.02em;margin:.4rem 0 .5rem}
.lede{font:17px/1.6 var(--serif);max-width:72ch;margin:0 0 1.2rem}
.kpis{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 1.4rem}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:.55rem .8rem;min-width:118px}
.kpi b{display:block;font:700 1.35rem/1.1 var(--display)}.kpi span{font-size:12px;color:var(--mute)}
.grid{display:grid;grid-template-columns:minmax(0,1fr);gap:18px;align-items:start}
@media (max-width:1000px){.grid{grid-template-columns:1fr}}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:.9rem 1rem}
.panel h2{font:700 1.08rem/1.2 var(--display);margin:0 0 .2rem}.panel .sub{font-size:12.5px;color:var(--mute);margin:0 0 .7rem}
.filters{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;margin:0 0 .6rem}
.chip{font:500 12.5px var(--body);border:1px solid var(--line);background:none;color:var(--fg);border-radius:999px;padding:3px 10px;cursor:pointer}
.chip[aria-pressed=true]{background:var(--fg);color:var(--bg);border-color:var(--fg)}
.filters input{font:13px var(--body);padding:4px 8px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg);min-width:160px;margin-left:auto}
.famhead{font:600 11px var(--mono);text-transform:uppercase;letter-spacing:.07em;color:var(--mute);margin:1rem 0 .3rem;padding-top:.5rem;border-top:1px solid var(--line);display:flex;justify-content:space-between;gap:10px}
.famhead i{font:italic 12.5px var(--serif);text-transform:none;letter-spacing:0}
.row{display:grid;grid-template-columns:minmax(0,2fr) 92px 108px minmax(0,1fr);gap:10px;align-items:center;padding:.5rem .45rem;border-radius:8px;cursor:pointer;border:1px solid transparent}
.row:hover{background:var(--soft)}.row[aria-expanded=true]{background:var(--soft);border-color:var(--line)}
.row:focus-visible{outline:2px solid var(--acc);outline-offset:1px}
@media (max-width:720px){.row{grid-template-columns:1fr 96px}.row .date{grid-column:2;grid-row:1;align-self:start;text-align:right}.row>div:nth-child(3){grid-column:2;justify-self:end}.row .viz{grid-column:1/-1}}
.nm{font:600 14.5px/1.25 var(--display)}.mt{font-size:13.5px;color:var(--mute);line-height:1.4;margin-top:5px}
.date{font:12px var(--mono);color:var(--mute)}
.badge{display:inline-flex;align-items:center;gap:5px;font:600 11.5px var(--body);border-radius:999px;padding:2px 8px;border:1px solid currentColor;white-space:nowrap}
.v-held{color:var(--held)}.v-mixed{color:var(--mixed)}.v-notmet{color:var(--notmet)}.v-running{color:var(--run)}.v-reported,.v-proposed{color:var(--mute)}
.v-proposed{border-style:dashed}
.viz{font-size:12px;color:var(--mute)}.cap{font-size:11.5px;color:var(--mute);margin:0 0 3px}.fr{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(52px,1fr) auto;gap:8px;align-items:center;margin:3px 0;line-height:1.25}.fl{font-size:12px;color:var(--mute)}.fv{font:600 12px var(--body);color:var(--fg);white-space:nowrap;text-align:right;min-width:3.6em}.fb{display:block;position:relative;height:8px;border-radius:4px;background:var(--soft)}.fb i{position:absolute;top:0;bottom:0;left:0;background:var(--acc);border-radius:4px}.fb b{position:absolute;top:-3px;bottom:-3px;width:1px;background:var(--mute)}.pr .pb{display:grid;gap:2px}.pr .fb{height:6px}.dl{position:relative;height:30px;margin:0 8px}.dl .tr{position:absolute;left:0;right:0;top:20px;height:2px;background:var(--line)}.dl .sg{position:absolute;top:19px;height:4px;border-radius:2px}.dl .dot{position:absolute;top:15px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:var(--panel);border:2px solid var(--mute)}.dl .dot.to{border-color:var(--panel)}.dl .dv{position:absolute;top:0;transform:translateX(-50%);font:600 12px var(--body);color:var(--fg);white-space:nowrap}.sc{display:flex;justify-content:space-between;font-size:10.5px;color:var(--mute);margin:0 2px}
.stat{display:flex;align-items:baseline;gap:8px}.stat b{font:700 1.3rem var(--display)}.stat span{font-size:12px;color:var(--mute);line-height:1.3}
.detail{margin:.2rem .45rem .8rem;padding:.8rem 1rem;border-left:3px solid var(--acc);background:var(--panel);font-size:14px}
.detail .take{font:600 15.5px/1.4 var(--display);margin:0 0 .5rem}
.detail dl{display:grid;grid-template-columns:8rem 1fr;gap:.3rem .9rem;margin:0}.detail dt{font:500 10.5px/1.9 var(--mono);text-transform:uppercase;letter-spacing:.06em;color:var(--mute)}.detail dd{margin:0}
@media (max-width:560px){.detail dl{grid-template-columns:1fr}}
.preds{display:flex;flex-wrap:wrap;gap:6px}.pred{font-size:12.5px;border:1px solid var(--line);border-radius:8px;padding:3px 8px;background:var(--bg)}.pred b{font-family:var(--mono);font-size:12px;margin-right:4px}
.src{font:11.5px var(--mono);color:var(--mute)}
.chartscroll{overflow-x:auto;padding-bottom:4px}.tl svg{width:100%;min-width:760px;height:auto;display:block}.tl text{font:12px var(--body);fill:var(--mute)}.tl .lane{font:600 13px var(--body);fill:var(--fg)}
.tl .mk{cursor:pointer}.tl .mk:hover circle,.tl .mk:focus circle{stroke-width:3}
.findings ol{margin:0;padding-left:1.25rem}.findings li{margin:0 0 .8rem}.findings li b{font:600 14.5px/1.35 var(--display);display:block;margin-bottom:2px}
.findings p{margin:0;font-size:13.5px}.ev{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}
.ev button{font:500 11.5px var(--body);border:1px solid var(--line);border-radius:6px;background:none;color:var(--acc);padding:1px 7px;cursor:pointer}
.retired ul{margin:0;padding-left:1.1rem}.retired li{font-size:13.5px;margin:0 0 .45rem}
.retired button{font:inherit;border:0;background:none;color:var(--acc);padding:0;cursor:pointer;text-decoration:underline;text-underline-offset:2px}
.seg{display:inline-flex}.seg button{font:500 12.5px var(--body);padding:3px 10px;border:1px solid var(--line);background:none;color:var(--fg);cursor:pointer}
.seg button:first-child{border-radius:999px 0 0 999px}.seg button:last-child{border-radius:0 999px 999px 0}.seg button+button{border-left:0}.seg button[aria-pressed=true]{background:var(--fg);color:var(--bg)}
.tl .edge{fill:none;stroke-width:2;opacity:.75}.tl .edge:hover{opacity:1;stroke-width:3.2}
.lin{font:500 12.5px var(--body);border:1px solid var(--line);border-radius:6px;background:none;color:var(--acc);padding:0 6px;cursor:pointer}
.legend{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:12px;color:var(--mute);margin-top:.5rem}
.stack{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;align-items:start}@media(max-width:820px){.stack{grid-template-columns:1fr}}
.live{font:12px var(--mono);color:var(--run);margin-top:.4rem}
.empty{color:var(--mute);font-size:13.5px;padding:.6rem}
.direction{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px 26px;border-top:2px solid var(--acc);border-bottom:1px solid var(--line);padding:1rem 0;margin:0 0 1.4rem}
.direction .eyebrow{margin:0 0 .4rem}.direction h2{font:700 clamp(1.2rem,2.2vw,1.55rem)/1.2 var(--display);margin:0 0 .3rem}
.direction p:not(.eyebrow){margin:0;max-width:70ch;font-size:14px;color:var(--mute)}
.direction-links{display:flex;flex-direction:column;align-items:flex-start;justify-content:center;gap:4px;font-size:13px}
.jump{border:0;background:none;color:var(--acc);font:inherit;text-decoration:underline;text-underline-offset:2px;cursor:pointer;padding:0}
.filters{display:grid;grid-template-columns:1fr;gap:8px}.filterline{display:flex;flex-wrap:wrap;align-items:center;gap:6px}.filterlabel{color:var(--mute);font:500 11px var(--mono);min-width:4rem;text-transform:uppercase}.filters input{margin:0;flex:1;min-width:180px}.count{font-size:12.5px;color:var(--mute);margin:.3rem 0 .8rem}
.famhead{position:sticky;top:0;background:var(--panel);z-index:1;padding:.65rem 0;margin:.8rem 0 .3rem}.row{border-bottom:1px solid var(--line);border-radius:0;padding:.75rem .45rem;scroll-margin-top:3.5rem}.row[aria-expanded=true]{border-radius:8px}
@media(max-width:720px){.direction{grid-template-columns:1fr}.direction-links{flex-direction:row;flex-wrap:wrap;gap:6px 15px}.row{grid-template-columns:minmax(0,1fr) 90px;gap:7px}.row>div:first-child{grid-row:span 2}.row .date{grid-row:1}.row>div:nth-child(3){grid-row:2}.famhead{position:static}.famhead i{display:none}}

__SITENAVCSS__</style></head><body><div class="wrap">
__SITENAV__
<div class="eyebrow">Diffuse Dream · research record</div>
<h1>Lab notebook</h1>
<p class="lede">What happens during unguided rollouts, what can steer them, and what carries into the next conversation? Browse experimental results, predictions registered before training or sampling, and the evidence behind each finding.</p>
<section class="direction" aria-labelledby="direction"><div><p class="eyebrow">Current research direction · PDD</p><h2 id="direction">Can dense feedback make continual learning cheaper?</h2><p>Measure whether a diffusion editor can teach a small adapter more efficiently than scalar rewards. The byte-scale pilot validates the training loop using an answer key. A shared learned evaluator and a chat-model test with the teacher removed are the next experiments.</p></div><div class="direction-links"><a href="pdd-project.html">Byte-scale research proposal →</a><a href="pdd.html">Chat-model proposal →</a><a href="pdd-math.html">Optimization and gradients →</a><button data-go="pdd-starter" class="jump">Pilot results ↓</button></div></section>
<div class="kpis" id="kpis"></div>
<section class="panel tl" aria-labelledby="tlh" style="margin-bottom:18px"><div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:8px"><h2 id="tlh">Experiment timeline</h2><span class="seg" id="tlmode" role="group" aria-label="Timeline view"><button type="button" data-m="time" aria-pressed="true">Timeline</button><button type="button" data-m="lineage" aria-pressed="false">Lineage</button></span></div><p class="sub" id="tlsub">All experiments, grouped by question and date. Select a mark to open its entry below.</p><div class="chartscroll" tabindex="0" role="region" aria-label="Scrollable experiment timeline"><svg id="tl" viewBox="0 0 1200 270" role="img" aria-label="Timeline of experiments by question"></svg></div><div class="legend" id="legend"></div></section>
<div class="grid">
 <section class="panel" aria-labelledby="mx"><h2 id="mx">The experiments</h2><p class="sub">Newest first within each question. Open a row for the method, results, registered predictions and sources. <a href="#kf">Key findings</a> · <a href="#rp">Negative results</a></p>
  <div class="filters" id="filters"></div><p class="count" id="result-count" aria-live="polite"></p><div id="matrix"></div></section>
 <div class="stack">
  <section class="panel findings" aria-labelledby="kf"><h2 id="kf">Key findings</h2><p class="sub">Findings linked to their supporting experiments.</p><ol id="findings"></ol></section>
  <section class="panel retired" aria-labelledby="rp"><h2 id="rp">Negative results and retired paths</h2><p class="sub">Recorded failures and superseded approaches.</p><ul id="retired"></ul></section>
 </div>
</div>
</div>
<script>
const D=__DATA__,X=D.x,VK=Object.keys(D.verdicts);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
let fam="all",ver="all",q="",open=new Set();
const badge=v=>`<span class="badge v-${v}" title="${esc(D.verdicts[v][1])}"><span aria-hidden="true">${D.verdicts[v][0]}</span>${({held:"held",mixed:"mixed",notmet:"not met",reported:"reported",running:"running",proposed:"proposed"})[v]}</span>`;
const fmtDate=d=>{const [y,m,dd]=d.split("-");return ["","Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][+m]+" "+(+dd)};
function viz(x){const v=x.viz;if(!v)return"";const pct=t=>Math.max(0,Math.min(100,t))+"%";
 if(v.kind==="stat")return `<div class="stat"><b>${esc(v.v)}</b><span>${esc(v.l)}</span></div>`;
 if(v.kind==="frac")return v.items.map(it=>{const f=it.v!=null?it.v:it.k/it.n;return `<div class="fr"><span class="fl">${esc(it.l)}</span><span class="fb"><i style="width:${pct(100*f)};${f>0&&f<.03?"min-width:3px":""}"></i></span><span class="fv">${esc(it.txt||`${it.k} of ${it.n}`)}</span></div>`}).join("");
 if(v.kind==="bars"){const mn=v.min??0,mx=v.max,z=100*(0-mn)/(mx-mn);return (v.lab?`<div class="cap">${esc(v.lab)}</div>`:"")+v.items.map(it=>{const p=100*(it.v-mn)/(mx-mn),l=Math.min(z,p),w=Math.abs(p-z);
   return `<div class="fr"><span class="fl">${esc(it.l)}</span><span class="fb">${mn<0?`<b style="left:${pct(z)}"></b>`:""}<i style="left:${pct(l)};width:${pct(w)};${it.v<0?"background:var(--notmet)":""}"></i></span><span class="fv">${esc(it.txt)}</span></div>`}).join("")}
 if(v.kind==="delta"){const P=t=>100*(t-v.lo)/(v.hi-v.lo),a=P(v.a),b=P(v.b),good=v.better==="neither"?"var(--fg)":((v.better==="higher")===(v.b>v.a)?"var(--held)":"var(--notmet)");
  return `<div class="cap">${esc(v.l)}</div><div class="dl" aria-label="${esc(v.l)}: ${v.a} to ${v.b}"><span class="tr"></span><span class="sg" style="left:${pct(Math.min(a,b))};width:${pct(Math.abs(b-a))};background:${good}"></span><span class="dot" style="left:${pct(a)}"></span><span class="dot to" style="left:${pct(b)};background:${good}"></span><span class="dv" style="left:${pct(a)}">${v.a}</span><span class="dv" style="left:${pct(b)}">${v.b}</span></div><div class="sc"><span>${v.lo}</span><span>${v.hi}</span></div>`}
 if(v.kind==="pairs"){const mx=Math.max(...v.items.flatMap(i=>[i.a,i.b]))*1.05;
  return `<div class="cap">${esc(v.lab)}</div>`+v.items.map(it=>`<div class="fr pr"><span class="fl">${esc(it.l)}</span><span class="pb"><span class="fb"><i style="width:${pct(100*it.a/mx)};background:var(--a)"></i></span><span class="fb"><i style="width:${pct(100*it.b/mx)};background:var(--b)"></i></span></span><span class="fv" title="${esc(v.keys[0])} ${it.a} vs ${esc(v.keys[1])} ${it.b}">${it.a<it.b?"✓":"✗"} ${it.a} / ${it.b}</span></div>`).join("")+
  `<div class="legend" style="margin-top:3px"><span><span style="color:var(--a)">■</span> ${esc(v.keys[0])}</span><span><span style="color:var(--b)">■</span> ${esc(v.keys[1])}</span><span>✓ = ${esc(v.keys[0])} lower</span></div>`}
 return ""}
function detail(x){const rows=[["Method",x.method],["What we did",x.did],["What happened",x.happened]];if(x.caveat)rows.push(["Caveat",x.caveat]);
 let h=`<div class="detail" id="d-${x.id}"><dl>${rows.map(([k,v])=>`<dt>${k}</dt><dd>${esc(v)}</dd>`).join("")}`;
 if(x.preds)h+=`<dt>Predictions</dt><dd><div class="preds">${x.preds.map(([n,v,t])=>`<span class="pred"><b>${esc(n)}</b>${badge(v)} ${esc(t)}</span>`).join("")}</div></dd>`;
 if(x.live)h+=`<dt>Live</dt><dd class="live">${x.live.map(esc).join("<br>")}</dd>`;
 const kids=X.filter(z=>z.parents.some(p=>p[0]===x.id));
 if(x.parents.length||kids.length){h+=`<dt>Lineage</dt><dd>`+x.parents.map(([pid,type,why])=>`<div>came from <button class="lin" data-go="${pid}">${esc(X.find(z=>z.id===pid).name)}</button> <span class="src">(${ENAME[type]})</span>: ${esc(why)}</div>`).join("")
  +kids.map(z=>{const [,type,why]=z.parents.find(p=>p[0]===x.id);return `<div>led to <button class="lin" data-go="${z.id}">${esc(z.name)}</button> <span class="src">(${ENAME[type]})</span>: ${esc(why)}</div>`}).join("")+`</dd>`}
 h+=`<dt>Read more</dt><dd>${x.links.map(([u,t])=>`<a href="${esc(u)}">${esc(t)}</a>`).join(" · ")} <span class="src">· source: ${esc(x.src)}</span></dd></dl></div>`;return h}
function match(x){return (fam==="all"||x.fam===fam)&&(ver==="all"||x.verdict===ver)&&(!q||(x.name+" "+x.method+" "+x.take+" "+x.did+" "+x.happened).toLowerCase().includes(q))}
function renderMatrix(){let h="";for(const [k,name,qq] of D.fam){const xs=X.filter(x=>x.fam===k&&match(x)).sort((a,b)=>b.date.localeCompare(a.date));if(!xs.length)continue;
  h+=`<div class="famhead"><span>${esc(name)} · ${xs.length}</span><i>${esc(qq)}</i></div>`;
  for(const x of xs){const o=open.has(x.id);h+=`<div class="row" role="button" tabindex="0" aria-expanded="${o}" aria-controls="d-${x.id}" data-id="${x.id}" id="r-${x.id}"><div><div class="nm">${esc(x.name)}</div><div class="mt">${esc(x.take)}</div></div><div class="date">${fmtDate(x.date)}${x.end?"–"+fmtDate(x.end).split(" ")[1]:""}</div><div>${badge(x.verdict)}</div><div class="viz">${viz(x)}</div></div>`;if(o)h+=detail(x)}}
 document.getElementById("result-count").textContent=`Showing ${X.filter(match).length} of ${X.length} experiments`;
 document.getElementById("matrix").innerHTML=h||`<p class="empty">No experiment matches.</p>`;
 document.querySelectorAll(".row").forEach(r=>{const t=()=>{const id=r.dataset.id;if(open.has(id)){open.delete(id);if(location.hash==="#"+id)history.replaceState(null,"",location.pathname+location.search)}else{open.add(id);history.replaceState(null,"","#"+id)}renderMatrix();document.getElementById("r-"+id).focus({preventScroll:true})};r.onclick=t;r.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();t()}}});
 document.querySelectorAll("#matrix [data-go]").forEach(b=>b.onclick=e=>{e.stopPropagation();go(b.dataset.go)})}
function go(id,jump){if(!X.some(x=>x.id===id))return;fam="all";ver="all";q="";history.replaceState(null,"","#"+id);document.querySelector(".filters input").value="";open.add(id);renderFilters();renderMatrix();const el=document.getElementById("r-"+id);el.scrollIntoView(jump?{block:"start"}:{behavior:"smooth",block:"center"});el.focus({preventScroll:true})}
function renderFilters(){const f=document.getElementById("filters");const keepQ=f.querySelector("input")?.value||"";
 f.innerHTML='<div class="filterline"><span class="filterlabel">Question</span>'+[["all","All questions"],...D.fam.map(([k,n])=>[k,n])].map(([k,n])=>`<button class="chip" data-f="${k}" aria-pressed="${fam===k}">${esc(n)}</button>`).join("")+
  `</div><div class="filterline"><span class="filterlabel">Result</span>`+[["all","Any result"],...VK.map(k=>[k,D.verdicts[k][0]+" "+({held:"held",mixed:"mixed",notmet:"not met",reported:"reported",running:"running",proposed:"proposed"})[k]])].map(([k,n])=>`<button class="chip" data-v="${k}" aria-pressed="${ver===k}">${esc(n)}</button>`).join("")+
  `</div><div class="filterline"><input type="search" placeholder="Search experiments" aria-label="Search experiments" value="${esc(keepQ)}"><button class="chip" id="reset-filters">Reset filters</button></div>`;
 f.querySelector("#reset-filters").onclick=()=>{fam="all";ver="all";q="";f.querySelector("input").value="";renderFilters();renderMatrix();f.querySelector("input").focus()};
 f.querySelectorAll("[data-f]").forEach(b=>b.onclick=()=>{fam=b.dataset.f;renderFilters();renderMatrix()});
 f.querySelectorAll("[data-v]").forEach(b=>b.onclick=()=>{ver=b.dataset.v;renderFilters();renderMatrix()});
 const inp=f.querySelector("input");inp.oninput=()=>{q=inp.value.toLowerCase().trim();renderMatrix()}}
function renderKpis(){const predictions=X.flatMap(x=>x.preds||[]);const count=k=>predictions.filter(p=>p[1]===k).length;
 const held=count("held"),mixed=count("mixed"),missed=count("notmet"),scored=held+mixed+missed;
 document.getElementById("kpis").innerHTML=[[X.length,"experiments"],[`${scored} / ${predictions.length}`,"predictions scored / recorded"],[held,"held"],[missed,"not met"],[mixed,"mixed"]].map(([n,l])=>`<div class="kpi"><b>${n}</b><span>${l}</span></div>`).join("")}
let tlMode="time";
const depth=(id,seen=new Set())=>{if(seen.has(id))return 0;seen.add(id);const x=X.find(z=>z.id===id);return x&&x.parents.length?1+Math.max(...x.parents.map(p=>depth(p[0],seen))):0};
const ECOL={motivated:"var(--acc)",data:"var(--run)",method:"var(--mixed)",replaced:"var(--notmet)"},ENAME={motivated:"motivated",data:"reused its data",method:"reused its method",replaced:"replaced or refuted it"};
function renderTimeline(){const W=1200,H=270,L=150,R=16,T=18,B=28,d0=Math.min(...X.map(x=>Date.parse(x.date)))-86400000,d1=Math.max(...X.map(x=>Date.parse(x.end||x.date)))+86400000,sx=d=>L+(W-L-R)*(Date.parse(d)-d0)/(d1-d0),lane=(H-T-B)/D.fam.length;
 const col={held:"var(--held)",mixed:"var(--mixed)",notmet:"var(--notmet)",running:"var(--run)",reported:"var(--mute)",proposed:"var(--mute)"};
 let g="",mk="";const pos={};for(let t=d0;t<=d1;t+=86400000*2){const d=new Date(t).toISOString().slice(0,10),x=sx(d);g+=`<line x1="${x}" x2="${x}" y1="${T}" y2="${H-B}" stroke="var(--line)"/><text x="${x}" y="${H-8}" text-anchor="middle">${fmtDate(d)}</text>`}
 D.fam.forEach(([k,n],i)=>{const y=T+lane*i+lane/2;g+=`<text class="lane" x="0" y="${y+4}">${esc(n)}</text><line x1="${L}" x2="${W-R}" y1="${y}" y2="${y}" stroke="var(--line)" stroke-dasharray="2 3"/>`;
  const xs=X.filter(x=>x.fam===k).sort((a,b)=>a.date.localeCompare(b.date)),seen={};
  if(tlMode==="lineage")xs.sort((a,b)=>a.date.localeCompare(b.date)||depth(a.id)-depth(b.id)||a.name.localeCompare(b.name));
  xs.forEach(x=>{const key=x.date;seen[key]=(seen[key]||0)+1;const n=xs.filter(z=>z.date===key).length,idx=seen[key]-1,cols=Math.ceil(n/3),gc=Math.floor(idx/3),row=idx%3,inCol=Math.min(3,n-gc*3);
   const cx=tlMode==="lineage"?sx(x.date)+(idx-(n-1)/2)*15:sx(x.date)+(gc-(cols-1)/2)*17,cy=tlMode==="lineage"?y:y+row*14-(inCol-1)*7;
   if(x.end&&tlMode!=="lineage")g+=`<line x1="${cx}" x2="${sx(x.end)}" y1="${cy}" y2="${cy}" stroke="${col[x.verdict]}" stroke-width="3" opacity=".5"/>`;
   pos[x.id]=[cx,cy];
   const hollow=x.verdict==="reported"||x.verdict==="proposed";
   mk+=`<g class="mk" tabindex="0" role="button" data-id="${x.id}" aria-label="${esc(x.name)}, ${fmtDate(x.date)}, ${esc(D.verdicts[x.verdict][1])}"><circle cx="${cx}" cy="${cy}" r="7" fill="${hollow?"var(--panel)":col[x.verdict]}" stroke="${col[x.verdict]}" stroke-width="2" ${x.verdict==="proposed"?'stroke-dasharray="2 2"':""}/><title>${esc(x.name)} · ${fmtDate(x.date)} · ${esc(D.verdicts[x.verdict][1])}</title></g>`})});
 let ed="";if(tlMode==="lineage"){for(const x of X)for(const [pid,type,why] of x.parents){const a=pos[pid],b=pos[x.id];if(!a||!b)continue;const dx=Math.max(26,Math.abs(b[0]-a[0])/2),flat=Math.abs(b[1]-a[1])<3,h=Math.min(48,10+Math.abs(b[0]-a[0])*0.2);
   const d=flat?`M${a[0]},${a[1]} Q${(a[0]+b[0])/2},${a[1]-2*h} ${b[0]},${b[1]}`:`M${a[0]},${a[1]} C${a[0]+dx},${a[1]} ${b[0]-dx},${b[1]} ${b[0]},${b[1]}`;
   ed+=`<path class="edge" d="${d}" stroke="${ECOL[type]}" ${type==="replaced"?'stroke-dasharray="6 4"':""}><title>${esc(X.find(z=>z.id===pid).name)} → ${esc(x.name)} (${ENAME[type]}): ${esc(why)}</title></path>`}}
 const s=document.getElementById("tl");s.innerHTML=g+ed+mk;s.querySelectorAll(".mk").forEach(m=>{m.onclick=()=>go(m.dataset.id);m.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();go(m.dataset.id)}}});
 document.getElementById("legend").innerHTML=tlMode==="lineage"?Object.keys(ECOL).map(k=>`<span style="display:inline-flex;align-items:center;gap:5px;font-size:12px;color:var(--mute);white-space:nowrap"><svg width="26" height="8"><line x1="1" y1="4" x2="25" y2="4" stroke="${ECOL[k]}" stroke-width="2.5" ${k==="replaced"?'stroke-dasharray="6 4"':""}/></svg>${ENAME[k]}</span>`).join("")+`<span style="font-size:12px;color:var(--mute)">· hover a curve for why</span>`:VK.map(k=>badge(k)).join("");
 document.getElementById("tlsub").textContent=tlMode==="lineage"?"How the experiments led to each other: each curve runs from an experiment to one it gave rise to. Hover a curve for the reason; click a mark to open that experiment below.":"All experiments, grouped by question and date. Select a mark to open its entry below.";
 document.querySelectorAll("#tlmode button").forEach(b=>{b.setAttribute("aria-pressed",b.dataset.m===tlMode);b.onclick=()=>{tlMode=b.dataset.m;renderTimeline()}})}
function renderFindings(){document.getElementById("findings").innerHTML=D.findings.map(([t,p,ids])=>`<li><b>${esc(t)}</b><p>${esc(p)}</p><div class="ev">${ids.map(id=>`<button data-go="${id}">${esc(X.find(x=>x.id===id).name)}</button>`).join("")}</div></li>`).join("");
 document.getElementById("retired").innerHTML=X.filter(x=>x.neg).map(x=>`<li>${esc(x.neg)} <button data-go="${x.id}">${esc(x.name)}</button></li>`).join("");
 document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>go(b.dataset.go))}
renderKpis();renderFilters();renderMatrix();renderTimeline();renderFindings();
const fromHash=()=>{const h=location.hash.slice(1);if(X.some(x=>x.id===h))go(h,true)};fromHash();addEventListener("hashchange",fromHash);
</script></body></html>"""

if __name__ == "__main__":
    raise SystemExit(main())
