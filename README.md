# Context-Aware Q&A Assistant

A question-answering system that answers **only** from a supplied knowledge base (an employee handbook), cites the exact sentence it used, and clearly says **"not in the handbook"** instead of guessing.

Everything runs locally: a 4B-parameter LLM and an embedding model through [Ollama](https://ollama.com), a FastAPI backend and a React frontend.

**▶ [Watch the demo video (1 min 39 s)](https://geogotechsolutionspvtltd-my.sharepoint.com/:f:/g/personal/rashmi_tiwari_geogo_in/IgBp7sky87r3SKa9nwsNK1JZAakVHa55bmiHDyxIw-l6RkQ?e=yZ4A5F)**

![Answered question with quoted source, and a question the handbook can't answer](docs/screenshots/03_not_in_knowledge_base.png)

## Results at a glance

**Final evaluation:** 38 questions, **14 of them with no answer in the handbook**, run once on the final system. Full report: [eval/results/summary.md](eval/results/summary.md)

| | **Final system** | Same LLM, no handbook |
|---|---|---|
| **Overall accuracy** | **92.1%** (35/38) | 34.2% |
| Answerable questions answered correctly | **22/24** | 3/24 |
| Answerable questions wrongly refused | **0** | 9 |
| Unanswerable questions correctly refused | **13/14** | 10/14 |
| **Hallucinated answers** to unanswerable questions | **0** | **4** |
| Right handbook section retrieved and cited | 100% | – |

- **What the same model invents without the handbook:** a 401(k) match "up to 3%" and a "$65.00" meal per diem. Acme's handbook contains neither.
- **The 3 questions not counted as correct:** F22 is an honest partial answer to an unanswerable question. F27 and F33 are incomplete answers: the right section, but the key sentence was left out. Nothing was invented (see [Limitations](#limitations)).
- **How the questions were chosen:** by fixed rules, only from questions that never influenced the system. What was tried during development (a reranker, the gate, prompt fixes) is in the [experiments record](eval/experiments/EXPERIMENTS.md).

## How it works

```
Question
   │
   ▼
1. Hybrid retrieval ───── BM25 keywords + nomic-embed-text embeddings, fused (RRF) → top 5 sections
   │
   ▼
2. Relevance gate ─────── best similarity < 0.55 → "Not in the handbook" (LLM not called)
   │
   ▼
3. Grounded prompt ────── qwen3.5:4b must quote the supporting sentence(s), then answer and say
   │                      whether the handbook covers the question fully, partly or not at all
   │                      → JSON {evidence: [{id, quote}], coverage, answer, not_covered}
   ▼
4. Evidence check ─────── every quote must really appear in the section it cites. The final status
   │                      comes from the verified quotes, not only the model's own label
   ▼
🟢 Answered  ·  🟡 Partly answered (+ what the handbook doesn't cover)  ·  🟠 Not in the handbook
```

The prompt alone isn't trusted to stop hallucinations with a small model, so steps 2 and 4 enforce grounding in code. The full design and the reason for every prompt rule are in **[docs/prompt_design.md](docs/prompt_design.md)**.

Examples from the evaluation:

| Question | Answer |
|---|---|
| Can employees carry forward more than 10 days of leave? | 🟢 "No, employees cannot carry forward more than 10 days of leave because they cannot transfer any remaining PTO to the next year." *Quoted: "You cannot transfer any remaining PTO to the next year."* |
| Is it true that employees get two weeks of paid sick leave? | "No, the handbook states that employees receive only one week of paid sick leave, not two weeks." |
| How many unused sick days can I carry over to next year? | "The provided handbook excerpts do not contain any rules about carrying over or expiring unused sick leave; they only state that PTO cannot be transferred to the next year." |
| What is the capital of France? | "I couldn't find this in the Acme Corp employee handbook, so I can't answer it." (stopped by the relevance gate) |

## Knowledge base

**Source:** [US_Employee_Handbook_dataset on Kaggle](https://www.kaggle.com/datasets/abhilashjash/us-employee-handbook-dataset) by Abhilash Jash (Apache 2.0): a 34-page employee handbook PDF.

- The original PDF and its extracted text are kept unchanged in [knowledge_base/original/](knowledge_base/original/).
- The original is a fill-in-the-blank template (114 placeholders like `[one week]`), so it was converted into a concrete handbook for a fictional company, **Acme Corp**: [knowledge_base/acme_employee_handbook.md](knowledge_base/acme_employee_handbook.md) (about 8,900 words, 81 sections). No facts were invented; every value comes from the template. Each choice is documented in [knowledge_base/README.md](knowledge_base/README.md).

Because the company is fictional, the model can't know these policies from training. The no-knowledge-base baseline confirms this.

## Evaluation

**One evaluation set, run once on the final system:** [eval/questions.json](eval/questions.json), 38 questions. Each question has an expected answer, the facts the answer must contain and the handbook section that answers it.

- **24 answerable:**
  - 10 direct;
  - 4 paraphrased ("when's payday?");
  - 5 conditional ("If I refer a friend and they get hired as a data scientist…");
  - 3 false premises (the brief's "carry forward more than 10 days"; "It's fine to smoke in the lobby after hours, right?");
  - 2 partly covered.
- **14 not in the handbook:**
  - **11 on related topics,** designed to tempt a guess (401(k) match, dental deductible, meal per diem, severance weeks, gym reimbursement…);
  - **3 off-topic** (weather, writing code, logging in to a MacBook).
- **Where the questions come from:**
  - 24 written by an independent AI agent that saw only the handbook;
  - 13 real employee questions from public sources (Quora, HR FAQ pages), each with its source link;
  - the brief's own example.
- **How they were chosen:** by fixed rules, before the final run: only questions that never influenced a design decision.
- **Grading:** deterministic code, not an LLM judge.
  - An answerable question is correct only if the system answers **and** includes every required fact.
  - An unanswerable question is correct only if the system refuses.
  - Every answer was also read by hand; the audit is in the report.
- **Two runs:** the full system, and the same LLM with no knowledge base (the baseline).
- **Results:** [eval/results/summary.md](eval/results/summary.md) (metrics, hand audit, per-question table, caveats). Raw CSVs are in [eval/results/](eval/results/).

**Development and experiments.** The system was tuned on separate sets: 32 development questions, 55 held-out questions and 100 real-world questions. Those sets were used to test the relevance gate, a cross-encoder reranker (rejected) and the prompt fixes, so they are not the evaluation. Each experiment, its numbers and the decision taken are in **[eval/experiments/EXPERIMENTS.md](eval/experiments/EXPERIMENTS.md)**.

```bash
backend/venv/bin/python eval/run_eval.py              # final system + no-knowledge-base baseline (~15 min on an 8 GB M1)
backend/venv/bin/python eval/run_eval.py --runs full  # just the final system
backend/venv/bin/python eval/run_eval.py --regrade    # re-score saved answers, no model calls
backend/venv/bin/python eval/make_report.py           # rebuild summary.md
# re-run an experiment set, e.g. the real-world questions:
backend/venv/bin/python eval/run_eval.py --questions eval/experiments/question_sets/questions_realworld.json --out eval/experiments/results/rerun
```

## Setup

**Requirements:** Python 3.11+, Node 20+, [Ollama](https://ollama.com). The models use about 3.7 GB of disk; 8 GB RAM is enough.

```bash
# 1. Models
ollama pull qwen3.5:4b
ollama pull nomic-embed-text

# 2. Backend (http://localhost:8010)
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --port 8010

# 3. Frontend (http://localhost:5174), in a second terminal
cd frontend
npm install
cp .env.example .env
npm run dev
```

The first start embeds the handbook (a few seconds) and caches the embeddings in `backend/data/`.

**API**

| Endpoint | Description |
|---|---|
| `POST /api/ask` `{"question": "..."}` | Answer, `answerable`, `status` (`answered` / `partial` / `gated` / `model_refused` / `unverified`), `not_covered`, verified `sources` with quotes, all `retrieved` sections, latency |
| `GET /api/health` | Ollama and model availability |
| `GET /api/knowledge-base` | Indexed sections |

**Tests:** `cd backend && venv/bin/python -m pytest` (chunking, retrieval of the right section, evidence checker, status rules). Retrieval tests need Ollama running.

## Project structure

```
├── knowledge_base/
│   ├── original/                    # Kaggle PDF + extracted text (unchanged)
│   ├── acme_employee_handbook.md    # cleaned knowledge base used by the system
│   └── README.md                    # source, license, cleaning decisions
├── backend/
│   ├── main.py                      # FastAPI app
│   ├── app/
│   │   ├── api/                     # routes.py, schemas.py
│   │   ├── runtime/                 # config.py, embeddings.py, qna.py (prompt, gate, evidence check, status)
│   │   ├── services/                # text_chunker.py, rag_pipeline.py (hybrid retrieval)
│   │   └── logger.py
│   └── tests/
├── frontend/src/                    # React 19 + Vite + MUI + Tailwind
│   ├── pages/assistant.tsx
│   ├── components/                  # AnswerCard, SourceList, QuestionInput, KnowledgeBaseSidebar, SuggestedQuestions
│   └── utils/                       # api.ts, sampleQuestions.ts (suggested questions per chapter)
├── eval/
│   ├── questions.json               # the evaluation set (38 questions)
│   ├── run_eval.py, make_report.py
│   ├── results/                     # final evaluation: summary.md, per-question CSVs
│   └── experiments/                 # EXPERIMENTS.md, development question sets and their results
└── docs/                            # prompt_design.md, screenshots/
```

## Demo video & screenshots

**[Demo video (1 min 39 s)](https://geogotechsolutionspvtltd-my.sharepoint.com/:f:/g/personal/rashmi_tiwari_geogo_in/IgBp7sky87r3SKa9nwsNK1JZAakVHa55bmiHDyxIw-l6RkQ?e=yZ4A5F)**: an unedited, real-time recording of the app running locally. It shows:

1. Picking a handbook chapter to get suggested questions, then a question the handbook answers, with its quoted source.
2. The example from the brief ("Can employees carry forward more than 10 days of leave?").
3. A partly covered question ("Is there a budget for courses or books, and will the company pay for my full MBA?"): it answers the $1,000 training budget from the handbook and flags the MBA as not covered.
4. A related topic the handbook doesn't cover (sick-day carry-over): the model declines to answer instead of guessing.
5. An off-topic question: refused by the relevance gate before the LLM is called.

| Home | Answer with quoted source |
|---|---|
| ![Home](docs/screenshots/01_home.png) | ![Answered](docs/screenshots/02_answered_with_source.png) |

| Not in the knowledge base | Mobile |
|---|---|
| ![Not found](docs/screenshots/03_not_in_knowledge_base.png) | ![Mobile](docs/screenshots/04_mobile.png) |

## Design choices and alternatives

**Why retrieval, when the whole handbook would fit in one prompt?** The handbook is about 12,000 tokens, so a large hosted model could read it all at once, and that would be a simpler design. This project uses a free, local 4B model on an 8 GB laptop. At that size, a 12,000-token prompt is slow, and small models follow instructions less reliably over long inputs. Retrieval keeps the prompt to about five relevant sections. It also scales if the knowledge base grows beyond what fits in a prompt.

| Alternative | Decision |
|---|---|
| Whole handbook in the prompt | Not used. Best with a large hosted model; too slow and unreliable with a 4B local model |
| Agent that decides when to search again | Not used. More LLM calls make it slower and less predictable, and the test questions don't need multi-step reasoning |
| A larger local answer model (8B) | **Tested, better, not adopted.** It answered F27 correctly where the 4B model didn't, but on an 8 GB laptop it took 18 minutes per answer. The model is one setting (`LLM_MODEL`), so it can be swapped on better hardware |
| Fine-tuning the model on the handbook | Not used. The model would memorise instead of looking things up, couldn't cite sources and could still invent answers |
| Embeddings only, without BM25 | Not used. Measured: for "carry forward leave", embeddings alone ranked the PTO section 3rd; the hybrid ranks it 1st |
| Vector database (Chroma, Pinecone, …) | Not used. 81 chunks fit in memory as a NumPy array |
| Cross-encoder reranker (MiniLM, BGE) | **Tested, rejected.** It fixed two casual wordings ("a beer at a company party") but on 100 real employee questions it answered fewer correctly (26 vs 30 of 42) and gave more misleading answers (4 vs 1), by stretching closely related sections into a "yes". Details in the [experiments record](eval/experiments/EXPERIMENTS.md) |

## Limitations

- **Incomplete answers: the right section is found, but the key sentence is left out.** These are the 2 misses on the final evaluation; nothing was invented in either:
  - **F27** ("Can I request unpaid leave when a close family member dies?"): it answered "three days of paid bereavement leave; if more time is needed, use PTO". It skipped the sentence that actually answers the question: *"If you have to travel long-distance for a funeral or service, you can take two additional unpaid days off."* It even listed unpaid leave as not covered.
  - **F33** ("What is the difference between exempt and non-exempt positions for time-keeping purposes?"): it gave an accurate exempt vs non-exempt comparison (overtime, holiday pay, jury duty) but missed the time-keeping point: non-exempt employees must *record their overtime hours accurately*, and hourly staff use the timesheet software.

  This is a common weakness of a small 4B model: it summarises the section in general and misses the detail behind the specific angle of the question. These were left unfixed on purpose: they are in the final test set, and tuning the prompt on them would make the final score no longer an honest measure. A test with a larger model (`qwen3:8b`) answered F27 correctly, confirming the cause is model size; it wasn't adopted because it is far too slow on an 8 GB laptop (see Future improvements).
- **Partly answered is sometimes stretched.** On 100 real employee questions used during development, the system gave no full hallucinations. But 17 unanswerable questions got a "partly answered" reply: most were honest ("the handbook says X; Y isn't covered"), some cited a section that wasn't relevant, and one applied a sentence to the wrong situation (holiday pay used to answer a salary-deduction question). The yellow badge and the "not covered" note make these visible, but they aren't refusals.
- **Real, messy questions are harder than the evaluation set.** On those 100 real questions, 30 of 42 answerable ones were answered correctly. The rest were mostly refusals or incomplete answers on long multi-topic messages, where retrieving 5 sections can miss one of the topics.
- **Casual wording can make retrieval miss, and real users write casually.** "Can I have a beer at a company party?" ranks the Alcohol section 9th; "someone broke into my car in the office car park" ranks Parking 14th, so the model never sees them and replies "not in the handbook". It fails safe (no invented answer), but it is a missed answer. Four fixes were tested and not adopted: a reranker (more misleading answers), sending 10 sections instead of 5 (more stretched "partly answered" replies), everyday words per section (fixed both, but broke one final-set question) and a larger embedding model (no gain). The last test showed the embedding search alone already ranks Alcohol 1st: the miss comes from how keyword and embedding results are merged. Details in the [experiments record](eval/experiments/EXPERIMENTS.md).
- **The evidence check verifies quotes, not reasoning:** a real quote could still support a wrong conclusion.
- **The synonym list** that maps everyday words to handbook terms (vacation → PTO) is hand-written for HR vocabulary.
- **Small evaluation set:** 38 questions on one document; one question is 2.6 percentage points.
- **Latency:** about 10–25 s per answered question with a local 4B model on a laptop (median 15 s). A hosted model would be much faster; the LLM is configured through `LLM_MODEL` in `.env`.
- **No live URL:** the LLM runs locally through Ollama, so the project is demonstrated with a [demo video](https://geogotechsolutionspvtltd-my.sharepoint.com/:f:/g/personal/rashmi_tiwari_geogo_in/IgBp7sky87r3SKa9nwsNK1JZAakVHa55bmiHDyxIw-l6RkQ?e=yZ4A5F) and screenshots instead of hosting.

## Future improvements

- **Everyday words per section, for casual questions (top priority).** A hand-written list of everyday words added to the keyword index only ("beer, wine, drinks" for Alcohol; "car park, car broken into" for Parking) moved both example questions into the top 2, with no extra model call. It also fixed 3 more development questions but pushed one final-set question out of the top 5, so it was reverted. Next step: a fuller list, reviewed by someone else, measured on a fresh set of casual questions.
- **Retrieve for each part of a multi-part question,** for example by splitting the question or retrieving more than 5 sections when it mentions several topics.
- **A larger or hosted answer model: tested, and the strongest fix for incomplete answers.** On F27, `qwen3:8b` gave the ideal answer: "You can take two additional unpaid days off if you have to travel long-distance for a funeral", quoting that exact sentence and flagging only the notice period as not covered, where the 4B model missed it. It wasn't adopted only because of hardware: on an 8 GB laptop it swaps to disk and took 18 minutes for one answer. On a 16 GB machine or with a hosted model it's a one-line change (`LLM_MODEL` in `.env`), followed by a full re-run of the evaluation. Details in the [experiments record](eval/experiments/EXPERIMENTS.md).
- **Independent human-written questions:** most evaluation questions were written by an AI agent or collected online. Questions from real Acme-style employees would be a stronger test.
- **LLM-as-judge grading** alongside the keyword grader, to score completeness and catch correct-but-off-point answers like F33.

## License & attribution

Knowledge base derived from [US_Employee_Handbook_dataset](https://www.kaggle.com/datasets/abhilashjash/us-employee-handbook-dataset) by Abhilash Jash on Kaggle, licensed Apache 2.0. Acme Corp is a fictional company.
