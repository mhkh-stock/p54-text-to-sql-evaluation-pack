"""30 business questions with gold / candidate / corrected SQL (P54 SAMPLE).

Karwan General Trading Wholesale is fictional; all data is synthetic.
No LLM was run: candidate "AI-drafted" SQL is hand-written here to
represent typical AI drafting errors -- 6 correct, 24 each carrying ONE
clear defect from the taxonomy below. Gold SQL encodes the business
rules in docs/method.md (completed-only revenue, NULL discount = 0,
normalised text, half-open date ranges, aggregate-before-join).
Corrected SQL equals gold, or an equivalent rewrite proven equal by
execution in src/evaluate.py.
"""

REV = ("oi.quantity * oi.unit_price_pkr "
       "* (1 - COALESCE(o.discount_pct, 0) / 100.0)")
JOINS = ("FROM orders o JOIN order_items oi ON oi.order_id = o.order_id")

TAXONOMY = {
    "none_correct": ("No defect",
                     "Candidate already encodes every business rule."),
    "wrong_status_filter": ("Wrong / missing status filter",
                            "Revenue and counts must state which order "
                            "statuses count; cancelled/refunded/pending "
                            "never count as revenue."),
    "join_fanout_double_count": ("Join fanout / double-count",
                                 "Joining two one-to-many sides (items x "
                                 "payments) multiplies rows; aggregate each "
                                 "side separately before joining."),
    "null_handling": ("NULL handling",
                      "NOT IN over a nullable column returns nothing; "
                      "AVG/COUNT silently skip NULLs. Use NOT EXISTS and "
                      "COALESCE where NULL has a business meaning."),
    "date_boundary": ("Date-boundary off-by-one",
                      "Timestamps need half-open ranges (>= start AND "
                      "< next period); BETWEEN / <= on dates drops the "
                      "last day's daytime rows."),
    "aggregation_grain": ("Aggregation grain",
                          "Average of lines is not average of orders; "
                          "grouping by a non-unique name merges different "
                          "customers/products."),
    "count_vs_count_distinct": ("COUNT vs COUNT DISTINCT",
                                "Counting joined rows is not counting "
                                "distinct customers/products."),
    "wrong_join_type": ("Wrong join type / anti-join",
                        "INNER JOIN drops the zero rows the question "
                        "asked for; 'never' questions need LEFT JOIN "
                        "... IS NULL or NOT EXISTS."),
    "integer_division_rounding": ("Integer division / rounding",
                                  "SQLite integer division truncates; "
                                  "percentages need * 100.0 and deliberate "
                                  "rounding."),
    "case_sensitive_text": ("Case-sensitive text filter",
                            "Raw text has case/whitespace variants; "
                            "normalise with LOWER(TRIM(...)) on both "
                            "filter and grouping."),
    "missing_limit_tiebreak": ("Missing LIMIT / tiebreak",
                               "'Top N' needs LIMIT N and a deterministic "
                               "tiebreak, or the answer changes run to run."),
    "having_vs_where": ("HAVING vs WHERE",
                        "Thresholds on aggregates belong in HAVING; the "
                        "same threshold in WHERE filters raw lines first."),
    "schema_hallucination": ("Schema hallucination (loud error)",
                             "Invented column names fail loudly -- the "
                             "safest failure, caught before any number "
                             "is believed."),
}

QUESTIONS = []


def q(qid, question, category, gold, candidate, explanation, corrected=None):
    QUESTIONS.append({
        "id": qid, "question": question, "defect_category": category,
        "gold_sql": gold.strip(), "candidate_sql": candidate.strip(),
        "corrected_sql": (corrected or gold).strip(),
        "explanation": explanation,
    })


# ---- 6 correct candidates -------------------------------------------
q("Q01", "What is total net revenue from completed orders (PKR)?",
  "none_correct",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed'",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed'",
  "Correct: completed-only, NULL discount treated as 0.")
q("Q02", "How many orders are in each status?",
  "none_correct",
  "SELECT status, COUNT(*) AS orders FROM orders GROUP BY status "
  "ORDER BY status",
  "SELECT status, COUNT(*) AS orders FROM orders GROUP BY status "
  "ORDER BY status",
  "Correct.")
q("Q03", "Top 5 products by units sold on completed orders?",
  "none_correct",
  "SELECT p.product_id, p.product_name, SUM(oi.quantity) AS units "
  "FROM order_items oi JOIN orders o ON o.order_id = oi.order_id "
  "JOIN products p ON p.product_id = oi.product_id "
  "WHERE o.status = 'completed' GROUP BY p.product_id, p.product_name "
  "ORDER BY units DESC, p.product_id ASC LIMIT 5",
  "SELECT p.product_id, p.product_name, SUM(oi.quantity) AS units "
  "FROM order_items oi JOIN orders o ON o.order_id = oi.order_id "
  "JOIN products p ON p.product_id = oi.product_id "
  "WHERE o.status = 'completed' GROUP BY p.product_id, p.product_name "
  "ORDER BY units DESC, p.product_id ASC LIMIT 5",
  "Correct, including deterministic tiebreak.")
q("Q04", "Monthly net revenue trend for completed orders?",
  "none_correct",
  f"SELECT strftime('%Y-%m', o.ordered_at) AS month, "
  f"ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed' AND o.ordered_at >= '2025-07-01' "
  "AND o.ordered_at < '2026-07-01' GROUP BY month ORDER BY month",
  f"SELECT strftime('%Y-%m', o.ordered_at) AS month, "
  f"ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed' AND o.ordered_at >= '2025-07-01' "
  "AND o.ordered_at < '2026-07-01' GROUP BY month ORDER BY month",
  "Correct.")
q("Q05", "How many customers in each segment?",
  "none_correct",
  "SELECT LOWER(TRIM(segment)) AS segment, COUNT(*) AS customers "
  "FROM customers GROUP BY LOWER(TRIM(segment)) ORDER BY segment",
  "SELECT LOWER(TRIM(segment)) AS segment, COUNT(*) AS customers "
  "FROM customers GROUP BY LOWER(TRIM(segment)) ORDER BY segment",
  "Correct: segment text normalised before grouping.")
q("Q06", "Total collected amount by payment method (paid payments only)?",
  "none_correct",
  "SELECT LOWER(TRIM(method)) AS method, SUM(amount_pkr) AS collected_pkr "
  "FROM payments WHERE payment_status = 'paid' "
  "GROUP BY LOWER(TRIM(method)) ORDER BY method",
  "SELECT LOWER(TRIM(method)) AS method, SUM(amount_pkr) AS collected_pkr "
  "FROM payments WHERE payment_status = 'paid' "
  "GROUP BY LOWER(TRIM(method)) ORDER BY method",
  "Correct: failed/refunded/pending payments excluded, method normalised.")

# ---- wrong status filter (3) ----------------------------------------
q("Q07", "Net revenue in March 2026?",
  "wrong_status_filter",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed' AND o.ordered_at >= '2026-03-01' "
  "AND o.ordered_at < '2026-04-01'",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.ordered_at >= '2026-03-01' AND o.ordered_at < '2026-04-01'",
  "Candidate forgot the status filter: cancelled, refunded and pending "
  "orders inflate March revenue.",
  corrected="WITH march AS (SELECT o.order_id, o.discount_pct FROM orders o "
            "WHERE o.status = 'completed' AND o.ordered_at >= '2026-03-01' "
            "AND o.ordered_at < '2026-04-01') "
            "SELECT ROUND(SUM(oi.quantity * oi.unit_price_pkr * "
            "(1 - COALESCE(m.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr "
            "FROM march m JOIN order_items oi ON oi.order_id = m.order_id")
q("Q08", "How many completed orders are there?",
  "wrong_status_filter",
  "SELECT COUNT(*) AS completed_orders FROM orders WHERE status = 'completed'",
  "SELECT COUNT(*) AS completed_orders FROM orders WHERE status = 'complete'",
  "Candidate guessed the status literal 'complete'; the stored value is "
  "'completed', so it silently returns zero.")
q("Q09", "Refund share: refunded orders as % of completed + refunded orders?",
  "wrong_status_filter",
  "SELECT ROUND(100.0 * SUM(status = 'refunded') / "
  "SUM(status IN ('completed', 'refunded')), 2) AS refund_share_pct FROM orders",
  "SELECT ROUND(100.0 * SUM(status = 'refunded') / COUNT(*), 2) "
  "AS refund_share_pct FROM orders",
  "Candidate used all orders as the denominator, diluting the refund "
  "share with cancelled and pending orders.")

# ---- join fanout (3) -------------------------------------------------
q("Q10", "Total amount collected from paid payments (PKR)?",
  "join_fanout_double_count",
  "SELECT SUM(amount_pkr) AS collected_pkr FROM payments "
  "WHERE payment_status = 'paid'",
  "SELECT SUM(p.amount_pkr) AS collected_pkr FROM payments p "
  "JOIN order_items oi ON oi.order_id = p.order_id "
  "WHERE p.payment_status = 'paid'",
  "Candidate joined payments to order_items, so every payment is counted "
  "once per line on its order.")
q("Q11", "Top 10 customers by net revenue (completed orders)?",
  "join_fanout_double_count",
  f"SELECT o.customer_id, ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed' AND o.customer_id IS NOT NULL "
  "GROUP BY o.customer_id ORDER BY net_revenue_pkr DESC, o.customer_id ASC "
  "LIMIT 10",
  f"SELECT o.customer_id, ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "JOIN payments p ON p.order_id = o.order_id AND p.payment_status = 'paid' "
  "WHERE o.status = 'completed' AND o.customer_id IS NOT NULL "
  "GROUP BY o.customer_id ORDER BY net_revenue_pkr DESC, o.customer_id ASC "
  "LIMIT 10",
  "Candidate also joined payments; customers who pay in installments get "
  "their revenue multiplied by their payment count.")
q("Q12", "Average order lines per completed order?",
  "join_fanout_double_count",
  "SELECT ROUND(AVG(lines), 4) AS avg_lines_per_order FROM "
  "(SELECT COUNT(*) AS lines FROM order_items oi "
  "JOIN orders o ON o.order_id = oi.order_id WHERE o.status = 'completed' "
  "GROUP BY oi.order_id)",
  "SELECT ROUND(COUNT(oi.order_item_id) * 1.0 / COUNT(DISTINCT o.order_id), 4) "
  "AS avg_lines_per_order FROM orders o "
  "JOIN order_items oi ON oi.order_id = o.order_id "
  "JOIN payments p ON p.order_id = o.order_id "
  "WHERE o.status = 'completed'",
  "Candidate joined payments too, inflating the line count for "
  "multi-payment orders.")

# ---- NULL handling (2) ----------------------------------------------
q("Q13", "Which customers have never placed an order?",
  "null_handling",
  "SELECT c.customer_id, c.customer_name FROM customers c WHERE NOT EXISTS "
  "(SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id) "
  "ORDER BY c.customer_id",
  "SELECT c.customer_id, c.customer_name FROM customers c "
  "WHERE c.customer_id NOT IN (SELECT customer_id FROM orders) "
  "ORDER BY c.customer_id",
  "Guest orders make orders.customer_id contain NULL, so NOT IN evaluates "
  "to UNKNOWN for everyone and returns an empty list.",
  corrected="SELECT c.customer_id, c.customer_name FROM customers c "
            "LEFT JOIN orders o ON o.customer_id = c.customer_id "
            "WHERE o.order_id IS NULL ORDER BY c.customer_id")
q("Q14", "Average discount % across completed orders (no discount = 0)?",
  "null_handling",
  "SELECT ROUND(AVG(COALESCE(discount_pct, 0)), 4) AS avg_discount_pct "
  "FROM orders WHERE status = 'completed'",
  "SELECT ROUND(AVG(discount_pct), 4) AS avg_discount_pct "
  "FROM orders WHERE status = 'completed'",
  "AVG silently skips NULL discounts, so the candidate averages only "
  "discounted orders and overstates the typical discount.")

# ---- date boundary (3) ----------------------------------------------
q("Q15", "Net revenue in December 2025?",
  "date_boundary",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed' AND o.ordered_at >= '2025-12-01' "
  "AND o.ordered_at < '2026-01-01'",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed' "
  "AND o.ordered_at BETWEEN '2025-12-01' AND '2025-12-31'",
  "BETWEEN with a date upper bound drops every 31 Dec order after "
  "midnight (ordered_at is a timestamp).")
q("Q16", "How many completed orders in Jan-Jun 2026?",
  "date_boundary",
  "SELECT COUNT(*) AS orders FROM orders WHERE status = 'completed' "
  "AND ordered_at >= '2026-01-01' AND ordered_at < '2026-07-01'",
  "SELECT COUNT(*) AS orders FROM orders WHERE status = 'completed' "
  "AND ordered_at >= '2026-01-01' AND ordered_at <= '2026-06-30'",
  "<= '2026-06-30' excludes all of 30 June after 00:00:00.")
q("Q17", "How many customers signed up in Q1 2026 (1 Jan - 31 Mar)?",
  "date_boundary",
  "SELECT COUNT(*) AS signups FROM customers "
  "WHERE signup_date >= '2026-01-01' AND signup_date < '2026-04-01'",
  "SELECT COUNT(*) AS signups FROM customers "
  "WHERE signup_date > '2026-01-01' AND signup_date <= '2026-03-31'",
  "> instead of >= drops customers who signed up exactly on 1 January.")

# ---- aggregation grain (2) ------------------------------------------
q("Q18", "Average order value of completed orders (PKR)?",
  "aggregation_grain",
  "SELECT ROUND(AVG(order_total), 2) AS avg_order_value_pkr FROM "
  f"(SELECT SUM({REV}) AS order_total {JOINS} "
  "WHERE o.status = 'completed' GROUP BY o.order_id)",
  f"SELECT ROUND(AVG({REV}), 2) AS avg_order_value_pkr {JOINS} "
  "WHERE o.status = 'completed'",
  "Candidate averaged order LINES, not orders; multi-line orders are "
  "weighted by their line count.")
q("Q19", "Top 10 customers by net revenue, showing customer name?",
  "aggregation_grain",
  f"SELECT o.customer_id, c.customer_name, ROUND(SUM({REV}), 2) "
  f"AS net_revenue_pkr {JOINS} "
  "JOIN customers c ON c.customer_id = o.customer_id "
  "WHERE o.status = 'completed' GROUP BY o.customer_id, c.customer_name "
  "ORDER BY net_revenue_pkr DESC, o.customer_id ASC LIMIT 10",
  f"SELECT c.customer_name, ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "JOIN customers c ON c.customer_id = o.customer_id "
  "WHERE o.status = 'completed' GROUP BY c.customer_name "
  "ORDER BY net_revenue_pkr DESC LIMIT 10",
  "Grouping by name merges different customers who share a name into one "
  "fake top customer (and drops the id that would expose it).")

# ---- COUNT vs COUNT DISTINCT (2) ------------------------------------
q("Q20", "How many distinct customers bought Groceries on completed orders?",
  "count_vs_count_distinct",
  "SELECT COUNT(DISTINCT o.customer_id) AS buyers FROM orders o "
  "JOIN order_items oi ON oi.order_id = o.order_id "
  "JOIN products p ON p.product_id = oi.product_id "
  "WHERE o.status = 'completed' AND LOWER(TRIM(p.category)) = 'groceries'",
  "SELECT COUNT(o.customer_id) AS buyers FROM orders o "
  "JOIN order_items oi ON oi.order_id = o.order_id "
  "JOIN products p ON p.product_id = oi.product_id "
  "WHERE o.status = 'completed' AND LOWER(TRIM(p.category)) = 'groceries'",
  "Candidate counted grocery order lines, not distinct buyers.")
q("Q21", "How many distinct products sold in June 2026 (completed)?",
  "count_vs_count_distinct",
  "SELECT COUNT(DISTINCT oi.product_id) AS products_sold FROM orders o "
  "JOIN order_items oi ON oi.order_id = o.order_id "
  "WHERE o.status = 'completed' AND o.ordered_at >= '2026-06-01' "
  "AND o.ordered_at < '2026-07-01'",
  "SELECT COUNT(oi.product_id) AS products_sold FROM orders o "
  "JOIN order_items oi ON oi.order_id = o.order_id "
  "WHERE o.status = 'completed' AND o.ordered_at >= '2026-06-01' "
  "AND o.ordered_at < '2026-07-01'",
  "Candidate counted June order lines, not distinct products.")

# ---- wrong join type (2) --------------------------------------------
q("Q22", "Every customer with their completed-order count, including zeros?",
  "wrong_join_type",
  "SELECT c.customer_id, COUNT(o.order_id) AS completed_orders "
  "FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id "
  "AND o.status = 'completed' GROUP BY c.customer_id ORDER BY c.customer_id",
  "SELECT c.customer_id, COUNT(o.order_id) AS completed_orders "
  "FROM customers c JOIN orders o ON o.customer_id = c.customer_id "
  "WHERE o.status = 'completed' GROUP BY c.customer_id ORDER BY c.customer_id",
  "INNER JOIN silently drops every customer with zero completed orders -- "
  "exactly the customers this question exists to find.")
q("Q23", "Which products have never sold on a completed order?",
  "wrong_join_type",
  "SELECT p.product_id, p.sku, p.product_name FROM products p "
  "WHERE NOT EXISTS (SELECT 1 FROM order_items oi "
  "JOIN orders o ON o.order_id = oi.order_id "
  "WHERE oi.product_id = p.product_id AND o.status = 'completed') "
  "ORDER BY p.product_id",
  "SELECT p.product_id, p.sku, p.product_name FROM products p "
  "JOIN order_items oi ON oi.product_id = p.product_id "
  "JOIN orders o ON o.order_id = oi.order_id "
  "WHERE o.status = 'completed' GROUP BY p.product_id, p.sku, p.product_name "
  "ORDER BY p.product_id",
  "Candidate answered the opposite question: products that HAVE sold.")

# ---- integer division / rounding (2) --------------------------------
q("Q24", "Order completion rate % (completed / all orders)?",
  "integer_division_rounding",
  "SELECT ROUND(100.0 * SUM(status = 'completed') / COUNT(*), 2) "
  "AS completion_rate_pct FROM orders",
  "SELECT SUM(status = 'completed') * 100 / COUNT(*) AS completion_rate_pct "
  "FROM orders",
  "Integer arithmetic truncates the percentage to a whole number.")
q("Q25", "Gross margin % on completed orders where product cost is known?",
  "integer_division_rounding",
  f"SELECT ROUND(100.0 * SUM({REV} - oi.quantity * p.unit_cost_pkr) / "
  f"SUM({REV}), 2) AS gross_margin_pct {JOINS} "
  "JOIN products p ON p.product_id = oi.product_id "
  "WHERE o.status = 'completed' AND p.unit_cost_pkr IS NOT NULL",
  f"SELECT ROUND(100.0 * SUM({REV} - oi.quantity * p.unit_cost_pkr) / "
  f"SUM({REV}), 0) AS gross_margin_pct {JOINS} "
  "JOIN products p ON p.product_id = oi.product_id "
  "WHERE o.status = 'completed' AND p.unit_cost_pkr IS NOT NULL",
  "Rounding to 0 decimals throws away the precision a margin decision "
  "needs (and disagrees with every finance report at 2 decimals).")

# ---- case-sensitive text (2) ----------------------------------------
q("Q26", "Net revenue from customers in Lahore (completed orders)?",
  "case_sensitive_text",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "JOIN customers c ON c.customer_id = o.customer_id "
  "WHERE o.status = 'completed' AND LOWER(TRIM(c.city)) = 'lahore'",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "JOIN customers c ON c.customer_id = o.customer_id "
  "WHERE o.status = 'completed' AND c.city = 'Lahore'",
  "City is stored with case/whitespace variants ('LAHORE', ' lahore '); "
  "an exact match misses a large share of Lahore revenue.")
q("Q27", "Net revenue from the Online channel (completed orders)?",
  "case_sensitive_text",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed' AND LOWER(TRIM(o.channel)) = 'online'",
  f"SELECT ROUND(SUM({REV}), 2) AS net_revenue_pkr {JOINS} "
  "WHERE o.status = 'completed' AND o.channel = 'Online'",
  "Channel has the same case/whitespace variants; exact match "
  "undercounts online revenue.")

# ---- missing LIMIT / tiebreak (1) -----------------------------------
q("Q28", "Top 5 cities by completed orders (ties broken by city name)?",
  "missing_limit_tiebreak",
  "SELECT LOWER(TRIM(c.city)) AS city, COUNT(*) AS completed_orders "
  "FROM orders o JOIN customers c ON c.customer_id = o.customer_id "
  "WHERE o.status = 'completed' GROUP BY LOWER(TRIM(c.city)) "
  "ORDER BY completed_orders DESC, city ASC LIMIT 5",
  "SELECT LOWER(TRIM(c.city)) AS city, COUNT(*) AS completed_orders "
  "FROM orders o JOIN customers c ON c.customer_id = o.customer_id "
  "WHERE o.status = 'completed' GROUP BY LOWER(TRIM(c.city)) "
  "ORDER BY completed_orders DESC",
  "Candidate forgot LIMIT 5 (and the tiebreak), returning every city.")

# ---- HAVING vs WHERE (1) --------------------------------------------
q("Q29", "Which categories earned over PKR 80,000,000 net revenue?",
  "having_vs_where",
  f"SELECT LOWER(TRIM(p.category)) AS category, ROUND(SUM({REV}), 2) "
  f"AS net_revenue_pkr {JOINS} "
  "JOIN products p ON p.product_id = oi.product_id "
  "WHERE o.status = 'completed' GROUP BY LOWER(TRIM(p.category)) "
  "HAVING SUM(" + REV + ") > 80000000 ORDER BY net_revenue_pkr DESC",
  f"SELECT LOWER(TRIM(p.category)) AS category, ROUND(SUM({REV}), 2) "
  f"AS net_revenue_pkr {JOINS} "
  "JOIN products p ON p.product_id = oi.product_id "
  "WHERE o.status = 'completed' AND " + REV + " > 80000000 "
  "GROUP BY LOWER(TRIM(p.category)) ORDER BY net_revenue_pkr DESC",
  "Candidate applied the PKR 80M threshold to individual order lines in "
  "WHERE; no single line is that large, so it returns nothing.")

# ---- schema hallucination (1, loud) ---------------------------------
q("Q30", "Net revenue by sales channel (completed orders)?",
  "schema_hallucination",
  f"SELECT LOWER(TRIM(o.channel)) AS channel, ROUND(SUM({REV}), 2) "
  f"AS net_revenue_pkr {JOINS} WHERE o.status = 'completed' "
  "GROUP BY LOWER(TRIM(o.channel)) ORDER BY channel",
  f"SELECT o.sales_channel AS channel, ROUND(SUM({REV}), 2) "
  f"AS net_revenue_pkr {JOINS} WHERE o.status = 'completed' "
  "GROUP BY o.sales_channel ORDER BY channel",
  "Candidate invented the column sales_channel (the real column is "
  "channel). This fails loudly -- the safest kind of AI SQL error.")
