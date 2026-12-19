"""Excel workbook with LIVE formulas over the results table (P54 SAMPLE).

Dashboard and Taxonomy sheets contain only formulas referencing the
Results sheet -- change a verdict and the scorecard moves. No values
are hard-coded into formula cells.
"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
NAVY = PatternFill("solid", fgColor="1F3A5F")
TEAL = PatternFill("solid", fgColor="1B9AAA")
LIGHT = PatternFill("solid", fgColor="EAF2F8")
WHITE_BOLD = Font(color="FFFFFF", bold=True)
BOLD = Font(bold=True)
TITLE = Font(size=15, bold=True, color="1F3A5F")


def style_header(ws, row, ncols, fill=NAVY):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill, cell.font = fill, WHITE_BOLD
        cell.alignment = Alignment(horizontal="center", wrap_text=True)


def build():
    with open(OUT / "per_question_results_SAMPLE.csv", newline="",
              encoding="utf-8") as fh:
        results = list(csv.DictReader(fh))
    with open(OUT / "taxonomy_scorecard_SAMPLE.csv", newline="",
              encoding="utf-8") as fh:
        taxonomy = list(csv.DictReader(fh))

    wb = Workbook()

    # ---- Results (the table every formula reads) --------------------
    ws = wb.active
    ws.title = "Results"
    headers = ["question_id", "defect_category", "candidate_verdict",
               "severity", "failure_mode", "corrected_verdict", "gold_rows",
               "candidate_rows", "scalar_pct_error"]
    ws.append(headers)
    style_header(ws, 1, len(headers))
    for r in results:
        ws.append([r["question_id"], r["defect_category"],
                   r["candidate_verdict"], r["severity"], r["failure_mode"],
                   r["corrected_verdict"],
                   int(r["gold_rows"]),
                   int(r["candidate_rows"]) if r["candidate_rows"] else None,
                   float(r["scalar_pct_error"]) if r["scalar_pct_error"] else None])
    n = len(results) + 1  # last data row
    widths = [13, 30, 18, 16, 15, 18, 11, 15, 17]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:I{n}"

    # ---- Dashboard (live formulas only) -----------------------------
    dash = wb.create_sheet("Dashboard", 0)
    dash["A1"] = "P54 Text-to-SQL Evaluation — Scorecard (SAMPLE)"
    dash["A1"].font = TITLE
    dash["A2"] = ("Karwan General Trading Wholesale is fictional; candidate "
                  "SQL is simulated (hand-written, no LLM run). Every number "
                  "below is a live Excel formula over the Results sheet.")
    dash["A2"].alignment = Alignment(wrap_text=True)
    dash.merge_cells("A2:D2")
    dash.row_dimensions[2].height = 30
    rows = [
        ("Questions evaluated", f"=COUNTA(Results!A2:A{n})", "0"),
        ("Candidate pass (before review)",
         f'=COUNTIF(Results!C2:C{n},"pass")', "0"),
        ("Candidate fail (before review)",
         f'=COUNTIF(Results!C2:C{n},"fail")', "0"),
        ("Execution accuracy before review",
         f'=IFERROR(COUNTIF(Results!C2:C{n},"pass")/COUNTA(Results!A2:A{n}),0)',
         "0.0%"),
        ("Corrected pass (after review)",
         f'=COUNTIF(Results!F2:F{n},"pass")', "0"),
        ("Execution accuracy after review",
         f'=IFERROR(COUNTIF(Results!F2:F{n},"pass")/COUNTA(Results!A2:A{n}),0)',
         "0.0%"),
        ("Silently wrong (ran, wrong answer)",
         f'=COUNTIF(Results!D2:D{n},"silently_wrong")', "0"),
        ("Loud errors (caught immediately)",
         f'=COUNTIF(Results!D2:D{n},"loud_error")', "0"),
        ("Empty-result failures",
         f'=COUNTIF(Results!E2:E{n},"empty_result")', "0"),
        ("Average scalar % error (failing scalar questions)",
         f'=IFERROR(AVERAGEIF(Results!C2:C{n},"fail",Results!I2:I{n}),0)',
         "0.00"),
        ("Max scalar % error", f"=MAX(Results!I2:I{n})", "0.00"),
    ]
    dash.append([])
    dash.append(["Metric", "Value (live formula)"])
    style_header(dash, 4, 2, TEAL)
    for label, formula, fmt in rows:
        dash.append([label, formula])
        dash.cell(row=dash.max_row, column=2).number_format = fmt
        dash.cell(row=dash.max_row, column=1).fill = LIGHT
    dash.column_dimensions["A"].width = 52
    dash.column_dimensions["B"].width = 24

    # ---- Taxonomy (live COUNTIF/COUNTIFS) ---------------------------
    tax = wb.create_sheet("Taxonomy")
    tax.append(["defect_category", "label", "questions", "candidate_pass",
                "candidate_fail", "pass_rate", "review_rule"])
    style_header(tax, 1, 7)
    for i, t in enumerate(taxonomy):
        r = i + 2
        tax.cell(row=r, column=1, value=t["defect_category"])
        tax.cell(row=r, column=2, value=t["label"])
        tax.cell(row=r, column=3,
                 value=f'=COUNTIF(Results!B2:B{n},A{r})')
        tax.cell(row=r, column=4,
                 value=f'=COUNTIFS(Results!B2:B{n},A{r},Results!C2:C{n},"pass")')
        tax.cell(row=r, column=5,
                 value=f'=COUNTIFS(Results!B2:B{n},A{r},Results!C2:C{n},"fail")')
        tax.cell(row=r, column=6, value=f"=IFERROR(D{r}/C{r},0)")
        tax.cell(row=r, column=6).number_format = "0%"
        tax.cell(row=r, column=7, value=t["review_rule"])
        tax.cell(row=r, column=7).alignment = Alignment(wrap_text=True)
        tax.row_dimensions[r].height = 30
    for i, w in enumerate([30, 34, 12, 15, 15, 11, 70], 1):
        tax.column_dimensions[get_column_letter(i)].width = w
    tax.freeze_panes = "A2"

    # ---- Questions --------------------------------------------------
    qs = wb.create_sheet("Questions")
    qs.append(["question_id", "question", "defect_category",
               "candidate_verdict", "severity", "explanation"])
    style_header(qs, 1, 6)
    for r in results:
        qs.append([r["question_id"], r["question"], r["defect_category"],
                   r["candidate_verdict"], r["severity"], r["explanation"]])
        qs.row_dimensions[qs.max_row].height = 42
        for c in (2, 6):
            qs.cell(row=qs.max_row, column=c).alignment = Alignment(wrap_text=True)
    for i, w in enumerate([13, 52, 28, 17, 15, 72], 1):
        qs.column_dimensions[get_column_letter(i)].width = w
    qs.freeze_panes = "A2"

    path = OUT / "text_to_sql_evaluation_workbook_SAMPLE.xlsx"
    wb.save(path)
    return path


if __name__ == "__main__":
    print(build())
