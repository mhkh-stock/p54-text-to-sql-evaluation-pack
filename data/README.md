# Data — P54 (SAMPLE)

Karwan General Trading Wholesale is a fictional business. Everything
in `raw/` is synthetic, generated deterministically by
`src/generate_data.py` (seed 54). No real business, customer or
transaction is involved, and this is never claimed as real client
work. No LLM was run anywhere in this pack.

- `raw/customers_SAMPLE.csv` — 240 customers (15 never order,
  duplicate names, case-variant city/segment, NULL region/email).
- `raw/products_SAMPLE.csv` — 87 products (duplicate names, NULL
  costs, 3 never sold on completed orders).
- `raw/orders_SAMPLE.csv` — 2,807 orders, Jul 2025–Jun 2026 plus
  planted boundary orders; completed/cancelled/refunded/pending;
  99 guest orders with NULL customer; NULL discounts.
- `raw/order_items_SAMPLE.csv` — 6,714 order lines.
- `raw/payments_SAMPLE.csv` — 4,132 payments; 1–3 installments per
  completed order (the join-fanout trap), failed/refunded/pending rows.
- `processed/karwan_SAMPLE.db` — SQLite database rebuilt by
  `src/run_all.py` from `sql/00_schema.sql` + these CSVs. It is a
  rebuildable cache and is not shipped in the repo (`.gitignore`).

Traps are planted on purpose so every candidate-SQL defect is scored
against known ground truth. See `docs/data_dictionary.md` for columns
and `docs/method.md` for the business rules.
