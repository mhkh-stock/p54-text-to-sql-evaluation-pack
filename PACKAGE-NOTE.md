# P54 — Package Note (Fiverr-ready)

**Gig title:** I will evaluate and fix your AI-generated SQL — execution-tested against gold answers, defect report, corrected queries, safety guard

**What the client gets:** their AI-drafted SQL (from ChatGPT, Copilot,
an internal text-to-SQL tool, or a BI assistant) actually executed
against gold answers built from their agreed business rules — not
just read. Each query gets a verdict (pass / silently wrong / loud
error), a defect category from a 12-category taxonomy (status
filters, join fanout, NULL handling, date boundaries, aggregation
grain, COUNT vs COUNT DISTINCT, join type, integer division,
case-sensitive text, LIMIT/tiebreak, HAVING vs WHERE, schema
hallucination), the numeric size of the error, and a corrected query
proven by re-execution to reproduce the gold result. Plus a read-only
SQL safety guard so drafted queries can be gated before they touch a
real database, an Excel scorecard with live formulas, a PDF report,
charts, and a rerunnable evaluation harness they can keep using as
new AI drafts arrive.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — Karwan General Trading Wholesale, a
fictional business, 2,807 orders / 6,714 order lines / 4,132 payments
with traps planted on purpose (cancelled/refunded/pending statuses,
NULL guest customers and discounts, duplicate names, case-variant
text, boundary timestamps, multi-payment fanout). No LLM was run: the
candidate SQL is hand-written to represent typical AI drafting errors,
so the sample's 20.0% starting accuracy (6/30) describes the planted
defect set, not any real model. The skill and method are real, the
business is not. The sample proves the method works: 23 of 24 failures
were silently wrong (only 1 crashed), median scalar error 39.81%,
worst 406.25%, and after correction 30/30 (100.0%) with every
correction regression-proven against gold. Net revenue PKR
497,019,665.50 reconciles with collected payments PKR 497,019,667.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Up to 15 AI-drafted queries evaluated on the client's schema/sample data: verdicts, defect categories, corrected SQL proven by execution, scorecard CSV |
| Standard | $65 | 4 days | Everything in Basic, up to 30 queries + gold-answer set from agreed business rules, Excel live-formula scorecard, PDF report + charts, taxonomy review checklist |
| Premium | $140 | 6 days | Everything in Standard + read-only SQL safety guard fitted to their dialect, rerunnable evaluation harness (regression suite for future AI drafts), documented business rules + data dictionary, and 1 revision round |

**What's NOT included:** writing the client's whole analytics layer
from scratch (quoted separately); guaranteeing any AI model's future
output (the harness catches errors, it does not make the model
correct); production database access or credentials handling — work
runs on schema + sample/anonymised data the client shares; fixing
upstream data quality beyond flagging what the evaluation exposes.

**Delivery time note:** counts from the day the client shares their
schema, sample data (or anonymised extract), the AI-drafted queries,
and confirms the business rules gold answers must encode (which
statuses count as revenue, how NULLs are treated, date conventions) —
not from order placement. If business rules are undecided, agreeing
them is step one and is part of the work.

**Proof this service works:** this repo's SAMPLE — 30 questions,
6/30 (20.0%) candidate pass before review, 30/30 (100.0%) after
correction, 23 silently-wrong vs 1 loud error, 2 empty-result
failures, median scalar error 39.81% / max 406.25% across 16 scalar
failures, 12 defect categories each with a review rule, a guard that
rejects 20 attack queries in the test suite, headline numbers
recomputed independently from raw CSVs, and a 154-check
verification suite including empty-slice, boundary-date and
NULL-heavy variants. I review my own packs against messy variant
inputs before delivery; the bugs that review found here are fixed and
regression-checked, not hidden.
