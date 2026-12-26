# Experiments and design decisions

This is the record of what was tried while building the system, what each test showed, and what was decided. All of it is **development**: these question sets were used to make decisions, so their scores are not the final evaluation. The final evaluation is a separate set, run once on the final system: [../results/summary.md](../results/summary.md).

Each entry is marked **Adopted** or **Rejected**. Question sets are in [question_sets/](question_sets/). [results/](results/) keeps the per-question CSVs behind the main decisions (real-world set: without reranker, with reranker, final system) and a summary JSON of the metrics for every other run.

## Question sets used during development

| Set | Questions | Written by | Used for |
|---|---|---|---|
| Development ([questions_dev.json](question_sets/questions_dev.json)) | 32 (22 answerable, 10 not) | Developer | Tuning the synonym list, the 0.55 threshold and the prompt; regression check after every change |
| Held-out ([questions_heldout.json](question_sets/questions_heldout.json)) | 55 (33 answerable, 22 not) | Independent AI agents given only the handbook | H01–H25: an unbiased check after the first tuning. H26–H55: long, realistic multi-part questions written to test the reranker |
| Real-world ([questions_realworld.json](question_sets/questions_realworld.json)) | 100 (42 answerable, 58 not) | Real employee questions collected from public sources (Quora, HR FAQ pages, career sites), each with its `source_url`; 12 ambiguous ones removed | Deciding on the reranker; development check for the answer-coverage fixes |

**Why separate sets at all, when no model is trained?** The system was still tuned by hand. A set whose failures were looked at and fixed is no longer an honest test. That's also why the final evaluation set only contains questions that never influenced a decision.

## 1. Evidence checker: word-level alignment: Adopted

- **Found by:** the first development run (96.9%). Q19's quote said "If you **relocate**…" where the handbook says "If you **have relocated**…", and the checker rejected it, so a correct answer was thrown away.
- **Change:** quotes are now matched word by word with `difflib` (at least 80% of the words, in order, within a compact span), plus regression tests.
- **Result:** development set 100% (after also accepting "two-year" as a spelling of "two years" in the grader). Metrics before the fix: [results/summary_dev_v1_before_quote_fix.json](results/summary_dev_v1_before_quote_fix.json).

## 2. Relevance gate (similarity < 0.55 → not found, no LLM call): Adopted, for speed

| Set | With gate | Without gate |
|---|---|---|
| Development (32) | 100% | 100% |
| Held-out (55) | 85.5% | 85.5% |

- **Accuracy:** the same. The model refused the same off-topic questions by itself.
- **Kept because:** gated questions are answered in about 0.2 s instead of 10–20 s, and there's one less chance for the model to slip.
- **Set low on purpose:** the similarity ranges of answerable and unanswerable questions overlap, so a higher threshold would block real questions.

## 3. Cross-encoder reranker (MiniLM, over the top 20 hybrid results): Rejected

**Idea:** two casual questions failed retrieval ("a beer at a company party" ranked the Alcohol section 8th). A reranker reorders the top 20 hybrid results and keeps the best 5.

| Set | Without reranker (v2) | With reranker (v3) |
|---|---|---|
| Development (32) | 100% | 100% |
| Held-out, original 25 | identical | identical |
| Held-out, realistic 30 | 12/18 answerable correct; 1 hallucination + 1 mislabelled answer | 11/18 answerable correct; 0 hallucinations |
| **Real-world (100)** | **81% overall; 30/42 answerable correct** | **76% overall; 26/42 answerable correct** |
| Real-world misleading answers (read by hand) | **1** (W065) | **4** (W039, W061, W087, W111) |
| Extra time | – | about 0.4 s per question |

- **What went wrong:** on real questions it often moved a closely related section to the top, and the model stretched it into a "yes".
- **Decision:** it fixed casual wording on small, agent-written sets but did worse on the largest and most realistic set, so it was removed. Casual-wording misses are listed as a limitation instead.
- **Saved:** [reranker_experiment.py](reranker_experiment.py) (retrieval-only test); per-question answers [without](results/realworld_v2_without_reranker.csv) and [with](results/realworld_v3_with_reranker.csv) the reranker; held-out metrics in [results/summary_heldout_reranker_test.json](results/summary_heldout_reranker_test.json).

## 4. Answer coverage: full / partial / none, decided in code: Adopted

**Found by:** the real-world set (v2). Two problems:
- **9 false refusals:** questions where one part wasn't covered got refused entirely.
- **7 answers labelled "answerable" on unanswerable questions:** most of them were really "the handbook says X but doesn't cover Y" answers forced into a yes/no flag.

**Three changes:**
1. The model labels coverage as `full`, `partial` or `none` and writes what isn't covered in `not_covered`.
2. A few-shot example of a partly covered question.
3. The final status (answered / partly answered / not found) is decided in code (`resolve_status`) from the label **and** the verified quotes, not from the model's label alone.

| Real-world (100) | Before (v2) | After |
|---|---|---|
| Answerable correct | 30/42 | 31/42 |
| False refusals | 9 | 4 |
| Full answers to unanswerable questions | 7 | **0** |
| Partly answered unanswerable questions | – | 19 |

- **Hand audit of the 19 partly answered:** 11 honest ("the handbook says X; Y isn't covered"), 5 cite an irrelevant section, 1 misleading (W086: a holiday-pay sentence applied to salary deductions), 2 borderline.
- **What the UI shows:** these get the yellow "Partly answered" badge with the uncovered part spelled out, instead of a confident full answer.
- **Development set:** still 100%.

## 5. False-premise example: Adopted

- **Found by:** the brief's own example, "Can employees carry forward more than 10 days of leave?". It came back as **partly answered**: the model answered correctly ("PTO can't be transferred") but listed the wrong assumption as "not covered".
- **Change:** rule 4 now says that correcting the question's assumption counts as `full` coverage. A fourth few-shot example shows it ("Can I get more than $80 a month for the gym?" → "No, the gym allowance is $50 a month.").
- **Result:** the brief's example is now answered. Real-world set unchanged (30 correct, 0 hallucinations).
- **Side effect it exposed:** Q24 (stock options) showed as partly answered. That led to fix 6.

## 6. Refusal text stays a refusal: Adopted

- **Bug:** `resolve_status` promoted a `none` label to "partly answered" whenever the model quoted a verified sentence, even when its answer was itself a refusal ("The handbook excerpts do not mention stock options or equity.").
- **Change:** a `none` label whose answer text is a refusal ("The handbook does not mention / state / specify…") stays "not found". Covered by unit tests.
- **Result:** this was a status bug, not tuning; the words of the answers didn't change.

| | Before | After |
|---|---|---|
| Development (32) | 96.9% (Q24 shown as partial) | **100%** |
| Real-world (100) | 39 correct refusals, 19 partly answered | **41** correct refusals, **17** partly answered |

Only Q24, W027 and W084 changed. The final evaluation was rerun after this fix; it didn't change any of its results.

## 7. Casual wording: more sections, and everyday words per section: Rejected for now

**Problem:** casual wording misses the right section. "Can I have a beer at a company party?" ranks Alcohol 9th; "Someone broke into my car in the office car park" ranks Parking 14th. Keyword search can't match "beer" to "alcohol", and only 5 sections are sent to the model. These questions fail safe ("not in the handbook"), but real employees write like this.

**Try 1: send 10 sections instead of 5.** Rejected.
- **Retrieval gain:** across all 99 answerable development questions, only 1 more question had the right section in the top 10 than in the top 5.
- **Beer:** fixed.
- **Car park:** still missed (the right section is 14th).
- **Cost:** 5 of 18 unanswerable questions went from a clean refusal to "partly answered" by stretching nearby text (W039, W061, W087, F18, F30). More context gave the model more to stretch, which is the same failure as the reranker.

**Try 2: everyday words per section, in the keyword index only.** Rejected for now.
- **What it is:** a hand-written list (not kept in the repo) of everyday words for 65 sections: Alcohol gets "beer, wine, drinks"; Parking gets "car park, car broken into, stolen".
  - Each word was checked against the handbook, and words for topics the handbook doesn't cover were removed.
  - No LLM is involved. Embeddings, the gate and the text the model reads are unchanged.

| Right section in the top 5 | Before | With aliases |
|---|---|---|
| "beer at a company party" | 9th | **1st** |
| "car broken into in the office car park" | 14th | **2nd** |
| Development (22) | 22 | 22 |
| Held-out (33) | 31 | 32 (H30, H38 fixed; H17 lost) |
| Real-world (42) | 39 | 40 (W090 fixed) |
| **Final evaluation (24)** | **24** | **23** (F17 lost) |

- **Net:** 5 questions fixed, 1 broken.
- **The one it broke:** F17 ("My wife is due in the spring. How long can I take off paid as the dad?"). Paternity fell to 6th, because adding words to other sections shifted the keyword weights, and "dad" wasn't in the paternity aliases.
- **Why not just add "dad":** adding it would mean fixing a final-set question after seeing it fail.
- **Decision:** reverted, so the final system and its evaluation stay clean.
- **Next step:** this is the most promising fix for casual questions. It should be completed (a fuller everyday-word list, reviewed by someone other than the developer) and measured on a **fresh set of casual questions**, since casual wording is what real users write.

**Try 3: a larger embedding model (`mxbai-embed-large` instead of `nomic-embed-text`).** Rejected (retrieval-only test, no LLM).

| | nomic (current) | mxbai-embed-large |
|---|---|---|
| "beer at a company party": merged rank / embeddings alone | 9th / **1st** | 6th / **1st** |
| "car park break-in": merged rank / embeddings alone | 14th / 6th | 13th / 4th |
| Right section in the top 5 (dev, held-out, real-world, final) | 22, 31, 39, 24 | 22, 31, 39, 24 |

- **Result:** no gain on any set, and the model is 2.5× larger.
- **What the test revealed:** the current model already ranks Alcohol **1st** for the beer question. The merged ranking pushes it down to 9th, because keyword search votes for sections that merely share "company" or "car", and Alcohol gets no keyword vote at all.
- **So the miss comes from how the two searches are merged, not from the embedding model.**
- **Possible next experiment:** give embeddings more weight in the merge, or ignore weak keyword matches. It needs a fresh casual-question set to test fairly.

## 8. Larger answer model (`qwen3:8b` instead of `qwen3.5:4b`): Better answer, not adopted (hardware)

**Question:** is F27, the final-set miss on unpaid bereavement leave, a prompt problem or a model-size limit?

**Prompt fixes tried first (rejected):**
- A rule to check every "not covered" item against the excerpts fixed the redundant "partly answered" badge on two false-premise questions (sick leave, dress code).
- But it made F27 worse: the 4B model then cited FMLA leave "to care for a family member with a serious health condition", which is the wrong policy for a death.
- Adding "answer from the section about the question's topic" didn't help.

**Larger model:** the same pipeline and the current prompt, with only the answer model swapped, on F27:

| | `qwen3.5:4b` (current) | `qwen3:8b` |
|---|---|---|
| Answer | "Three days of **paid** bereavement leave; if more time is needed, use PTO." | "Yes… You can take **two additional unpaid days off** if you have to travel long-distance for a funeral or service." |
| Quote | the paid-leave sentence | "If you have to travel long-distance for a funeral or service, you can take two additional unpaid days off." (word for word) |
| Not covered | "Whether unpaid leave can be requested…" (**wrong**: it is covered) | "How much notice is typically required" (**correct**) |
| Time | about 18 s | **1,093 s** |

- **What it shows:** the 8B model gives the ideal answer. The right sentence was already in the context, and the larger model connected it to the question. **F27 is a model-size limit, not a retrieval or prompt problem.** That's significant evidence that a larger answer model is the real fix for incomplete answers like F27 (and probably F33).
- **Why not adopted:** on an 8 GB laptop the 8B model (6.7 GB in memory) doesn't fit next to the system and swaps to disk. It runs at about 0.2 tokens/s, so 18 minutes per answer.
- **What adopting it would take:** a machine with 16 GB or more, or a hosted model. Only the `LLM_MODEL` setting changes, and the full evaluation should then be run again.
- **Caveat:** this was a single question, not a full evaluation.

## 9. Choosing the final evaluation set

The rules were fixed before the final run, without looking at any results on these questions:
- **Kept:** every question that never influenced a design decision.
  - Held-out H01–H25, except H05 (it informed the false-premise work).
  - 13 real questions collected with the real-world set but never run, keeping only those with an unambiguous answer in the handbook.
- **Also kept:** the brief's own example (Q20), marked as having informed fix 5.
- **Left out:** the development set, the held-out H26–H55 (used for the reranker decision) and the 100 real-world questions (used for fixes 4–6).

Result: 38 questions (24 answerable, 14 not), each tagged with its `source` and `original_id`, in [../questions.json](../questions.json).

## Final system on the development sets (for reference)

| Set | Result |
|---|---|
| Development (32) | 100% |
| Real-world (100) | 30/42 answerable correct, 4 false refusals, 41/58 correct refusals, 17 partly answered, **0 full hallucinations** |

These sets shaped the system, so they're not the evaluation. Results: [results/summary_dev_final_system.json](results/summary_dev_final_system.json), [results/realworld_final_system.csv](results/realworld_final_system.csv).
