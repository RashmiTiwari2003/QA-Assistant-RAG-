# Prompt & Context Design

This document explains how the assistant is kept grounded in the knowledge base, and why each design choice was made. The code is in [backend/app/runtime/qna.py](../backend/app/runtime/qna.py) and [backend/app/services/rag_pipeline.py](../backend/app/services/rag_pipeline.py).

## The problem

A local 4B-parameter model (`qwen3.5:4b`) is good at sounding confident. Asked "Who is the CEO of Acme Corp?" or "What is the 401(k) match?", a plain LLM will happily invent an answer. The assignment requires answers **only** from the supplied handbook, and a clear "not available" otherwise.

A prompt alone doesn't reliably achieve that with a small model, so grounding is enforced in **three layers**. The prompt is only one of them.

```
question
  │
  ▼
[1] Hybrid retrieval ─► top 5 handbook sections + cosine similarity
  │
  ▼
[2] Relevance gate ── best similarity < 0.55 ──► "Not in the handbook" (LLM never called)
  │
  ▼
[3] Grounded prompt ─► JSON {evidence: [{id, quote}], coverage: full|partial|none, answer, not_covered}
  │
  ▼
[4] Evidence check ── verify quotes; final status from verified quotes + coverage label
  │
  ▼
answer + verified quotes + section names
```

## 1. Context construction

**Chunking by heading.** The handbook is markdown, so each chunk is one section (the text under a heading), about 106 words on average. Sections are natural policy units ("Sick leave", "Bereavement leave"), so a chunk rarely mixes two policies. Each chunk keeps its heading path, e.g. `Time > Paid time off (PTO)`, which is:
- prepended to the chunk text before indexing, so "sick leave" matches the *Sick leave* section even where the body never repeats the heading;
- shown in the prompt and the UI as the citation.

**Hybrid retrieval.** BM25 (keyword) and `nomic-embed-text` embeddings (meaning) are merged with Reciprocal Rank Fusion. BM25 matches exact policy terms ("bereavement", "jury duty"); embeddings match paraphrases. A small synonym list maps everyday words to handbook vocabulary (`vacation → PTO`, `roll over / carry forward → transfer`, `quit → resign`). Without it, "Do unused vacation days roll over?" ranked the PTO section 4th; with it, 1st.


**Context format.** Retrieved chunks are wrapped in tagged blocks with short ids:

```xml
<context>
<excerpt id="C1" section="Time > Paid time off (PTO)">
Employees receive 20 days of Paid Time Off (PTO) per year. ...
</excerpt>
<excerpt id="C2" section="Time > Sick leave">
...
</excerpt>
</context>

Question: Can employees carry forward more than 10 days of leave?
```

- **Short ids (`C1`…`C5`)** instead of `acme_employee_handbook#63`: a small model copies them far more reliably. The code maps them back to real chunk ids.
- **XML-style tags** clearly separate instructions, context and question, so handbook text is never mistaken for instructions.
- **Top-k = 5**: enough to cover multi-part questions, small enough for a 4B model to read carefully.

## 2. Relevance gate

Before calling the LLM, the best cosine similarity between the question and any chunk is checked. Below **0.55** the system answers "not found" immediately.

| | Best similarity (pilot questions) |
|---|---|
| Answerable | 0.65 – 0.83 |
| Unanswerable | 0.46 – 0.67 |

The ranges overlap, so the gate is deliberately set low. It only removes clearly off-topic questions (capital of France, 401(k)), at no risk to real ones, and saves a 10–20 s model call. Harder cases ("Who is the CEO?" scores 0.67 because it's about the company) are left to layers 3 and 4. The `no_gate` run measured what the gate adds: the same accuracy, but about a second instead of 10–20 s for the questions it stops (see [eval/experiments/EXPERIMENTS.md](../eval/experiments/EXPERIMENTS.md)).

## 3. The system prompt

Full text in `SYSTEM_PROMPT` in [qna.py](../backend/app/runtime/qna.py). Each rule exists for a reason:

| Rule | Why |
|---|---|
| 1. Use only `<context>`; ignore outside knowledge "even if you know the answer (e.g. US law)" | The handbook mentions FMLA, FLSA and COBRA; the model knows US law and would otherwise mix in facts that aren't in the policy. |
| 2. **First** copy the exact supporting sentence(s), with the excerpt id | Quoting before answering makes the model locate the evidence first. The quote is also what layer 4 verifies. |
| 3. `coverage`: `full`, `partial` (answer the covered part, describe the rest in `not_covered`) or `none` (empty evidence, say what's missing; "a related topic that doesn't answer it is none"; "never guess") | Real employee questions are often half covered ("Can my employer legally deny a day off to vote?": the handbook gives Acme's policy, not the law). With only a yes/no `answerable` flag, the 4B model either refused the whole question or said "not covered" while marking it answered. A third option fixes the forced choice. Questions about the law are named explicitly as usually partial. |
| 4. Correct false premises ("No, …"); a corrected question is answered, not `none`, and counts as `full` | The brief's own example ("carry forward **more than 10 days**") assumes a limit exists; the handbook says PTO can't be transferred at all. |
| 5. Short answers; keep numbers **and units** exactly as written | In early tests the model turned "one week" of sick leave into "7 days" (it is 5 working days). Quoting exactly avoids silent conversions. |

**Four few-shot examples** use a made-up gym-allowance policy, so they show the format without leaking any real handbook content: one fully answered, one not covered ("yoga classes"), one **partly covered** ("How much is the gym allowance, and is it legal for the company to stop paying it?" → answer the amount, flag the legal part), and one **false premise** ("Can I get more than $80 a month for the gym?" → `full`, "No, the gym allowance is $50 a month."). The fourth was added because the brief's own example ("Can employees carry forward **more than 10 days** of leave?") came back as `partial`: the model listed the wrong assumption as "not covered". Small models follow examples more than rules, and rule 4 alone wasn't enough.

**Structured output.** Ollama's `format` parameter constrains the response to a JSON schema:

```json
{"evidence": [{"id": "C1", "quote": "..."}], "coverage": "full", "answer": "...", "not_covered": ""}
```

`evidence` comes first in the schema, so the model generates the quote before the answer. Temperature is 0 and "thinking" is off. That makes answers deterministic and keeps latency acceptable on a laptop (8 GB M1).

## 4. Evidence check (post-validation)

The model's own `coverage` label is not trusted on its own. For each evidence item:
1. the id must be one of the excerpts actually provided;
2. the quote must really appear in that excerpt: at least 80% of its words, in order (this tolerates dropped punctuation or a skipped word, but not invented sentences).

The final status is then decided in code (`resolve_status`) from the label **and** the verified quotes:

| Model's label | Verified quotes? | Status shown |
|---|---|---|
| `full`, nothing in `not_covered` | yes | **answered** |
| `partial`, or `full` but something in `not_covered` | yes | **partial** |
| `none`, but it still quoted verified facts and gave a real answer | yes | **partial** (the model had the facts but under-claimed) |
| `none`, and the answer text is itself a refusal ("The handbook does not mention…") | yes | **model_refused** (label and text agree; the quote was only a related sentence) |
| `none` | no | **model_refused** |
| `full` or `partial` | no | **unverified** → "not found" (an answer without real evidence is discarded) |

The UI shows only verified quotes as sources, so every claim on screen links to real handbook text.

## Response statuses

| Status | Meaning |
|---|---|
| `answered` | Model answered fully and at least one quote was verified against the handbook |
| `partial` | Part of the question is answered from verified quotes; `not_covered` says what the handbook doesn't cover (shown in yellow) |
| `gated` | Relevance gate: nothing in the handbook is close to the question; LLM not called |
| `model_refused` | The model said the excerpts don't contain the answer |
| `unverified` | The model answered, but its quotes weren't found in the cited sections, so the answer was discarded |

## Known limitations

- **Small model:** a 4B model can still misread a section or answer a related-but-different question. The evidence check catches invented quotes, but not a real quote used to support a wrong conclusion.
- **Synonym list** is hand-written for HR vocabulary; a different knowledge base would need its own (or a query-rewriting step).
- **One document:** citations name the section; with many documents the file name would matter more (it is already stored with every chunk).
