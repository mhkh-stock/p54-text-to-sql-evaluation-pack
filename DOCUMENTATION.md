# Documentation — P54 Text-to-SQL Evaluation & Query Review Pack

I am Muhammad Hashir. I built this pack as a SAMPLE delivery on
synthetic data for a fictional business (Karwan General Trading
Wholesale, seed 54) so a client can see exactly how I would evaluate
and fix AI-drafted SQL: execute it against gold answers, classify
every defect, correct it, and prove the correction. No LLM was run —
the candidate SQL is hand-written to represent typical AI drafting
errors. Nothing here is real client data, and every SAMPLE output is
labelled SAMPLE.

## How I structured it

- `data/raw/` — SAMPLE CSVs exactly as generated: customers (240),
  products (87), orders (2,807), order_items (6,714), payments
  (4,132), Jul 2025–Jun 2026 plus planted boundary orders.
- `sql/00_schema.sql` — SQLite schema with the business rules written
  into the header; `01_gold_queries.sql`, `02_candidate_queries.sql`,
  `03_corrected_queries.sql` — all 30 questions in reviewable form.
- `src/questions.py` — questions, taxonomy (12 defect categories +
  none_correct), explanations. One defect per defective candidate, so
  every failure attributes to one reviewable cause.
- `src/sql_guard.py` — read-only gate every candidate passes;
  `src/evaluate.py` — execution engine (read-only connection,
  write-denying authorizer, row cap, instruction budget, ordered
  result-set comparison with hashes and numeric deltas).
- `outputs/` — live-formula Excel scorecard, PDF report, 4 charts,
  scorecard / per-question / taxonomy CSVs, summary JSON. The `.db`
  file is a rebuildable cache and is not shipped.

## The numbers I stand behind (SAMPLE)

30 questions: candidate SQL passed 6/30 (20.0% execution accuracy)
before review and 30/30 (100.0%) after correction, every correction
regression-proven equal to gold. 23 failures were silently wrong,
1 was a loud error, 2 returned empty results. Median scalar error
39.81%, max 406.25% (16 scalar failures). Net completed revenue
PKR 497,019,665.50 reconciles with collected paid payments
PKR 497,019,667. Every headline is recomputed a second way in plain
Python from the raw CSVs in `src/checks.py`.

## Rules I applied (full detail in `docs/method.md`)

- Revenue counts completed orders only; cancelled, refunded and
  pending never count. NULL discount means 0%. Guest orders have NULL
  customer. Text dimensions are normalised with LOWER(TRIM(...)).
  Date ranges are half-open. Two one-to-many sides are aggregated
  separately before joining.
- A query is only "correct" if its full ordered result set matches
  gold within numeric tolerance — not if it merely runs, and not if
  the first row looks right.
- Candidate SQL is never executed unguarded: single SELECT/WITH, no
  comments, no DML/DDL keywords, no sqlite system tables, then a
  read-only connection with authorizer, row cap and instruction
  budget as the second layer.
- Simulated candidates are labelled simulated everywhere. The 20.0%
  describes the planted defect set, not any real AI model.

## How I verified it

`python3 src/run_all.py` rebuilds everything deterministically and
runs `src/checks.py` — 154 checks. The suite verifies the
planted design (6 correct pass, 24 defective fail, 30/30 corrected),
recomputes revenue/collections/Lahore revenue/average discount/
distinct buyers/never-ordered customers from the raw CSVs, confirms
every planted trap is present, attacks the guard with 20 malicious
queries (multi-statement, comment smuggling, PRAGMA, ATTACH,
load_extension, sqlite_master, …) and 4 legitimate ones, runs
variant inputs (empty future slice, 31 Dec boundary, NULL-heavy guest
slice), checks workbook formulas reference the Results sheet, file
sizes, the 270-byte LICENSE, and determinism by evaluating twice.
