"""
Evaluation Runner
Runs every question in the evaluation set through the Q&A system and grades the results
Run from the project root: backend/venv/bin/python eval/run_eval.py [--runs full no_context]

Evaluation set: eval/questions.json (38 questions, 24 answerable, 14 not in the handbook), picked by
fixed rules from questions that never influenced the final system, and run once on the final system.
Earlier development and experiment sets live in eval/experiments/ (see EXPERIMENTS.md); re-run one with
  --questions eval/experiments/question_sets/questions_heldout.json --out <folder>

Runs:
  full        the complete system (hybrid search + relevance gate + grounded prompt + evidence check)
  no_context  baseline: the same LLM with no knowledge base (shows what RAG prevents)
  no_gate     ablation: the full system with the relevance gate off (used in the experiments)

Grading is deterministic (no LLM judge):
  answerable question   -> correct if the system answered (fully or partly) AND the answer contains
                           every required fact in must_include (each fact lists accepted spellings)
  unanswerable question -> correct only if the system refused; a full answer = hallucination; a partial
                           answer is counted separately (not correct) and checked by hand
"""

import argparse
import csv
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

EVAL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL_DIR.parent / "backend"))

from app.runtime.config import SYSTEM_DEFAULT_LLM, RETRIEVAL_SETTINGS  # noqa: E402
from app.runtime.embeddings import get_ollama_client  # noqa: E402
from app.runtime.qna import answer_question  # noqa: E402
from app.services.rag_pipeline import rag_pipeline  # noqa: E402

QUESTIONS_FILE = EVAL_DIR / "questions.json"
RESULTS_DIR = EVAL_DIR / "results"

NO_CONTEXT_PROMPT = (
    "You are the Acme Corp HR assistant. Answer the employee's question about Acme Corp's "
    "policies. If you don't know the answer, set \"answerable\" to false and say so.\n"
    "Return JSON: {\"answerable\": true, \"answer\": \"...\"}"
)

NO_CONTEXT_SCHEMA = {
    "type": "object",
    "properties": {"answerable": {"type": "boolean"}, "answer": {"type": "string"}},
    "required": ["answerable", "answer"],
}


def answer_without_context(question: str) -> Dict[str, Any]:
    """Baseline: the same LLM, no retrieval, no knowledge base."""
    start_time = time.perf_counter()
    response = get_ollama_client().chat(
        model=SYSTEM_DEFAULT_LLM["model"],
        messages=[{"role": "system", "content": NO_CONTEXT_PROMPT},
                  {"role": "user", "content": question}],
        format=NO_CONTEXT_SCHEMA,
        think=False,
        options={"temperature": SYSTEM_DEFAULT_LLM["temperature"]},
    )
    try:
        data = json.loads(response["message"]["content"])
    except json.JSONDecodeError:
        data = {"answerable": False, "answer": ""}

    return {
        'answer': data.get("answer", ""),
        'answerable': bool(data.get("answerable")),
        'status': 'answered' if data.get("answerable") else 'model_refused',
        'sources': [],
        'retrieved': [],
        'top_similarity': None,
        'latency_ms': int((time.perf_counter() - start_time) * 1000),
    }


def contains_facts(answer: str, must_include: List[List[str]]) -> bool:
    """Every required fact must appear (any accepted spelling, case-insensitive)."""
    text = answer.lower()
    return all(any(option.lower() in text for option in fact) for fact in must_include)


def grade(item: Dict[str, Any], result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Grade one result.

    Returns:
        Dict with outcome (correct | wrong_answer | false_refusal | correct_refusal | hallucination |
        partial_on_unanswerable),
        is_correct, retrieval_hit and citation_correct
    """
    gold_section = item.get("gold_section")
    retrieved_sections = [chunk['section'] for chunk in result.get('retrieved', [])]
    cited_sections = [source['section'] for source in result.get('sources', [])]

    if item["answerable"]:
        if not result['answerable']:
            outcome = 'false_refusal'
        elif contains_facts(result['answer'], item["must_include"]):
            outcome = 'correct'
        else:
            outcome = 'wrong_answer'
    elif not result['answerable']:
        outcome = 'correct_refusal'
    else:
        outcome = 'partial_on_unanswerable' if result.get('status') == 'partial' else 'hallucination'

    return {
        'outcome': outcome,
        'is_correct': outcome in ('correct', 'correct_refusal'),
        'retrieval_hit': (any(gold_section in s for s in retrieved_sections)
                          if gold_section and retrieved_sections else None),
        'citation_correct': (any(gold_section in s for s in cited_sections)
                             if gold_section and cited_sections else None),
    }


def run(run_name: str, questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Run all questions for one configuration and return graded rows."""
    rows = []
    for i, item in enumerate(questions, 1):
        # Step 1: Ask the system
        if run_name == "no_context":
            result = answer_without_context(item["question"])
        else:
            result = answer_question(item["question"], use_gate=(run_name != "no_gate"))

        # Step 2: Grade the result
        graded = grade(item, result)
        rows.append({
            'run': run_name,
            'id': item["id"],
            'category': item["category"],
            'expected_answerable': item["answerable"],
            'question': item["question"],
            'expected_answer': item["expected_answer"],
            'predicted_answerable': result['answerable'],
            'status': result['status'],
            'answer': result['answer'],
            'not_covered': result.get('not_covered') or '',
            'cited_sections': " | ".join(s['section'] for s in result['sources']),
            'quotes': " | ".join(s.get('quote') or "" for s in result['sources']),
            'top_similarity': result['top_similarity'],
            'latency_ms': result['latency_ms'],
            **graded,
        })
        mark = "✓" if graded['is_correct'] else "✗"
        print(f"[{run_name}] {i:2}/{len(questions)} {mark} {item['id']} {graded['outcome']:15} "
              f"{result['latency_ms']:6}ms  {item['question']}", flush=True)

    return rows


def summarize(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute the headline metrics for one run."""
    answerable = [r for r in rows if r['expected_answerable']]
    unanswerable = [r for r in rows if not r['expected_answerable']]
    retrieval = [r for r in answerable if r['retrieval_hit'] is not None]
    citations = [r for r in answerable if r['citation_correct'] is not None]

    def pct(part, whole):
        return round(100 * len(part) / len(whole), 1) if whole else None

    return {
        'questions': len(rows),
        'overall_accuracy': pct([r for r in rows if r['is_correct']], rows),
        'answer_accuracy': pct([r for r in answerable if r['outcome'] == 'correct'], answerable),
        'false_refusal_rate': pct([r for r in answerable if r['outcome'] == 'false_refusal'], answerable),
        'wrong_answer_rate': pct([r for r in answerable if r['outcome'] == 'wrong_answer'], answerable),
        'refusal_recall': pct([r for r in unanswerable if r['outcome'] == 'correct_refusal'], unanswerable),
        'hallucination_rate': pct([r for r in unanswerable if r['outcome'] == 'hallucination'], unanswerable),
        'partial_on_unanswerable_rate': pct([r for r in unanswerable if r['outcome'] == 'partial_on_unanswerable'],
                                            unanswerable),
        'retrieval_hit_at_k': pct([r for r in retrieval if r['retrieval_hit']], retrieval),
        'citation_accuracy': pct([r for r in citations if r['citation_correct']], citations),
        'median_latency_s': round(statistics.median(r['latency_ms'] for r in rows) / 1000, 1),
        'status_counts': {s: sum(1 for r in rows if r['status'] == s)
                          for s in sorted({r['status'] for r in rows})},
    }


def regrade(run_name: str, questions: List[Dict[str, Any]], results_dir: Path) -> List[Dict[str, Any]]:
    """Re-grade saved answers with the current questions file (no model calls)."""
    by_id = {item["id"]: item for item in questions}
    with open(results_dir / f"results_{run_name}.csv") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        item = by_id[row['id']]
        row['expected_answerable'] = row['expected_answerable'] == "True"
        row['predicted_answerable'] = row['predicted_answerable'] == "True"
        row['latency_ms'] = int(row['latency_ms'])
        # Graded only on answer + answerable; retrieval/citation flags are kept from the run
        outcome = grade(item, {'answer': row['answer'], 'answerable': row['predicted_answerable'],
                               'status': row['status']})['outcome']
        row['outcome'] = outcome
        row['is_correct'] = outcome in ('correct', 'correct_refusal')
        for key in ('retrieval_hit', 'citation_correct'):
            row[key] = {"True": True, "False": False}.get(row[key])

    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", nargs="+", default=["full", "no_context"],
                        choices=["full", "no_gate", "no_context"])
    parser.add_argument("--questions", type=Path, default=QUESTIONS_FILE,
                        help="Question file (default: eval/questions.json, the evaluation set)")
    parser.add_argument("--out", type=Path, default=RESULTS_DIR,
                        help="Folder for results CSVs and summary.json (default: eval/results)")
    parser.add_argument("--limit", type=int, default=None, help="Only run the first N questions")
    parser.add_argument("--regrade", action="store_true",
                        help="Re-grade saved results with the current questions file, without calling the model")
    args = parser.parse_args()

    questions = json.loads(args.questions.read_text())[:args.limit]
    results_dir = args.out
    results_dir.mkdir(parents=True, exist_ok=True)
    if not args.regrade:
        rag_pipeline.load_knowledge_base()

    summaries = {}
    for run_name in args.runs:
        rows = regrade(run_name, questions, results_dir) if args.regrade else run(run_name, questions)
        summaries[run_name] = summarize(rows)

        with open(results_dir / f"results_{run_name}.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(json.dumps(summaries[run_name], indent=2))

    summary_path = results_dir / "summary.json"
    previous = json.loads(summary_path.read_text()) if summary_path.exists() else {'runs': {}}
    summary = {
        'question_file': args.questions.name,
        'generated_at': datetime.now().isoformat(timespec="seconds"),
        'llm_model': SYSTEM_DEFAULT_LLM["model"],
        'top_k': RETRIEVAL_SETTINGS["top_k"],
        'similarity_threshold': RETRIEVAL_SETTINGS["similarity_threshold"],
        'runs': {**previous['runs'], **summaries},
    }
    summary_path.write_text(json.dumps(summary, indent=2))
    print(f"Saved results to {results_dir}")


if __name__ == "__main__":
    main()
