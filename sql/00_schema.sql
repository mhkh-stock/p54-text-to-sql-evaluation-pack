-- P54 Text-to-SQL Evaluation & Query Review Pack (SAMPLE)
-- Karwan General Trading Wholesale is a fictional business.
-- SQLite schema for the deterministic SAMPLE database (seed 54).
-- Business rules encoded by the gold queries (see docs/method.md):
--   * Revenue counts COMPLETED orders only. Cancelled, refunded and
--     pending orders never count as revenue.
--   * Net line revenue = quantity * unit_price_pkr
--       * (1 - COALESCE(orders.discount_pct, 0) / 100.0)
--     A NULL discount_pct means "no discount recorded" = 0%.
--   * Text dimensions (city, channel, segment, category, method)
--     contain case/whitespace variants in the raw data; correct
--     queries normalise with LOWER(TRIM(...)).
--   * orders.customer_id is NULL for guest orders.
--   * One order can have several payments (installments) and several
--     order_items; joining both in one query fans out and
--     double-counts. Aggregate each side separately first.

PRAGMA foreign_keys = ON;

CREATE TABLE customers (
    customer_id   INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    segment       TEXT NOT NULL,          -- case variants planted
    city          TEXT NOT NULL,          -- case/whitespace variants planted
    region        TEXT,                   -- NULL for some customers
    email         TEXT,                   -- NULL for some customers
    signup_date   TEXT NOT NULL           -- YYYY-MM-DD
);

CREATE TABLE products (
    product_id    INTEGER PRIMARY KEY,
    sku           TEXT NOT NULL UNIQUE,
    product_name  TEXT NOT NULL,          -- duplicate names across SKUs planted
    category      TEXT NOT NULL,          -- case variants planted
    unit_price_pkr INTEGER NOT NULL,
    unit_cost_pkr  INTEGER,               -- NULL = cost not recorded
    is_active     INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE orders (
    order_id     INTEGER PRIMARY KEY,
    customer_id  INTEGER REFERENCES customers(customer_id),  -- NULL = guest
    ordered_at   TEXT NOT NULL,           -- YYYY-MM-DD HH:MM:SS
    status       TEXT NOT NULL CHECK (status IN
                     ('completed','cancelled','refunded','pending')),
    channel      TEXT NOT NULL,           -- case/whitespace variants planted
    discount_pct INTEGER                  -- NULL = no discount recorded
);

CREATE TABLE order_items (
    order_item_id  INTEGER PRIMARY KEY,
    order_id       INTEGER NOT NULL REFERENCES orders(order_id),
    product_id     INTEGER NOT NULL REFERENCES products(product_id),
    quantity       INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_pkr INTEGER NOT NULL       -- price snapshot at order time
);

CREATE TABLE payments (
    payment_id     INTEGER PRIMARY KEY,
    order_id       INTEGER NOT NULL REFERENCES orders(order_id),
    paid_at        TEXT,                  -- NULL while payment is pending
    amount_pkr     INTEGER NOT NULL,      -- negative for refund rows
    method         TEXT NOT NULL,         -- case variants planted
    payment_status TEXT NOT NULL CHECK (payment_status IN
                       ('paid','failed','refunded','pending'))
);

CREATE INDEX idx_orders_status_date ON orders(status, ordered_at);
CREATE INDEX idx_orders_customer    ON orders(customer_id);
CREATE INDEX idx_items_order        ON order_items(order_id);
CREATE INDEX idx_items_product      ON order_items(product_id);
CREATE INDEX idx_payments_order     ON payments(order_id);
