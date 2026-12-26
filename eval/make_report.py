"""
Evaluation Report
Builds eval/results/summary.md from the results CSVs and summary.json of the final evaluation
Run from the project root: backend/venv/bin/python eval/make_report.py
"""

import csv
import json
from collections import Counter
from pathlib import Path
from typing import List, Dict, Any

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results"
QUESTIONS_FILE = EVAL_DIR / "questions.json"

RUN_LABELS = {
    "full": "Final system",
    "no_context": "Same LLM, no knowledge base",
    "no_gate": "Final system without relevance gate",
}

METRICS = [
    ("overall_accuracy", "Overall accuracy (all questions)"),
    ("answer_accuracy", "Answer accuracy (answerable questions)"),
    ("false_refusal_rate", "False refusal rate (answerable, but refused)"),
    ("wrong_answer_rate", "Wrong answer rate (answerable, wrong or missing facts)"),
    ("refusal_recall", "Correct refusals (unanswerable questions)"),
    ("hallucination_rate", "Hallucination rate (unanswerable, but answered in full)"),
    ("partial_on_unanswerable_rate", "Partly answered (unanswerable; checked by hand)"),
    ("retrieval_hit_at_k", "Retrieval hit@5 (gold section retrieved)"),
    ("citation_accuracy", "Citation accuracy (cited the gold section)"),
    ("median_latency_s", "Median latency (s)"),
]

SOURCE_GROUPS = [
    ("Held-out", "held-out", "Written by an independent AI agent that was given only the handbook "
                              "(no code, prompt, synonym list or other questions)"),
    ("Real questions", "real question", "Collected from public sources (Quora, HR FAQ pages, career sites) "
                                        "with the real-world set but never run before; links in `source_url`"),
    ("Brief example", "brief example", "The example from the problem statement (\"Can employees carry forward "
                                       "more than 10 days of leave?\")"),
]

# Findings from reading every answer of the final run by hand
MISSES = [
    "**F27 (unpaid bereavement leave): incomplete.** It answered \"three days of paid bereavement leave; if more "
    "time is needed, use PTO\" and skipped the sentence that answers the question: \"If you have to travel "
    "long-distance for a funeral or service, you can take two additional unpaid days off.\" It even listed unpaid "
    "leave as not covered.",
    "**F33 (exempt vs non-exempt for time-keeping): accurate but off the point asked.** It compared overtime, "
    "holiday pay and jury duty correctly, but missed the time-keeping point: non-exempt employees must record "
    "their overtime hours, and hourly staff use the timesheet software.",
    "**F22 (usual raise percentage; not in the handbook): honest partial.** It said pay increases are not "
    "guaranteed at reviews and listed the percentage as not covered. Counted as not correct because the grader "
    "only accepts a refusal for unanswerable questions; nothing was invented.",
]

PARTIALS_CORRECT = [
    "**F19** (dating a direct report \"as long as I tell HR\"): \"No, supervisors are not allowed to date their "
    "direct reports.\" The not-covered note (whether telling HR makes it allowed) is redundant but harmless.",
    "**F21** (hourly jury duty pay): one unpaid day; notes that local law may require pay.",
    "**F26, F37** (holiday pay): correct exempt / non-exempt rules; notes the specific case asked isn't spelled out.",
    "**F28** (notice when leaving for another job): two weeks, one month for specialised roles; notes that the "
    "reason for leaving isn't addressed.",
    "**F32** (leave payout when leaving): PTO paid with the final paycheck according to local law; notes that "
    "special cases aren't covered.",
]

REFUSAL_LAYERS = [
    "**Relevance gate:** F16 (Chicago weather), F24 (write a Python function) and F38 (log in to a MacBook) were "
    "refused in about a second, without calling the LLM.",
    "**Evidence check:** on F18 (weeks of severance pay) the model tried to answer, but its quote couldn't be "
    "found in the handbook, so the answer was discarded and shown as not found.",
    "**Grounded prompt:** the other 9 unanswerable questions were refused by the model itself.",
]

CAVEATS = [
    "**Small set.** 38 questions on one 8,900-word handbook; one question is 2.6 percentage points.",
    "**Run once.** Temperature is 0, but small timing and floating-point differences can still change an answer "
    "between runs.",
    "**Keyword grading checks facts, not wording or completeness of reasoning.** Every answer was also read by hand "
    "(above).",
    "**Not fully independent.** F01 is the brief's own example and informed the false-premise example in the "
    "prompt. The held-out questions were written by an AI agent, not by real employees.",
    "**Latency:** a local 4B model on an 8 GB M1 laptop. Gated questions take about a second.",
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


def metrics_table(summary: Dict[str, Any], runs: List[str]) -> List[str]:
    lines = [
        "| Metric | " + " | ".join(RUN_LABELS[r] for r in runs) + " |",
        "|---|" + "---|" * len(runs),
    ]
    for key, label in METRICS:
        values = [str(summary["runs"][r].get(key)) if key == "median_latency_s" else fmt(summary["runs"][r].get(key))
                  for r in runs]
        lines.append(f"| {label} | " + " | ".join(values) + " |")
    return lines


def composition_tables(questions: List[Dict[str, Any]]) -> List[str]:
    lines = ["| Source | Questions | Answerable | Not in the handbook | Description |", "|---|---|---|---|---|"]
    for name, prefix, description in SOURCE_GROUPS:
        group = [q for q in questions if q["source"].startswith(prefix)]
        answerable = sum(q["answerable"] for q in group)
        lines.append(f"| {name} | {len(group)} | {answerable} | {len(group) - answerable} | {description} |")

    categories = Counter(q["category"] for q in questions)
    lines += ["", "| Category | Questions |", "|---|---|",
              *[f"| {category} | {count} |" for category, count in categories.most_common()]]
    return lines


def question_table(rows: List[Dict[str, Any]]) -> List[str]:
    lines = [
        "| ID | Category | Question | Result | Status | Answer |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        mark = "✅" if row["is_correct"] == "True" else "❌"
        lines.append(
            f"| {row['id']} | {row['category']} | {short(row['question'], 80)} | {mark} {row['outcome']} | "
            f"{row['status']} | {short(row['answer'])} |"
        )
    return lines


def baseline_hallucinations() -> List[str]:
    rows = [r for r in load_rows("no_context") if r["outcome"] == "hallucination"]
    return [f"- **{r['id']}** \"{short(r['question'], 90)}\" → \"{short(r['answer'], 160)}\"" for r in rows]


def main():
    summary = json.loads((RESULTS_DIR / "summary.json").read_text())
    questions = json.loads(QUESTIONS_FILE.read_text())
    runs = [r for r in RUN_LABELS if r in summary["runs"]]

    lines = [
        "# Evaluation Results",
        "",
        f"Generated {summary['generated_at']} · model `{summary['llm_model']}` · top-k {summary['top_k']} · "
        f"similarity threshold {summary['similarity_threshold']}",
        "",
        "One evaluation set, run once on the final system. How the system got here (the development set, the "
        "held-out and real-world sets, the reranker experiment and each fix) is recorded in "
        "[../experiments/EXPERIMENTS.md](../experiments/EXPERIMENTS.md).",
        "",
        "## The evaluation set",
        "",
        f"[`eval/questions.json`](../questions.json): {len(questions)} questions, "
        f"{sum(q['answerable'] for q in questions)} answerable and "
        f"{sum(not q['answerable'] for q in questions)} with no answer in the handbook. The questions were picked "
        "by fixed rules, before the final run and without looking at results: every question that never "
        "influenced a design decision, minus ambiguous ones. Each question records its `source` and `original_id`.",
        "",
        *composition_tables(questions),
        "",
        "**Grading** is deterministic code, not an LLM judge. An answerable question is correct only if the "
        "system answers (fully or partly) **and** the answer contains every required fact (`must_include`). An "
        "unanswerable question is correct only if the system refuses. A full answer to it counts as a "
        "hallucination; a partial answer is counted separately and checked by hand.",
        "",
        "## Results",
        "",
        *metrics_table(summary, runs),
        "",
        "Retrieval and citation metrics don't apply to the no-knowledge-base baseline.",
        "",
        "Statuses of the final system: " + ", ".join(
            f"`{k}` {v}" for k, v in summary["runs"]["full"]["status_counts"].items()) + ".",
        "",
        "## Hand audit",
        "",
        "Every answer of the final run was read by hand.",
        "",
        "### Not counted as correct",
        "",
        *[f"- {item}" for item in MISSES],
        "",
        "Neither miss invents anything: the right section was retrieved and cited, but a 4B model summarised it "
        "in general and dropped the sentence behind the specific angle of the question. They were left unfixed "
        "on purpose: tuning the prompt on test questions would make this score no longer an honest measure. "
        "A larger model (`qwen3:8b`) answered F27 correctly in a separate test, quoting the unpaid-days sentence, "
        "so the cause is model size; it was not adopted because it took 18 minutes per answer on an 8 GB laptop "
        "(see the experiments record).",
        "",
        "### Partly answered, graded correct",
        "",
        *[f"- {item}" for item in PARTIALS_CORRECT],
        "",
        "### How the 13 correct refusals happened",
        "",
        *[f"- {item}" for item in REFUSAL_LAYERS],
        "",
        "### What the same LLM says without the handbook",
        "",
        "It answered 4 of the 14 unanswerable questions as if it knew Acme's policies:",
        "",
        *baseline_hallucinations(),
        "",
        "## Caveats",
        "",
        *[f"- {item}" for item in CAVEATS],
        "",
    ]

    for run_name in runs:
        rows = load_rows(run_name)
        if rows:
            lines += [f"## Per-question results: {RUN_LABELS[run_name]}", "", *question_table(rows), ""]

    (RESULTS_DIR / "summary.md").write_text("\n".join(lines))
    print(f"Wrote {RESULTS_DIR / 'summary.md'}")


if __name__ == "__main__":
    main()
