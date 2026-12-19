"""Build summary JSON, result CSVs, SQL query files and charts (P54 SAMPLE)."""
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from evaluate import build_db, evaluate_all, run_query
from questions import QUESTIONS, TAXONOMY

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
plt.rcParams.update({"font.size": 10, "axes.titlesize": 12,
                     "axes.labelsize": 10, "figure.dpi": 150})
NAVY, TEAL, RED, AMBER, GREY = "#1f3a5f", "#1b9aaa", "#c0392b", "#e67e22", "#7f8c8d"


def scalar(sql):
    return run_query(sql)[1][0][0]


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    build_db()
    results = evaluate_all()
    by_id = {r["question_id"]: r for r in results}

    counts = {t: scalar(f"SELECT COUNT(*) FROM {t}") for t in
              ["customers", "products", "orders", "order_items", "payments"]}
    passed = sum(r["candidate_verdict"] == "pass" for r in results)
    corrected = sum(r["corrected_verdict"] == "pass" for r in results)
    severity = Counter(r["severity"] for r in results)
    scalar_errors = sorted(r["scalar_pct_error"] for r in results
                           if r["scalar_pct_error"] not in (None, 0.0))
    taxonomy_rows = []
    for cat, (label, rule) in TAXONOMY.items():
        qs = [r for r in results if r["defect_category"] == cat]
        taxonomy_rows.append({
            "defect_category": cat, "label": label, "review_rule": rule,
            "questions": len(qs),
            "candidate_pass": sum(r["candidate_verdict"] == "pass" for r in qs),
            "candidate_fail": sum(r["candidate_verdict"] == "fail" for r in qs),
            "silently_wrong": sum(r["severity"] == "silently_wrong" for r in qs),
            "loud_error": sum(r["severity"] == "loud_error" for r in qs),
        })

    summary = {
        "pack": "P54 Text-to-SQL Evaluation & Query Review Pack",
        "business_sample": "Karwan General Trading Wholesale (fictional)",
        "data": "SAMPLE synthetic data, seed 54; no LLM was run -- candidate "
                "SQL is hand-written to represent typical AI drafting errors",
        "period": "2025-07-01 to 2026-06-30 (plus planted boundary orders)",
        "row_counts": counts,
        "completed_orders": scalar(
            "SELECT COUNT(*) FROM orders WHERE status='completed'"),
        "guest_orders_null_customer": scalar(
            "SELECT COUNT(*) FROM orders WHERE customer_id IS NULL"),
        "net_revenue_completed_pkr": scalar(
            "SELECT ROUND(SUM(oi.quantity*oi.unit_price_pkr*"
            "(1-COALESCE(o.discount_pct,0)/100.0)),2) FROM orders o "
            "JOIN order_items oi ON oi.order_id=o.order_id "
            "WHERE o.status='completed'"),
        "collected_paid_pkr": scalar(
            "SELECT SUM(amount_pkr) FROM payments WHERE payment_status='paid'"),
        "questions": len(results),
        "defect_categories": len([c for c in TAXONOMY if c != "none_correct"]),
        "candidate_pass_before": passed,
        "candidate_fail_before": len(results) - passed,
        "execution_accuracy_before_pct": round(100.0 * passed / len(results), 2),
        "corrected_pass_after": corrected,
        "execution_accuracy_after_pct": round(100.0 * corrected / len(results), 2),
        "silently_wrong": severity["silently_wrong"],
        "loud_error": severity["loud_error"],
        "empty_result_failures": sum(
            r["failure_mode"] == "empty_result" for r in results),
        "scalar_questions_with_error": len(scalar_errors),
        "median_scalar_pct_error": round(statistics.median(scalar_errors), 2),
        "max_scalar_pct_error": max(scalar_errors),
        "taxonomy": taxonomy_rows,
    }
    (OUT / "evaluation_summary_SAMPLE.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    with open(OUT / "per_question_results_SAMPLE.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["question_id", "question", "defect_category",
                    "candidate_verdict", "severity", "failure_mode",
                    "corrected_verdict", "gold_rows", "candidate_rows",
                    "scalar_pct_error", "max_numeric_delta", "first_diff_row",
                    "gold_hash", "candidate_hash", "corrected_hash",
                    "candidate_error", "explanation"])
        for q in QUESTIONS:
            r = by_id[q["id"]]
            w.writerow([q["id"], q["question"], q["defect_category"],
                        r["candidate_verdict"], r["severity"], r["failure_mode"],
                        r["corrected_verdict"], r["gold_rows"],
                        r["candidate_rows"], r["scalar_pct_error"],
                        r["max_numeric_delta"], r["first_diff_row"],
                        r["gold_hash"], r["candidate_hash"], r["corrected_hash"],
                        r["candidate_error"], q["explanation"]])

    with open(OUT / "taxonomy_scorecard_SAMPLE.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(taxonomy_rows[0].keys()))
        w.writeheader()
        w.writerows(taxonomy_rows)

    with open(OUT / "scorecard_SAMPLE.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["metric", "value"])
        for key in ["questions", "defect_categories", "candidate_pass_before",
                    "candidate_fail_before", "execution_accuracy_before_pct",
                    "corrected_pass_after", "execution_accuracy_after_pct",
                    "silently_wrong", "loud_error", "empty_result_failures",
                    "scalar_questions_with_error", "median_scalar_pct_error",
                    "max_scalar_pct_error", "completed_orders",
                    "net_revenue_completed_pkr", "collected_paid_pkr"]:
            w.writerow([key, summary[key]])

    # Reviewable SQL files, generated deterministically from questions.py.
    for fname, field, title in [
            ("01_gold_queries.sql", "gold_sql", "Gold (correct) SQL"),
            ("02_candidate_queries.sql", "candidate_sql",
             "Candidate AI-drafted SQL (simulated, hand-written; no LLM run)"),
            ("03_corrected_queries.sql", "corrected_sql", "Corrected SQL")]:
        lines = [f"-- P54 {title} (SAMPLE, fictional business)", ""]
        for q in QUESTIONS:
            lines += [f"-- {q['id']}: {q['question']}",
                      f"-- defect_category: {q['defect_category']}",
                      q[field] + ";", ""]
        (ROOT / "sql" / fname).write_text("\n".join(lines), encoding="utf-8")

    _charts(summary, taxonomy_rows)
    return summary, results


def _charts(summary, taxonomy_rows):
    # 1. Accuracy before / after correction.
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    vals = [summary["execution_accuracy_before_pct"],
            summary["execution_accuracy_after_pct"]]
    bars = ax.bar(["AI-drafted\ncandidate SQL", "After review\n& correction"],
                  vals, color=[RED, TEAL], width=0.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.1f}%",
                ha="center", fontweight="bold")
    ax.set_ylim(0, 112)
    ax.set_ylabel("Execution accuracy (% of 30 questions)")
    ax.set_title("Execution accuracy: before vs after review (SAMPLE)")
    fig.tight_layout()
    fig.savefig(OUT / "accuracy_before_after.png")
    plt.close(fig)

    # 2. Failures by defect category.
    rows = [r for r in taxonomy_rows if r["defect_category"] != "none_correct"]
    rows.sort(key=lambda r: (r["candidate_fail"], r["label"]))
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.barh([r["label"] for r in rows], [r["candidate_fail"] for r in rows],
            color=NAVY)
    for i, r in enumerate(rows):
        ax.text(r["candidate_fail"] + 0.05, i, str(r["candidate_fail"]),
                va="center", fontweight="bold")
    ax.set_xlabel("Candidate queries failing (of 30 questions)")
    ax.set_title("Failures by defect category (SAMPLE)")
    ax.set_xlim(0, 3.45)
    fig.tight_layout()
    fig.savefig(OUT / "failures_by_category.png")
    plt.close(fig)

    # 3. Severity split.
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    labels = ["Correct", "Silently wrong\n(ran, wrong answer)",
              "Loud error\n(caught immediately)"]
    vals = [summary["candidate_pass_before"], summary["silently_wrong"],
            summary["loud_error"]]
    bars = ax.bar(labels, vals, color=[TEAL, RED, AMBER], width=0.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.4, str(v),
                ha="center", fontweight="bold")
    ax.set_ylim(0, max(vals) * 1.18)
    ax.set_ylabel("Questions (of 30)")
    ax.set_title("Most wrong SQL does not crash (SAMPLE)")
    fig.tight_layout()
    fig.savefig(OUT / "severity_split.png")
    plt.close(fig)

    # 4. Monthly revenue: gold vs naive all-status (status trap impact).
    _, gold = run_query(
        "SELECT strftime('%Y-%m', o.ordered_at), ROUND(SUM(oi.quantity*"
        "oi.unit_price_pkr*(1-COALESCE(o.discount_pct,0)/100.0))/1000000.0,2) "
        "FROM orders o JOIN order_items oi ON oi.order_id=o.order_id "
        "WHERE o.status='completed' AND o.ordered_at>='2025-07-01' "
        "AND o.ordered_at<'2026-07-01' GROUP BY 1 ORDER BY 1")
    _, naive = run_query(
        "SELECT strftime('%Y-%m', o.ordered_at), ROUND(SUM(oi.quantity*"
        "oi.unit_price_pkr*(1-COALESCE(o.discount_pct,0)/100.0))/1000000.0,2) "
        "FROM orders o JOIN order_items oi ON oi.order_id=o.order_id "
        "WHERE o.ordered_at>='2025-07-01' AND o.ordered_at<'2026-07-01' "
        "GROUP BY 1 ORDER BY 1")
    months = [r[0] for r in gold]
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    ax.plot(months, [r[1] for r in gold], marker="o", color=TEAL,
            label="Gold: completed only")
    ax.plot(months, [r[1] for r in naive], marker="s", color=RED,
            label="Naive: all statuses (Q07 defect)")
    ax.fill_between(months, [r[1] for r in gold], [r[1] for r in naive],
                    color=RED, alpha=0.12)
    ax.set_ylabel("Net revenue (PKR millions)")
    ax.set_title("Missing status filter inflates every month (SAMPLE)")
    ax.tick_params(axis="x", rotation=45)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "monthly_revenue_gold_vs_naive.png")
    plt.close(fig)


if __name__ == "__main__":
    s, _ = build()
    print(json.dumps({k: v for k, v in s.items() if k != "taxonomy"}, indent=2))
