# Context-Aware Q&A Assistant

A question-answering system that answers **only** from a supplied knowledge base (an employee handbook), cites the exact sentence it used, and clearly says **"not in the handbook"** instead of guessing.

Everything runs locally: a 4B-parameter LLM and an embedding model through [Ollama](https://ollama.com), a FastAPI backend and a React frontend.

![Answered question with quoted source, and a question the handbook can't answer](docs/screenshots/03_not_in_knowledge_base.png)

## Results at a glance

32 test questions: 22 answerable, **10 with no answer in the handbook**. Full report: [eval/results/summary.md](eval/results/summary.md)

| | This system | Same LLM, no knowledge base |
|---|---|---|
| Correct answers (22 answerable questions) | **100%** | 18% |
| Correct "not in the handbook" (10 unanswerable) | **100%** | 50% |
| **Hallucinated answers** to unanswerable questions | **0%** | **50%** |
| Cited the right handbook section | 100% | – |

Without the handbook, the same model invents a 401(k) match, stock options, wedding leave and a hotel limit. With retrieval and the safeguards below, it refused all 10 unanswerable questions. Caveats (small test set, keyword grading, latency) are listed in the report.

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

- **Questions:** [eval/questions.json](eval/questions.json). 32 questions, each with an expected answer, the required facts and the handbook section that answers it:
  - 10 direct questions;
  - 5 paraphrased ("Do unused vacation days roll over?");
  - 4 conditional ("If I resign a year after relocation, do I repay it?");
  - 3 false-premise ("Since the dress code is formal business attire…");
  - **7 related-but-not-covered** (401(k), dental deductible, internet allowance, wedding leave, hotel limit, sick-day carry-over, stock options);
  - **3 off-topic** (CEO, headquarters, capital of France).
- **Grading** is deterministic code, not an LLM judge. An answerable question is correct only if the system answers **and** includes every required fact; an unanswerable one is correct only if the system refuses.
- **Three configurations:** the full system, the system without the relevance gate, and the LLM with no knowledge base.
- **Results:** [eval/results/summary.md](eval/results/summary.md) (summary, per-question table, how results changed during development, caveats). Raw per-question CSVs are in [eval/results/](eval/results/).

The first run scored 96.9%. The single failure exposed a bug in the evidence checker, which was fixed and covered by a regression test. That story is in the report.

```bash
backend/venv/bin/python eval/run_eval.py              # all three runs (~25 min on an 8 GB M1)
backend/venv/bin/python eval/run_eval.py --runs full  # just the full system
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
├── eval/                            # questions.json, run_eval.py, make_report.py, results/
└── docs/                            # prompt_design.md, screenshots/
```

## Screenshots

| Home | Answer with quoted source |
|---|---|
| ![Home](docs/screenshots/01_home.png) | ![Answered](docs/screenshots/02_answered_with_source.png) |

| Not in the knowledge base | Mobile |
|---|---|
| ![Not found](docs/screenshots/03_not_in_knowledge_base.png) | ![Mobile](docs/screenshots/04_mobile.png) |

## Limitations

- **Latency:** about 15–25 s per answered question with a local 4B model on a laptop. A hosted model would be much faster; the LLM is configured through `LLM_MODEL` in `.env`.
- **No live URL:** the LLM runs locally through Ollama, so the project is demonstrated with screenshots instead of hosting.
- **The evidence check verifies quotes, not reasoning:** a real quote could still support a wrong conclusion. On this test set every answer was also read manually; one has awkward wording (Q16, noted in the report).
- **The synonym list** that maps everyday words to handbook terms (vacation → PTO) is hand-written for HR vocabulary.
- **Small test set:** 32 questions on one document.

## License & attribution

Knowledge base derived from [US_Employee_Handbook_dataset](https://www.kaggle.com/datasets/abhilashjash/us-employee-handbook-dataset) by Abhilash Jash on Kaggle, licensed Apache 2.0. Acme Corp is a fictional company.
