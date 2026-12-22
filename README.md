# Context-Aware Q&A Assistant

A question-answering system that answers **only** from a supplied knowledge base (an employee handbook), cites the exact sentence it used, and clearly says **"not in the handbook"** instead of guessing.

Everything runs locally: a 4B-parameter LLM and an embedding model through [Ollama](https://ollama.com), a FastAPI backend and a React frontend.

![Answered question with quoted source, and a question the handbook can't answer](docs/screenshots/03_not_in_knowledge_base.png)

## Results at a glance

57 test questions in two sets, **20 of them with no answer in the handbook**. Full report: [eval/results/summary.md](eval/results/summary.md)

- **Development set** (32 questions): written and used while the system was being tuned, so its score is optimistic.
- **Held-out set** (25 questions): written after tuning was frozen, by a separate AI agent that was given only the handbook (no code, prompt or synonym list). It was run once, and the system was not changed afterwards. This is the unbiased score.

| | Development set | **Held-out set** | Same LLM, no knowledge base (held-out) |
|---|---|---|---|
| Correct answers (answerable questions) | 100% (22/22) | **93% (14/15)** | 13% |
| Correct "not in the handbook" (unanswerable questions) | 100% (10/10) | **100% (10/10)** | 80% |
| **Hallucinated answers** to unanswerable questions | 0% | **0%** | **20%** |
| Retrieved and cited the right handbook section | 100% | 100% | – |

Without the handbook, the same model invents a 401(k) match, stock options, a meal allowance and a hotel limit. With retrieval and the safeguards below, it refused all 20 unanswerable questions across both sets. The one held-out failure was a false refusal, not a hallucination (see [Limitations](#limitations)). Caveats (small test sets, keyword grading, latency) are listed in the report.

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
3. Grounded prompt ────── qwen3.5:4b must quote the supporting sentence(s), then answer
   │                      → JSON {evidence: [{id, quote}], answerable, answer}
   ▼
4. Evidence check ─────── every quote must really appear in the section it cites,
   │                      otherwise the answer is discarded → "Not in the handbook"
   ▼
Answer + verified quote + section name
```

The prompt alone isn't trusted to stop hallucinations with a small model, so steps 2 and 4 enforce grounding in code. The full design and the reason for every prompt rule are in **[docs/prompt_design.md](docs/prompt_design.md)**.

Examples from the evaluation:

| Question | Answer |
|---|---|
| Can employees carry forward more than 10 days of leave? | "No, employees cannot carry forward more than 10 days (or any amount) of leave because they are not permitted to transfer any remaining PTO to the next year at all." — *quoted: "You cannot transfer any remaining PTO to the next year."* |
| Is it true that employees get two weeks of paid sick leave? | "No, the handbook states that employees receive only one week of paid sick leave, not two weeks." |
| How many unused sick days can I carry over to next year? | "The provided handbook excerpts do not contain any rules about carrying over or expiring unused sick leave; they only state that PTO cannot be transferred to the next year." |
| What is the capital of France? | "I couldn't find this in the Acme Corp employee handbook, so I can't answer it." (stopped by the relevance gate) |

## Knowledge base

**Source:** [US_Employee_Handbook_dataset on Kaggle](https://www.kaggle.com/datasets/abhilashjash/us-employee-handbook-dataset) by Abhilash Jash (Apache 2.0): a 34-page employee handbook PDF.

- The original PDF and its extracted text are kept unchanged in [knowledge_base/original/](knowledge_base/original/).
- The original is a fill-in-the-blank template (114 placeholders like `[one week]`), so it was converted into a concrete handbook for a fictional company, **Acme Corp**: [knowledge_base/acme_employee_handbook.md](knowledge_base/acme_employee_handbook.md) (about 8,900 words, 81 sections). No facts were invented; every value comes from the template. Each choice is documented in [knowledge_base/README.md](knowledge_base/README.md).

Because the company is fictional, the model can't know these policies from training. The no-knowledge-base baseline confirms this.

## Evaluation

**Why two question sets?** No model is trained here, but the system was still tuned by hand: the synonym list, the similarity threshold, one prompt rule and an evidence-checker fix were each added after seeing how it handled the development questions. So a score on those same questions is partly circular. "Held out" means questions kept out of that development loop: they never influenced a design decision.

- **Development set:** [eval/questions.json](eval/questions.json). 32 questions, each with an expected answer, the required facts and the handbook section that answers it:
  - 10 direct questions;
  - 5 paraphrased ("Do unused vacation days roll over?");
  - 4 conditional ("If I resign a year after relocation, do I repay it?");
  - 3 false-premise ("Since the dress code is formal business attire…");
  - **7 related-but-not-covered** (401(k), dental deductible, internet allowance, wedding leave, hotel limit, sick-day carry-over, stock options);
  - **3 off-topic** (CEO, headquarters, capital of France).
- **Held-out set:** [eval/questions_heldout.json](eval/questions_heldout.json). 25 questions written by a separate AI agent that read only the handbook, in casual employee wording ("when's payday?", "My grandma just passed away…"): 15 answerable and **10 not in the handbook** (8 related traps such as meal per diem, severance amount and gym reimbursement, plus 2 off-topic). Run once; the system was not changed afterwards.
- **Grading** is deterministic code, not an LLM judge. An answerable question is correct only if the system answers **and** includes every required fact; an unanswerable one is correct only if the system refuses.
- **Three configurations:** the full system, the system without the relevance gate, and the LLM with no knowledge base.
- **Results:** [eval/results/summary.md](eval/results/summary.md) (summary, per-question table, how results changed during development, caveats). Raw per-question CSVs are in [eval/results/](eval/results/).

The first run scored 96.9%. The single failure exposed a bug in the evidence checker, which was fixed and covered by a regression test. That story is in the report.

```bash
backend/venv/bin/python eval/run_eval.py              # all three runs (~25 min on an 8 GB M1)
backend/venv/bin/python eval/run_eval.py --runs full  # just the full system
backend/venv/bin/python eval/run_eval.py --set heldout  # the held-out set
backend/venv/bin/python eval/run_eval.py --regrade    # re-score saved answers, no model calls
backend/venv/bin/python eval/make_report.py           # rebuild summary.md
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
| `POST /api/ask` `{"question": "..."}` | Answer, `answerable`, `status` (`answered` / `gated` / `model_refused` / `unverified`), verified `sources` with quotes, all `retrieved` sections, latency |
| `GET /api/health` | Ollama and model availability |
| `GET /api/knowledge-base` | Indexed sections |

**Tests:** `cd backend && venv/bin/python -m pytest` (chunking, retrieval of the right section, evidence checker). Retrieval tests need Ollama running.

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
│   │   ├── runtime/                 # config.py, embeddings.py, qna.py (prompt, gate, evidence check)
│   │   ├── services/                # text_chunker.py, rag_pipeline.py (hybrid retrieval)
│   │   └── logger.py
│   └── tests/
├── frontend/src/                    # React 19 + Vite + MUI + Tailwind
│   ├── pages/assistant.tsx
│   ├── components/                  # AnswerCard, SourceList, QuestionInput, KnowledgeBaseSidebar
│   └── utils/api.ts
├── eval/                            # questions.json, questions_heldout.json, run_eval.py, make_report.py,
│                                    # results/, experiments/ (reranker experiment)
└── docs/                            # prompt_design.md, screenshots/
```

## Screenshots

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
| Fine-tuning the model on the handbook | Not used. The model would memorise instead of looking things up, couldn't cite sources and could still invent answers |
| Embeddings only, without BM25 | Not used. Measured: for "carry forward leave", embeddings alone ranked the PTO section 3rd; the hybrid ranks it 1st |
| Vector database (Chroma, Pinecone, …) | Not used. 81 chunks fit in memory as a NumPy array |
| Cross-encoder reranker | **Tested, not adopted yet.** See *Future improvements* |

## Limitations

- **Development-set scores are optimistic:** the synonym list and the 0.55 threshold were tuned on the development questions. The held-out set gives the unbiased score: 96% overall, 0% hallucination.
- **The model sometimes mislabels false-premise questions.** Held-out H05 ("Since unused PTO rolls over, how many days can I carry into next year?"): the model wrote the correct answer ("zero days can be carried over") but marked it "not answerable", so it was shown as not found, without a source. The very similar development question Q20 ("Can employees carry forward more than 10 days?") was answered correctly. The 4B model handles "No, …" questions better than "how many" questions built on a false assumption.
- **Casual wording can make retrieval miss.** While writing an earlier draft held-out set, two casual questions ("a beer at a company party", "my car broken into in the office car park") were refused because the right sections ranked 8th and 11th, outside the top 5 sent to the model. Both failures were refusals, not invented answers.
- **Latency:** about 10–25 s per answered question with a local 4B model on a laptop. A hosted model would be much faster; the LLM is configured through `LLM_MODEL` in `.env`.
- **No live URL:** the LLM runs locally through Ollama, so the project is demonstrated with screenshots instead of hosting.
- **The evidence check verifies quotes, not reasoning:** a real quote could still support a wrong conclusion. On this test set every answer was also read manually; one has awkward wording (Q16, noted in the report).
- **The synonym list** that maps everyday words to handbook terms (vacation → PTO) is hand-written for HR vocabulary.
- **Small test sets:** 57 questions on one document.

## Future improvements

- **Add a cross-encoder reranker (tested, not yet adopted).** The hand-written synonym list (vacation → PTO, carry → transfer) doesn't cover every casual wording, and it doesn't carry over to a new domain. A reranker re-reads the top 20 retrieved sections and reorders them by how well each one answers the question. I ran a retrieval-only experiment ([eval/experiments/reranker_experiment.py](eval/experiments/reranker_experiment.py)) to check whether the right section lands in the top 5:

  | | Current hybrid search | + MiniLM reranker (80 MB) | + BGE reranker base (1 GB) |
  |---|---|---|---|
  | Development set (22 answerable) | 22/22 | 22/22 | 21/22 |
  | Held-out set (15 answerable) | 15/15 | 15/15 | 15/15 |
  | Casual-wording misses (beer, car park) | 0/2 | **2/2** | 1/2 |
  | Added time per question (median) | – | ~0.4 s | ~3.8 s |

  MiniLM fixed both casual misses without breaking anything; the larger BGE model was slower and worse. I decided not to merge it into this version. The experiment measures retrieval only, not end-to-end answers, and its gain rests on just 2 questions. Adopting it means re-running both evaluations end to end, and testing it on a new set of unseen casual questions, since these two were used to choose it. That is the next step. It would not fix H05, which is a labelling problem, not a retrieval one.
- **Fix false-premise labelling (H05):** add a false-premise example to the prompt, or treat a "not answerable" reply whose text clearly contradicts the question ("cannot", "zero") as answered. Needs a fresh held-out set to measure fairly.
- **Independent human-written questions:** the held-out set was written by an AI agent. Questions from real employees or a classmate who hasn't seen the code would be a stronger test.
- **LLM-as-judge grading** alongside the keyword grader, to catch correct-but-confusing answers like Q16.

## License & attribution

Knowledge base derived from [US_Employee_Handbook_dataset](https://www.kaggle.com/datasets/abhilashjash/us-employee-handbook-dataset) by Abhilash Jash on Kaggle, licensed Apache 2.0. Acme Corp is a fictional company.
