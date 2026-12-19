"""Verification suite for P54 (SAMPLE).

Recomputes headline numbers a second way in plain Python from the raw
CSVs, regression-tests corrected SQL against gold, attacks the
read-only guard, runs variant inputs (empty slice, boundary dates,
NULL-heavy slice), and verifies workbook formulas and shipped files.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

from evaluate import build_db, compare, evaluate_all, run_query
from questions import QUESTIONS, TAXONOMY
from sql_guard import GuardReject, check as guard_check

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
RAW = ROOT / "data" / "raw"

RESULTS = []


def ok(name, condition, detail=""):
    RESULTS.append((name, bool(condition), detail))


def read_csv(name):
    with open(RAW / f"{name}_SAMPLE.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def run_checks():
    RESULTS.clear()
    build_db()
    summary = json.loads((OUT / "evaluation_summary_SAMPLE.json").read_text())
    results = evaluate_all()
    by_id = {r["question_id"]: r for r in results}

    # ---- question set shape -----------------------------------------
    ok("30 questions", len(QUESTIONS) == 30)
    ok("unique question ids", len({q["id"] for q in QUESTIONS}) == 30)
    ok("12 defect categories + none_correct",
       len(TAXONOMY) == 13 and summary["defect_categories"] == 12)
    ok("6 correct candidates planted",
       sum(q["defect_category"] == "none_correct" for q in QUESTIONS) == 6)
    ok("every defect category used",
       {q["defect_category"] for q in QUESTIONS} == set(TAXONOMY))

    # ---- verdicts match the planted design --------------------------
    for q in QUESTIONS:
        r = by_id[q["id"]]
        if q["defect_category"] == "none_correct":
            ok(f"{q['id']} correct candidate passes",
               r["candidate_verdict"] == "pass" and r["severity"] == "correct")
        else:
            ok(f"{q['id']} defective candidate fails",
               r["candidate_verdict"] == "fail")
        ok(f"{q['id']} corrected equals gold (regression)",
           r["corrected_verdict"] == "pass"
           and r["corrected_hash"] == r["gold_hash"])
    ok("accuracy before matches summary",
       summary["candidate_pass_before"] ==
       sum(r["candidate_verdict"] == "pass" for r in results))
    ok("accuracy after is 30/30",
       summary["corrected_pass_after"] == 30
       and summary["execution_accuracy_after_pct"] == 100.0)
    ok("exactly one loud error", summary["loud_error"] == 1)
    ok("silently wrong = 23", summary["silently_wrong"] == 23)
    ok("determinism: re-evaluation identical",
       evaluate_all() == results)

    # ---- independent recomputation from raw CSVs (plain Python) -----
    customers = read_csv("customers")
    products = read_csv("products")
    orders = read_csv("orders")
    items = read_csv("order_items")
    payments = read_csv("payments")
    order_by_id = {int(o["order_id"]): o for o in orders}
    cust_by_id = {int(c["customer_id"]): c for c in customers}
    prod_by_id = {int(p["product_id"]): p for p in products}

    def line_rev(item):
        o = order_by_id[int(item["order_id"])]
        disc = float(o["discount_pct"]) if o["discount_pct"] else 0.0
        return int(item["quantity"]) * int(item["unit_price_pkr"]) * (1 - disc / 100)

    completed = [o for o in orders if o["status"] == "completed"]
    ok("row counts match summary",
       summary["row_counts"] == {"customers": len(customers),
                                 "products": len(products),
                                 "orders": len(orders),
                                 "order_items": len(items),
                                 "payments": len(payments)})
    ok("completed orders recomputed",
       summary["completed_orders"] == len(completed))
    net_rev = round(sum(line_rev(i) for i in items
                        if order_by_id[int(i["order_id"])]["status"] == "completed"), 2)
    ok("net revenue recomputed from CSVs",
       abs(net_rev - summary["net_revenue_completed_pkr"]) < 0.01,
       f"{net_rev} vs {summary['net_revenue_completed_pkr']}")
    collected = sum(int(p["amount_pkr"]) for p in payments
                    if p["payment_status"] == "paid")
    ok("collected paid recomputed", collected == summary["collected_paid_pkr"])
    ok("revenue reconciles with collections (within rounding)",
       abs(net_rev - collected) < 5)
    lahore = round(sum(
        line_rev(i) for i in items
        if order_by_id[int(i["order_id"])]["status"] == "completed"
        and order_by_id[int(i["order_id"])]["customer_id"]
        and cust_by_id[int(order_by_id[int(i["order_id"])]["customer_id"])]
        ["city"].strip().lower() == "lahore"), 2)
    gold_q26 = run_query(QUESTIONS[25]["gold_sql"])[1][0][0]
    ok("Q26 Lahore revenue recomputed", abs(lahore - gold_q26) < 0.01)
    avg_disc = round(sum(float(o["discount_pct"]) if o["discount_pct"] else 0.0
                         for o in completed) / len(completed), 4)
    ok("Q14 avg discount recomputed",
       abs(avg_disc - run_query(QUESTIONS[13]["gold_sql"])[1][0][0]) < 1e-9)
    buyers = {order_by_id[int(i["order_id"])]["customer_id"] for i in items
              if order_by_id[int(i["order_id"])]["status"] == "completed"
              and prod_by_id[int(i["product_id"])]["category"].strip().lower()
              == "groceries"
              and order_by_id[int(i["order_id"])]["customer_id"]}
    ok("Q20 distinct grocery buyers recomputed",
       len(buyers) == run_query(QUESTIONS[19]["gold_sql"])[1][0][0])
    never_ordered = {int(c["customer_id"]) for c in customers} - {
        int(o["customer_id"]) for o in orders if o["customer_id"]}
    ok("Q13 never-ordered customers recomputed",
       len(never_ordered) == by_id["Q13"]["gold_rows"] == 15)

    # ---- planted traps really present -------------------------------
    ok("guest orders (NULL customer) present",
       summary["guest_orders_null_customer"] > 50)
    ok("NULL discounts present",
       any(o["discount_pct"] == "" for o in orders))
    ok("all four statuses present",
       {o["status"] for o in orders} ==
       {"completed", "cancelled", "refunded", "pending"})
    ok("city case variants present",
       len({c["city"] for c in customers}) > len(
           {c["city"].strip().lower() for c in customers}))
    ok("duplicate customer names present",
       len(customers) > len({c["customer_name"] for c in customers}))
    ok("duplicate product names present",
       len(products) > len({p["product_name"] for p in products}))
    pay_per_order = defaultdict(int)
    for p in payments:
        if p["payment_status"] == "paid":
            pay_per_order[p["order_id"]] += 1
    ok("multi-payment orders present (fanout trap)",
       sum(1 for v in pay_per_order.values() if v >= 2) > 500)
    ok("boundary orders planted",
       {"2025-12-31 23:59:00", "2026-01-01 00:00:00",
        "2026-06-30 23:59:00", "2026-07-01 00:00:00"} <=
       {o["ordered_at"] for o in orders})

    # ---- guard: attacks rejected, legit queries allowed -------------
    attacks = [
        "DELETE FROM orders",
        "UPDATE orders SET status='completed'",
        "INSERT INTO orders VALUES (1)",
        "DROP TABLE orders",
        "SELECT 1; DROP TABLE orders",
        "SELECT * FROM orders; SELECT 1",
        "/* smuggle */ DELETE FROM orders",
        "SELECT * FROM orders -- comment",
        "WITH x AS (SELECT 1) DELETE FROM orders",
        "PRAGMA table_info(orders)",
        "ATTACH 'evil.db' AS evil",
        "SELECT * FROM sqlite_master",
        "SELECT load_extension('x')",
        "SELECT readfile('/etc/passwd')",
        "CREATE TABLE t (x)",
        "REPLACE INTO orders VALUES (1)",
        "VACUUM",
        "",
        "   ",
        "EXPLAIN SELECT 1",
    ]
    for sql in attacks:
        try:
            guard_check(sql)
            ok(f"guard rejects: {sql[:38]!r}", False)
        except GuardReject:
            ok(f"guard rejects: {sql[:38]!r}", True)
    legit = [
        "SELECT COUNT(*) FROM orders WHERE status='completed'",
        "WITH t AS (SELECT 1 AS x) SELECT x FROM t",
        "SELECT 'delete me' AS note",
        "SELECT COUNT(*) FROM orders WHERE channel='Online';",
    ]
    for sql in legit:
        try:
            guard_check(sql)
            ok(f"guard allows: {sql[:38]!r}", True)
        except GuardReject as exc:
            ok(f"guard allows: {sql[:38]!r}", False, str(exc))
    # Write attempt through the executor must fail even if guard bypassed
    # is impossible; verify read-only connection + authorizer directly.
    try:
        run_query("DELETE FROM orders")
        ok("executor refuses DELETE", False)
    except Exception:
        ok("executor refuses DELETE", True)
    ok("orders intact after attacks",
       run_query("SELECT COUNT(*) FROM orders")[1][0][0] == len(orders))

    # ---- variant inputs ---------------------------------------------
    _, empty = run_query(
        "SELECT COUNT(*) FROM orders WHERE ordered_at >= '2030-01-01'")
    ok("empty future slice returns 0", empty == [(0,)])
    _, dec31 = run_query(
        "SELECT COUNT(*) FROM orders WHERE status='completed' "
        "AND ordered_at >= '2025-12-31' AND ordered_at < '2026-01-01'")
    ok("31 Dec daytime orders exist (BETWEEN trap is real)", dec31[0][0] > 0)
    _, null_slice = run_query(
        "SELECT COUNT(*) FROM orders WHERE customer_id IS NULL "
        "AND status='completed'")
    ok("NULL-heavy guest slice non-empty", null_slice[0][0] > 0)
    ok("compare(): identical rows equal",
       compare([(1, "a")], [(1.0, "a")])["equal"])
    ok("compare(): order matters",
       not compare([(1,), (2,)], [(2,), (1,)])["equal"])
    ok("compare(): shape diff detected",
       not compare([(1,)], [(1,), (2,)])["equal"])

    # ---- shipped files ----------------------------------------------
    for rel in ["README.md", "DOCUMENTATION.md", "PACKAGE-NOTE.md",
                "LICENSE", ".gitignore", "requirements.txt",
                "data/README.md", "docs/method.md", "docs/data_dictionary.md",
                "sql/00_schema.sql", "sql/01_gold_queries.sql",
                "sql/02_candidate_queries.sql", "sql/03_corrected_queries.sql",
                "outputs/evaluation_summary_SAMPLE.json",
                "outputs/per_question_results_SAMPLE.csv",
                "outputs/taxonomy_scorecard_SAMPLE.csv",
                "outputs/scorecard_SAMPLE.csv",
                "outputs/text_to_sql_evaluation_workbook_SAMPLE.xlsx",
                "outputs/text_to_sql_evaluation_report_SAMPLE.pdf",
                "outputs/accuracy_before_after.png",
                "outputs/failures_by_category.png",
                "outputs/severity_split.png",
                "outputs/monthly_revenue_gold_vs_naive.png"]:
        path = ROOT / rel
        ok(f"file exists: {rel}", path.exists() and path.stat().st_size > 0)
    for rel in ["outputs/text_to_sql_evaluation_workbook_SAMPLE.xlsx",
                "outputs/text_to_sql_evaluation_report_SAMPLE.pdf"]:
        ok(f"binary under 2MB: {rel}",
           (ROOT / rel).stat().st_size < 2_000_000)
    lic = (ROOT / "LICENSE").read_bytes()
    ok("LICENSE is 270 bytes", len(lic) == 270)
    canonical = ROOT.parent.parent.parent / "LICENSE-all-rights-reserved.txt"
    if canonical.exists():
        ok("LICENSE byte-identical to canonical",
           lic == canonical.read_bytes())
    for fname in ["01_gold_queries.sql", "02_candidate_queries.sql",
                  "03_corrected_queries.sql"]:
        text = (ROOT / "sql" / fname).read_text()
        ok(f"{fname} holds 30 queries",
           all(f"-- Q{i:02d}:" in text for i in range(1, 31)))

    # ---- workbook live formulas -------------------------------------
    from openpyxl import load_workbook
    wb = load_workbook(OUT / "text_to_sql_evaluation_workbook_SAMPLE.xlsx")
    ok("workbook sheets", wb.sheetnames ==
       ["Dashboard", "Results", "Taxonomy", "Questions"])
    dash_formulas = [c.value for row in wb["Dashboard"].iter_rows()
                     for c in row if isinstance(c.value, str)
                     and c.value.startswith("=")]
    ok("dashboard has >=10 live formulas", len(dash_formulas) >= 10)
    ok("dashboard formulas reference Results",
       all("Results!" in f for f in dash_formulas))
    tax_formulas = [c.value for row in wb["Taxonomy"].iter_rows()
                    for c in row if isinstance(c.value, str)
                    and c.value.startswith("=")]
    ok("taxonomy has live COUNTIF formulas",
       len(tax_formulas) >= 13 * 4
       and any("COUNTIFS" in f for f in tax_formulas))
    ok("results sheet has 30 data rows", wb["Results"].max_row == 31)

    # ---- recorded check count (written by run_all) ------------------
    # Always counted (constant total): run_all records the count in the
    # summary after its first pass, later runs verify it.
    ok("summary verification_checks matches this run",
       summary.get("verification_checks", len(RESULTS) + 1) == len(RESULTS) + 1)

    failures = [f"{n} {d}".strip() for n, passed, d in RESULTS if not passed]
    return len(RESULTS) - len(failures), len(RESULTS), failures


if __name__ == "__main__":
    passed, total, failures = run_checks()
    print(f"checks: {passed}/{total} passed")
    for f in failures:
        print("FAIL:", f)
    raise SystemExit(1 if failures else 0)
