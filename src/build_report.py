"""PDF report for P54 (SAMPLE), built from evaluation_summary_SAMPLE.json."""
import csv
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
NAVY = colors.HexColor("#1f3a5f")
TEAL = colors.HexColor("#1b9aaa")
LIGHT = colors.HexColor("#eaf2f8")


def fmt(n):
    return f"{n:,}" if isinstance(n, int) else f"{n:,.2f}"


def build():
    s = json.loads((OUT / "evaluation_summary_SAMPLE.json").read_text())
    with open(OUT / "per_question_results_SAMPLE.csv", newline="",
              encoding="utf-8") as fh:
        results = list(csv.DictReader(fh))

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], textColor=NAVY,
                        fontSize=20, leading=24)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=NAVY)
    body = ParagraphStyle("body", parent=styles["BodyText"], leading=14.5)
    small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=11)

    def table(data, widths, header=True):
        t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
        style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b9c9d6")),
                 ("VALIGN", (0, 0), (-1, -1), "TOP"),
                 ("FONTSIZE", (0, 0), (-1, -1), 9),
                 ("TOPPADDING", (0, 0), (-1, -1), 4),
                 ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
        if header:
            style += [("BACKGROUND", (0, 0), (-1, 0), NAVY),
                      ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                      ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        t.setStyle(TableStyle(style))
        return t

    story = [
        Paragraph("Text-to-SQL Evaluation &amp; Query Review Pack", h1),
        Paragraph("P54 &middot; SAMPLE delivery &middot; Karwan General Trading "
                  "Wholesale (fictional)", body),
        Spacer(1, 4 * mm),
        Paragraph(
            "<b>Honest scope.</b> The business and all data are synthetic "
            "(seed 54). No LLM was run: the candidate &ldquo;AI-drafted&rdquo; "
            "SQL is hand-written to represent typical AI drafting errors, "
            "6 correct and 24 each carrying one clear defect. Gold SQL "
            "encodes the documented business rules. Every query was "
            "actually executed on SQLite through a read-only safety guard "
            "and compared result-set to result-set. This pack proves the "
            "review method; it does not measure any real AI model.", body),
        Spacer(1, 3 * mm),
        Paragraph("Scorecard", h2),
        table([
            ["Metric", "Before review", "After review & correction"],
            ["Execution accuracy",
             f"{s['candidate_pass_before']}/{s['questions']} "
             f"({s['execution_accuracy_before_pct']}%)",
             f"{s['corrected_pass_after']}/{s['questions']} "
             f"({s['execution_accuracy_after_pct']}%)"],
            ["Silently wrong (ran, wrong answer)", str(s["silently_wrong"]), "0"],
            ["Loud errors", str(s["loud_error"]), "0"],
            ["Empty-result failures", str(s["empty_result_failures"]), "0"],
        ], [70 * mm, 45 * mm, 55 * mm]),
        Spacer(1, 3 * mm),
        Paragraph(
            f"The SAMPLE database holds {fmt(s['row_counts']['orders'])} orders "
            f"({fmt(s['completed_orders'])} completed), "
            f"{fmt(s['row_counts']['order_items'])} order lines, "
            f"{fmt(s['row_counts']['payments'])} payments, "
            f"{fmt(s['row_counts']['customers'])} customers and "
            f"{fmt(s['row_counts']['products'])} products over "
            f"{s['period']}. Net completed revenue is PKR "
            f"{fmt(s['net_revenue_completed_pkr'])} and collected paid "
            f"payments are PKR {fmt(s['collected_paid_pkr'])} -- the two "
            "reconcile, which is exactly the kind of cross-check a reviewer "
            "runs before believing either number.", body),
        Spacer(1, 3 * mm),
        Paragraph(
            f"Of the {s['scalar_questions_with_error']} failing questions "
            f"with a single-number answer, the median error was "
            f"{s['median_scalar_pct_error']}% and the worst was "
            f"{s['max_scalar_pct_error']}% (a COUNT where COUNT DISTINCT "
            "belonged). Only one failure crashed; the other "
            f"{s['silently_wrong']} returned a plausible-looking wrong "
            "number. That is the whole case for execution-based review: "
            "reading AI SQL is not enough, you have to run it against "
            "known answers.", body),
        Spacer(1, 4 * mm),
        Image(str(OUT / "accuracy_before_after.png"), width=125 * mm,
              height=76 * mm),
        Spacer(1, 3 * mm),
        Image(str(OUT / "severity_split.png"), width=125 * mm, height=76 * mm),
        PageBreak(),
        Paragraph("Defect taxonomy", h2),
        Paragraph(
            "Each defective candidate carries exactly one defect, so the "
            "scorecard attributes every failure to a reviewable cause. "
            "The review rule is what a human (or a semantic layer) checks "
            "before the query is trusted.", body),
        Spacer(1, 3 * mm),
        table([["Category", "Qs", "Fail", "Review rule"]] +
              [[t["label"], str(t["questions"]), str(t["candidate_fail"]),
                Paragraph(t["review_rule"], small)]
               for t in s["taxonomy"] if t["defect_category"] != "none_correct"],
              [42 * mm, 12 * mm, 12 * mm, 104 * mm]),
        Spacer(1, 4 * mm),
        Image(str(OUT / "failures_by_category.png"), width=150 * mm,
              height=96 * mm),
        Spacer(1, 3 * mm),
        Image(str(OUT / "monthly_revenue_gold_vs_naive.png"), width=155 * mm,
              height=82 * mm),
        PageBreak(),
        Paragraph("Per-question results", h2),
        Paragraph(
            "Full SQL for every question is in sql/01_gold_queries.sql, "
            "sql/02_candidate_queries.sql and sql/03_corrected_queries.sql; "
            "hashes, row counts and numeric deltas are in "
            "outputs/per_question_results_SAMPLE.csv.", body),
        Spacer(1, 3 * mm),
        table([["ID", "Question", "Defect", "Verdict", "Severity",
                "Scalar % err"]] +
              [[r["question_id"], Paragraph(r["question"], small),
                r["defect_category"], r["candidate_verdict"], r["severity"],
                r["scalar_pct_error"] or "—"] for r in results],
              [12 * mm, 62 * mm, 42 * mm, 18 * mm, 24 * mm, 20 * mm]),
        Spacer(1, 4 * mm),
        Paragraph("Method and limits", h2),
        Paragraph(
            "Gold, candidate and corrected SQL all pass a read-only guard "
            "(single SELECT/WITH, no comments, no DML/DDL keywords, no "
            "sqlite system tables) and run on a read-only SQLite connection "
            "with a write-denying authorizer, row cap and instruction "
            "budget. Result sets are compared in order with numeric "
            "tolerance; corrected queries are regression-tested to "
            "reproduce gold exactly. Headline numbers are recomputed a "
            "second way in plain Python from the raw CSVs "
            "(src/checks.py).", body),
        Spacer(1, 2 * mm),
        Paragraph(
            "Limits, stated plainly: candidate SQL is simulated, so the "
            f"{s['execution_accuracy_before_pct']}% starting accuracy "
            "describes this defect set, not any "
            "real model. Gold answers are only as right as the documented "
            "business rules -- on a real engagement those rules are agreed "
            "with the client first. SQLite dialect details (integer "
            "division, text comparison) differ from Postgres/BigQuery; the "
            "taxonomy transfers, individual queries need dialect review. "
            "The guard is a review gate, not a substitute for database "
            "read-only roles.", body),
    ]
    path = OUT / "text_to_sql_evaluation_report_SAMPLE.pdf"
    SimpleDocTemplate(str(path), pagesize=A4,
                      leftMargin=15 * mm, rightMargin=15 * mm,
                      topMargin=15 * mm, bottomMargin=15 * mm,
                      title="P54 Text-to-SQL Evaluation (SAMPLE)").build(story)
    return path


if __name__ == "__main__":
    print(build())
