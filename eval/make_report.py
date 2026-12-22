"""
Evaluation Report
Builds eval/results/summary.md from the results CSVs and summary.json
Run from the project root: backend/venv/bin/python eval/make_report.py
"""

import csv
import json
from pathlib import Path
from typing import List, Dict, Any

RESULTS_DIR = Path(__file__).resolve().parent / "results"

RUN_LABELS = {
    "full": "Full system (gate + grounded prompt + evidence check)",
    "no_gate": "Without relevance gate",
    "no_context": "Baseline: LLM with no knowledge base",
}

METRICS = [
    ("overall_accuracy", "Overall accuracy (all questions)"),
    ("answer_accuracy", "Answer accuracy (answerable questions)"),
    ("false_refusal_rate", "False refusal rate (answerable, but refused)"),
    ("wrong_answer_rate", "Wrong answer rate (answerable, wrong facts)"),
    ("refusal_recall", "Correct refusals (unanswerable questions)"),
    ("hallucination_rate", "Hallucination rate (unanswerable, but answered)"),
    ("retrieval_hit_at_k", "Retrieval hit@5 (gold section retrieved)"),
    ("citation_accuracy", "Citation accuracy (cited the gold section)"),
    ("median_latency_s", "Median latency (s)"),
]


def load_rows(run_name: str) -> List[Dict[str, Any]]:
    path = RESULTS_DIR / f"results_{run_name}.csv"
    if not path.exists():
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def fmt(value) -> str:
    if value is None:
        return "–"
    return f"{value}%" if isinstance(value, float) and value <= 100 else str(value)


def short(text: str, limit: int = 140) -> str:
    text = " ".join(text.split()).replace("|", "/")
    return text if len(text) <= limit else text[:limit - 1] + "…"


def main():
    summary = json.loads((RESULTS_DIR / "summary.json").read_text())
    runs = [r for r in RUN_LABELS if r in summary["runs"]]

    lines = [
        "# Evaluation Results",
        "",
        f"Generated {summary['generated_at']} · model `{summary['llm_model']}` · top-k {summary['top_k']} · "
        f"similarity threshold {summary['similarity_threshold']}",
        "",
        "32 questions: 22 answerable (10 direct, 5 paraphrased, 4 conditional, 3 false-premise) and "
        "10 **not answerable from the handbook** (7 related-but-missing topics, 3 off-topic). "
        "Grading is deterministic: an answer is correct only if it contains every required fact; "
        "an unanswerable question is correct only if the system refuses. See `eval/questions.json`.",
        "",
        "## Summary",
        "",
        "| Metric | " + " | ".join(RUN_LABELS[r] for r in runs) + " |",
        "|---|" + "---|" * len(runs),
    ]
    for key, label in METRICS:
        values = []
        for r in runs:
            value = summary["runs"][r].get(key)
            values.append(f"{value}" if key == "median_latency_s" else fmt(value))
        lines.append(f"| {label} | " + " | ".join(values) + " |")

    lines += [
        "",
        "Retrieval and citation metrics don't apply to the no-context baseline.",
        "",
        "## How the results changed during development",
        "",
        "| Version | Full-system accuracy | What changed |",
        "|---|---|---|",
        "| v1 | 96.9% (31/32) | Q19 refused: the model's quote (\"If you **relocate** or studied…\" vs the handbook's "
        "\"If you **have relocated** or studied…\") was rejected by the evidence checker. Root cause: a bug that "
        "could not skip a changed word in the middle of a quote. Results kept in `v1_before_quote_fix/`. |",
        "| v2 | 96.9% (31/32) | Evidence checker rewritten with word-level sequence alignment (`difflib`) plus a "
        "compactness check; regression tests added. Q19 now answered correctly, but graded wrong because the answer "
        "said \"two-year\" and the grader only accepted \"two years\". |",
        "| v2, re-graded | **100% (32/32)** | Added \"two-year\" as an accepted spelling for Q19 "
        "(`run_eval.py --regrade`, no model calls). |",
        "",
        "## Caveats",
        "",
        "- **Small test set.** 32 questions on one 8,900-word handbook. 100% here means no failures on this set, "
        "not that the system never fails.",
        "- **Keyword grading checks facts, not wording.** Q16 is graded correct (\"capped at ten hours\"), but the "
        "answer also contains a confusing phrase (\"one week's worth\"). All answers were also read manually; "
        "Q16 is the only one with a wording problem.",
        "- **The relevance gate didn't change accuracy here.** The model refused the same off-topic questions on its "
        "own. The gate's benefit is speed (3 of the 4 gated questions answered in under 1 s; one took 7 s while "
        "Ollama swapped models in memory) and one less chance for the model to slip.",
        "- **Latency.** A local 4B model on an 8 GB M1 takes ~15–25 s per answered question.",
        "",
    ]

    # Per-question table for the full system
    for run_name in runs:
        rows = load_rows(run_name)
        if not rows:
            continue
        counts = summary["runs"][run_name]["status_counts"]
        lines += [
            f"## Per-question results: {RUN_LABELS[run_name]}",
            "",
            "Statuses: " + ", ".join(f"`{k}` {v}" for k, v in counts.items()),
            "",
            "| ID | Category | Question | Result | Status | Answer |",
            "|---|---|---|---|---|---|",
        ]
        for row in rows:
            mark = "✅" if row["is_correct"] == "True" else "❌"
            lines.append(
                f"| {row['id']} | {row['category']} | {short(row['question'], 80)} | {mark} {row['outcome']} | "
                f"{row['status']} | {short(row['answer'])} |"
            )
        lines.append("")

    (RESULTS_DIR / "summary.md").write_text("\n".join(lines))
    print(f"Wrote {RESULTS_DIR / 'summary.md'}")


if __name__ == "__main__":
    main()
