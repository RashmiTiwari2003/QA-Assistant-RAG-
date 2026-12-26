"""
Reranker Experiment (retrieval only; the reranker was tested and NOT adopted)
Does a cross-encoder reranker over the top-20 hybrid candidates put the gold section in the top 5 more often?
No LLM calls; measures retrieval only, not end-to-end answers.

Setup:  backend/venv/bin/pip install fastembed==0.10.0   (not in requirements.txt: the reranker isn't adopted)
Run from the project root: backend/venv/bin/python eval/experiments/reranker_experiment.py

Groups:
  dev        answerable questions from question_sets/questions_dev.json
  heldout    answerable questions from question_sets/questions_heldout.json
  casual     two casual-wording questions that retrieval missed (from an earlier draft held-out set);
             they were used to choose the reranker, so they are not an unbiased test
"""

import json
import sys
import time
from pathlib import Path
from typing import List, Dict, Any

EVAL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EVAL_DIR.parent / "backend"))

from fastembed.rerank.cross_encoder import TextCrossEncoder  # noqa: E402
from app.services.rag_pipeline import rag_pipeline  # noqa: E402

RERANKER_MODELS = ["Xenova/ms-marco-MiniLM-L-6-v2", "BAAI/bge-reranker-base"]
CANDIDATES = 20
TOP_K = 5

CASUAL_QUESTIONS = [
    {"question": "Am I allowed to have a beer at a company party?", "gold_section": "Alcohol", "answerable": True},
    {"question": "Who pays if my own car gets broken into in the office car park?",
     "gold_section": "Parking", "answerable": True},
]


def gold_in_top_k(results: List[Dict[str, Any]], gold_section: str) -> bool:
    return any(gold_section in result['section'] for result in results[:TOP_K])


def main():
    rag_pipeline.load_knowledge_base()
    groups = {
        "dev": json.loads((EVAL_DIR / "experiments" / "question_sets" / "questions_dev.json").read_text()),
        "heldout": json.loads((EVAL_DIR / "experiments" / "question_sets" / "questions_heldout.json").read_text()),
        "casual": CASUAL_QUESTIONS,
    }
    groups = {name: [q for q in questions if q["answerable"]] for name, questions in groups.items()}

    # Step 1: Hybrid retrieval candidates (top 20) for every question
    candidates = {q["question"]: rag_pipeline.query_documents(q["question"], top_k=CANDIDATES)
                  for questions in groups.values() for q in questions}

    print("Current hybrid search:")
    for name, questions in groups.items():
        hits = sum(gold_in_top_k(candidates[q["question"]], q["gold_section"]) for q in questions)
        print(f"  {name:8} hit@{TOP_K} {hits}/{len(questions)}")

    # Step 2: Rerank the candidates with each model
    for model_name in RERANKER_MODELS:
        model = TextCrossEncoder(model_name=model_name)
        print(f"\n{model_name}:")
        timings, misses = [], []
        for name, questions in groups.items():
            hits = 0
            for q in questions:
                chunks = candidates[q["question"]]
                documents = [f"{chunk['section']}\n{chunk['content']}" for chunk in chunks]
                start_time = time.perf_counter()
                scores = list(model.rerank(q["question"], documents))
                timings.append(time.perf_counter() - start_time)
                reranked = [chunks[i] for i in sorted(range(len(chunks)), key=lambda i: -scores[i])]
                if gold_in_top_k(reranked, q["gold_section"]):
                    hits += 1
                else:
                    misses.append(f"{name}: {q['question']} -> ranked first: {reranked[0]['section']}")
            print(f"  {name:8} hit@{TOP_K} {hits}/{len(questions)}")
        timings.sort()
        print(f"  rerank time per question: median {timings[len(timings) // 2] * 1000:.0f} ms")
        for miss in misses:
            print(f"  miss  {miss}")


if __name__ == "__main__":
    main()
