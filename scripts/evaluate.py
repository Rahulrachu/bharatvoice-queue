#!/usr/bin/env python3
"""Evaluate language detection + triage on the synthetic dataset.

Writes docs/evaluation-report.md and docs/evaluation-report.json.
Honest scope: synthetic templates, so this measures rule coverage and
regression safety — not real-world clinical accuracy. Critical-urgency
recall is reported separately because missing an emergency is the
failure mode that matters.
"""
import csv, json, sys, time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from app.language import detect_lang  # noqa: E402
from app.triage import triage  # noqa: E402


def main():
    rows = list(csv.DictReader(
        (ROOT / "data" / "synthetic_requests.csv").open(encoding="utf-8")))
    lang_ok = intent_ok = urgency_ok = 0
    crit_total = crit_hit = 0
    per_lang, per_intent = defaultdict(Counter), defaultdict(Counter)
    confusion = Counter()
    start = time.time()
    for row in rows:
        lang, _, _ = detect_lang(row["text"])
        result = triage(row["text"])
        lang_ok += lang == row["language"]
        intent_ok += result["intent"] == row["intent"]
        urgency_ok += result["urgency"] == row["urgency"]
        per_lang[row["language"]]["total"] += 1
        per_lang[row["language"]]["ok"] += lang == row["language"]
        per_intent[row["intent"]]["total"] += 1
        per_intent[row["intent"]]["ok"] += result["intent"] == row["intent"]
        if row["urgency"] == "critical":
            crit_total += 1
            crit_hit += result["urgency"] == "critical"
        if result["intent"] != row["intent"]:
            confusion[(row["intent"], result["intent"])] += 1
    elapsed = time.time() - start
    n = len(rows)
    report = {
        "rows": n, "dataset": "data/synthetic_requests.csv (synthetic)",
        "language_accuracy": round(lang_ok / n, 4),
        "intent_accuracy": round(intent_ok / n, 4),
        "urgency_accuracy": round(urgency_ok / n, 4),
        "critical_recall": round(crit_hit / crit_total, 4) if crit_total else None,
        "critical_rows": crit_total,
        "per_language": {k: round(v["ok"] / v["total"], 4)
                         for k, v in sorted(per_lang.items())},
        "per_intent": {k: round(v["ok"] / v["total"], 4)
                       for k, v in sorted(per_intent.items())},
        "top_confusions": [{"expected": a, "predicted": b, "count": c}
                           for (a, b), c in confusion.most_common(10)],
        "throughput_rows_per_sec": round(n / elapsed),
        "note": "Synthetic-template evaluation: measures rule coverage and "
                "regression safety, not clinical accuracy. Human doctor "
                "approves every callback in production use.",
    }
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "evaluation-report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8")
    md = ["# Evaluation report — BharatVoice Queue", "",
          f"Dataset: {n:,} synthetic multilingual requests "
          "(`data/synthetic_requests.csv`, generated, no real patient data).", "",
          "| Metric | Score |", "|---|---:|",
          f"| Language detection accuracy | {report['language_accuracy']:.2%} |",
          f"| Intent accuracy | {report['intent_accuracy']:.2%} |",
          f"| Urgency accuracy | {report['urgency_accuracy']:.2%} |",
          f"| **Critical-urgency recall** | **{report['critical_recall']:.2%}** "
          f"({crit_hit}/{crit_total}) |",
          f"| Throughput | {report['throughput_rows_per_sec']:,} rows/sec |", "",
          "## Per language", "",
          *[f"- {k}: {v:.2%}" for k, v in report["per_language"].items()],
          "", "## Per intent", "",
          *[f"- {k}: {v:.2%}" for k, v in report["per_intent"].items()],
          "", "## Top confusions", "",
          *([f"- expected `{c['expected']}` → predicted `{c['predicted']}` "
             f"× {c['count']}" for c in report["top_confusions"]]
            or ["- none"]),
          "", f"> {report['note']}", "",
          "Regenerate: `python3 scripts/generate_dataset.py && "
          "python3 scripts/evaluate.py`"]
    (ROOT / "docs" / "evaluation-report.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
