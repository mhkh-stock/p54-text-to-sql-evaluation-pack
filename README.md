# P54 — Text-to-SQL Evaluation & Query Review Pack: run AI-drafted SQL before you trust it

**Client (SAMPLE):** Karwan General Trading Wholesale — fictional
Pakistani wholesale distributor · **Data:** Jul 2025–Jun 2026 orders,
order lines, payments, customers, products (SQLite + raw CSVs) ·
**Status: SAMPLE delivery on DEMO data**
**Tools:** Python · SQLite (real SQL execution) · Excel live formulas ·
reportlab · matplotlib
**Deliverable:** evaluation engine + read-only SQL safety guard +
`outputs/text_to_sql_evaluation_workbook_SAMPLE.xlsx` (live-formula
scorecard) + `outputs/text_to_sql_evaluation_report_SAMPLE.pdf` +
4 charts + result CSVs + summary JSON + rerunnable pipeline

> ⚠️ **What this is and is not.** Karwan General Trading Wholesale is a
> fictional business and the data is synthetic (seed 54), generated
> with traps planted on purpose — cancelled/refunded/pending statuses,
> NULL guest customers and NULL discounts, duplicate customer/product
> names, case/whitespace text variants, boundary timestamps, and
> multi-payment orders that fan out joins. **No LLM was run:** the
> candidate "AI-drafted" SQL is hand-written to represent typical AI
> drafting errors — 6 correct, 24 each carrying one clear defect from
> a 12-category taxonomy. So the 20.0% starting accuracy describes
> this defect set, not any real AI model. What is real is the method:
> gold answers from documented business rules, every query actually
> executed through a read-only guard, result sets compared, defects
> classified, corrections regression-tested. This is never claimed as
> real client work.

I built this pack the way I would deliver it to a paying client:
every headline number below is recomputed a second way in plain Python
from the raw CSVs, and the verification suite (`src/checks.py`,
154 checks) also attacks the SQL guard with 20 malicious
queries and throws variant inputs at the engine — empty slices,
boundary dates, NULL-heavy guest orders — because that is what real
AI-drafted SQL and real data look like.

## Business question it answers

> "Our team lets an AI assistant draft SQL. The queries look right and
> usually run. How do we know the numbers are right before they reach
> a dashboard or a decision?"

Answer: you stop reading SQL and start executing it against known
answers. This pack takes 30 natural-language business questions, each
with gold SQL encoding the agreed business rules (completed orders
only for revenue, NULL discount = 0, normalised text, half-open date
ranges, aggregate before joining), runs the AI-drafted candidate and
the corrected query on the same database, and compares full result
sets — ordered rows, hashes, row counts, numeric deltas. In this
SAMPLE: **candidate SQL passed 6/30 questions (20.0% execution
accuracy); after review and correction, 30/30 (100.0%)**, with every
correction proven equal to gold by re-execution.

## Findings (computed from the SAMPLE data)

- **Most wrong SQL does not crash.** Of the 24 failures, 23 were
  silently wrong — they ran fine and returned a plausible number —
  and only 1 was a loud error (an invented column name,
  `sales_channel`). 2 failures returned an empty result that looks
  like "no data" (a guessed status literal `'complete'`, and an
  aggregate threshold put in WHERE instead of HAVING). If your review
  process is "it ran, ship it", it catches 1 failure in 24.
- **The errors are not small.** Across the 16 failing questions with
  a single-number answer, the median error was **39.81%** and the
  worst was **406.25%** (counting grocery order lines instead of
  distinct buyers, Q20; distinct products was 391.57%, Q21).
- **Join fanout is the most expensive habit.** Joining payments to
  order lines overstated collected cash by 196.36% (Q10); joining
  payments into a customer-revenue ranking multiplies each customer by
  their installment count (Q11); average lines per order was inflated
  71.45% the same way (Q12). One order, several payments, several
  lines — aggregate each side separately first.
- **Status filters are business rules, not decoration.** Forgetting
  `status = 'completed'` inflated March 2026 revenue by 21.25% (Q07);
  the wrong denominator understated refund share by 17.22% (Q09). The
  monthly chart shows the naive all-status line sitting above gold
  every single month.
- **NULLs bite quietly.** `NOT IN` over guest orders (99 orders have
  NULL customer) returned zero never-ordered customers instead of 15
  (Q13). `AVG(discount_pct)` skipping NULLs overstated the average
  discount by 77.49% (Q14).
- **Text and dates need normalising, every time.** Exact-match
  `city = 'Lahore'` missed 44.34% of Lahore revenue stored as
  `'LAHORE'` / `' lahore '` (Q26); `channel = 'Online'` missed 35.28%
  (Q27). `BETWEEN '2025-12-01' AND '2025-12-31'` dropped 5.44% of
  December revenue booked on 31 Dec after midnight (Q15); `<=
  '2026-06-30'` lost 30 June (Q16); `>` instead of `>=` lost 1 Jan
  signups (Q17).
- **Grain and grouping merge real people.** Averaging order lines
  instead of orders understated average order value by 58.0% (Q18);
  grouping by customer name merged different customers who share a
  name into one fake top customer (Q19).
- **The database reconciles.** 2,807 orders (2,176 completed), 6,714
  order lines, 4,132 payments, 240 customers, 87 products. Net
  completed revenue is **PKR 497,019,665.50** and collected paid
  payments are **PKR 497,019,667** — a PKR 1.50 rounding difference
  from installment splitting, exactly the cross-check a reviewer runs
  before believing either number.

## The 12 defect categories

Wrong/missing status filter (3) · join fanout / double-count (3) ·
date-boundary off-by-one (3) · NULL handling (2) · aggregation grain
(2) · COUNT vs COUNT DISTINCT (2) · wrong join type / anti-join (2) ·
integer division / rounding (2) · case-sensitive text filter (2) ·
missing LIMIT / tiebreak (1) · HAVING vs WHERE (1) · schema
hallucination (1). Each category carries a review rule in
`outputs/taxonomy_scorecard_SAMPLE.csv` and the workbook Taxonomy
sheet — the checklist a human or a semantic layer applies before a
drafted query is trusted.

## Safety guard

Every candidate query passes `src/sql_guard.py` before execution:
single SELECT/WITH only, no comments (a smuggling route), no
DML/DDL/admin keywords, no sqlite system tables, no
`load_extension`/`readfile`. String literals are stripped before
keyword scanning so `status = 'completed'` never false-positives.
Second layer: SQLite opened read-only (`mode=ro`) with a
write-denying authorizer, a 5,000-row cap and an instruction budget.
Honest limit: this is a review gate for drafted analytics SQL, not a
substitute for database-level read-only roles.

## How to run

```bash
pip install -r requirements.txt
python3 src/run_all.py   # regenerate data, evaluate, rebuild outputs, run checks
python3 src/checks.py    # 154 checks
```

`src/run_all.py` is deterministic (seed 54): regenerate the SAMPLE
CSVs, rebuild the SQLite database (`.db` is a rebuildable cache, not
shipped), execute gold/candidate/corrected SQL for all 30 questions,
rewrite the summary JSON, CSVs, SQL query files, charts, workbook and
PDF, then verify. The workbook Dashboard and Taxonomy sheets are live
Excel formulas over the Results sheet — change a verdict and the
scorecard moves.

## Layout

- `sql/00_schema.sql` — schema + business rules; `01/02/03` — gold,
  candidate and corrected SQL for all 30 questions (reviewable).
- `src/questions.py` — the 30 questions, taxonomy, explanations.
- `src/sql_guard.py`, `src/evaluate.py` — guard + execution engine.
- `src/generate_data.py` — seeded SAMPLE generator with planted traps.
- `src/build_outputs.py`, `build_workbook.py`, `build_report.py`,
  `run_all.py`, `checks.py`.
- `data/raw/` — SAMPLE CSVs; `docs/method.md`,
  `docs/data_dictionary.md`.
- `outputs/` — workbook, PDF, 4 charts, scorecard / per-question /
  taxonomy CSVs, `evaluation_summary_SAMPLE.json`.

## Honest limits

Candidate SQL is simulated, so 20.0% is not a measurement of any real
model — on a client engagement the same engine scores their actual
AI drafts. Gold answers are only as right as the documented business
rules; those rules must be agreed with the client first (that
agreement is part of the service). SQLite dialect details (integer
division, text comparison) differ from Postgres/BigQuery/Snowflake —
the taxonomy and method transfer, individual queries need dialect
review. Result-set comparison proves a query matches gold on this
data; it cannot prove gold itself matches the business intent, which
is why the rules are written down in `docs/method.md`.
