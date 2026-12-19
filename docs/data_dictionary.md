# Data Dictionary — P54 (SAMPLE)

Karwan General Trading Wholesale is fictional. All rows are synthetic
(seed 54, `src/generate_data.py`), Jul 2025–Jun 2026 plus planted
boundary orders on 2025-12-31, 2026-01-01, 2026-03-31, 2026-06-30 and
2026-07-01. Raw CSVs in `data/raw/`; schema in `sql/00_schema.sql`.

## customers (240 rows)

| Column | Type | Notes |
|---|---|---|
| customer_id | INTEGER PK | 226–240 never order (planted) |
| customer_name | TEXT | Not unique: 6 duplicate-name pairs planted |
| segment | TEXT | Retail / Wholesale / Online Reseller, case variants planted |
| city | TEXT | 8 cities, case/whitespace variants planted |
| region | TEXT NULL | NULL for ~12% |
| email | TEXT NULL | NULL for ~18%; example.pk addresses |
| signup_date | TEXT date | Boundary signups on 2026-01-01 / 2026-03-31 |

## products (87 rows)

| Column | Type | Notes |
|---|---|---|
| product_id | INTEGER PK | 85–87 never sell on completed orders (planted) |
| sku | TEXT UNIQUE | SKU-0001 … |
| product_name | TEXT | Duplicate names across SKUs planted |
| category | TEXT | 6 categories, case variants planted |
| unit_price_pkr | INTEGER | List price |
| unit_cost_pkr | INTEGER NULL | NULL = cost not recorded (~15%) |
| is_active | INTEGER | 0/1 |

## orders (2,807 rows)

| Column | Type | Notes |
|---|---|---|
| order_id | INTEGER PK | |
| customer_id | INTEGER FK NULL | NULL = guest order (99 rows) |
| ordered_at | TEXT timestamp | `YYYY-MM-DD HH:MM:SS` |
| status | TEXT | completed 2,176 / cancelled / refunded / pending |
| channel | TEXT | Online / Branch / Phone / Distributor, case variants |
| discount_pct | INTEGER NULL | NULL = no discount recorded (~45%) |

## order_items (6,714 rows)

| Column | Type | Notes |
|---|---|---|
| order_item_id | INTEGER PK | |
| order_id | INTEGER FK | Many lines per order |
| product_id | INTEGER FK | Same product can appear on two lines of one order |
| quantity | INTEGER | 1–40 |
| unit_price_pkr | INTEGER | Price snapshot at order time |

## payments (4,132 rows)

| Column | Type | Notes |
|---|---|---|
| payment_id | INTEGER PK | |
| order_id | INTEGER FK | 1–3 paid installments per completed order (fanout trap) |
| paid_at | TEXT timestamp NULL | NULL while pending |
| amount_pkr | INTEGER | Negative on refund rows |
| method | TEXT | Cash / Bank Transfer / Card / Mobile Wallet, case variants |
| payment_status | TEXT | paid / failed / refunded / pending |

## Derived definitions

- Net line revenue = `quantity * unit_price_pkr *
  (1 - COALESCE(discount_pct, 0) / 100.0)`, completed orders only.
  Total PKR 497,019,665.50.
- Collected = `SUM(amount_pkr)` over `payment_status = 'paid'`.
  Total PKR 497,019,667 (PKR 1.50 installment-rounding difference).
