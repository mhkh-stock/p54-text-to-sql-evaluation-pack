# Method — P54 Text-to-SQL Evaluation (SAMPLE)

Karwan General Trading Wholesale is fictional; all data is synthetic
(seed 54). No LLM was run: candidate SQL is hand-written to represent
typical AI drafting errors.

## Business rules gold SQL encodes

These rules are the contract. On a real engagement they are agreed
with the client before any query is scored, because a gold answer is
only as right as the rule behind it.

1. **Revenue = completed orders only.** Cancelled, refunded and
   pending orders never count as revenue or units sold.
2. **Net line revenue** = `quantity * unit_price_pkr *
   (1 - COALESCE(discount_pct, 0) / 100.0)`. A NULL `discount_pct`
   means "no discount recorded" and counts as 0% — in averages too.
3. **Guest orders** have NULL `customer_id`. They count in revenue,
   never in distinct-customer counts; anti-joins use `NOT EXISTS`,
   never `NOT IN` over the nullable column.
4. **Text is dirty.** City, channel, segment, category and payment
   method contain case/whitespace variants. Filters and grouping use
   `LOWER(TRIM(...))` on both sides.
5. **Dates are timestamps.** Period filters are half-open:
   `>= period_start AND < next_period_start`. `BETWEEN` and `<=` on a
   date silently drop the last day.
6. **Aggregate before joining.** Orders have many lines and many
   payments. Joining both one-to-many sides in one query multiplies
   rows (fanout); each side is aggregated separately first.
7. **Grain is explicit.** Average order value averages per-order
   totals, not lines. Grouping keys are ids, not names — names are
   not unique for customers or products.
8. **Top N is deterministic.** `LIMIT N` plus an id/name tiebreak, so
   the answer cannot change between runs.
9. **Percentages use float arithmetic** (`* 100.0`) and deliberate
   rounding (2 decimals for money/percentages unless stated).

## Evaluation procedure

1. Generate/load data; build the SQLite database from
   `sql/00_schema.sql` + raw CSVs.
2. For each of the 30 questions, execute gold, candidate and
   corrected SQL through the guard + read-only executor.
3. Compare candidate and corrected result sets to gold: ordered rows,
   SHA-256 of the normalised result, row counts, first differing row,
   max numeric delta, scalar % error where the answer is one number.
4. Classify: `correct`, `silently_wrong` (ran, wrong answer —
   including `empty_result`), or `loud_error` (guard reject / SQL
   error). Execution accuracy = pass / 30, before and after.
5. Attribute each failure to exactly one taxonomy category with a
   written review rule (`outputs/taxonomy_scorecard_SAMPLE.csv`).
6. Regression: corrected SQL must reproduce gold exactly on every
   rebuild; `src/checks.py` fails otherwise.

## Guard design

`src/sql_guard.py` rejects anything it cannot prove read-only:
non-SELECT/WITH statements, multiple statements, comments, DML/DDL
and admin keywords, sqlite system tables, `load_extension`,
`readfile`/`writefile`. String literals are stripped before keyword
scanning (a keyword inside a literal is inert; a legitimate literal
like `'completed'` cannot false-positive). Execution adds a second
layer: read-only URI connection, authorizer denying every write
action, 5,000-row cap, instruction budget via progress handler.

Honest limit: a regex/keyword guard is a review gate, not a security
boundary. Production use belongs behind database read-only roles,
statement timeouts and row limits enforced by the database itself.

## What execution accuracy does and does not prove

It proves a query reproduces the gold result set on this data. It
does not prove gold matches business intent (hence written rules),
nor that a passing query is correct on all future data (a query can
pass by luck where a trap is absent — which is why the SAMPLE data
plants every trap the taxonomy names, and why variant inputs are in
the checks). Simulated candidates mean the 20.0% starting accuracy
describes the planted defect set, not any real model; the same engine
scores real AI drafts unchanged.
