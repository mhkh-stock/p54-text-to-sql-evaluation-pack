-- P54 Corrected SQL (SAMPLE, fictional business)

-- Q01: What is total net revenue from completed orders (PKR)?
-- defect_category: none_correct
SELECT ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'completed';

-- Q02: How many orders are in each status?
-- defect_category: none_correct
SELECT status, COUNT(*) AS orders FROM orders GROUP BY status ORDER BY status;

-- Q03: Top 5 products by units sold on completed orders?
-- defect_category: none_correct
SELECT p.product_id, p.product_name, SUM(oi.quantity) AS units FROM order_items oi JOIN orders o ON o.order_id = oi.order_id JOIN products p ON p.product_id = oi.product_id WHERE o.status = 'completed' GROUP BY p.product_id, p.product_name ORDER BY units DESC, p.product_id ASC LIMIT 5;

-- Q04: Monthly net revenue trend for completed orders?
-- defect_category: none_correct
SELECT strftime('%Y-%m', o.ordered_at) AS month, ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'completed' AND o.ordered_at >= '2025-07-01' AND o.ordered_at < '2026-07-01' GROUP BY month ORDER BY month;

-- Q05: How many customers in each segment?
-- defect_category: none_correct
SELECT LOWER(TRIM(segment)) AS segment, COUNT(*) AS customers FROM customers GROUP BY LOWER(TRIM(segment)) ORDER BY segment;

-- Q06: Total collected amount by payment method (paid payments only)?
-- defect_category: none_correct
SELECT LOWER(TRIM(method)) AS method, SUM(amount_pkr) AS collected_pkr FROM payments WHERE payment_status = 'paid' GROUP BY LOWER(TRIM(method)) ORDER BY method;

-- Q07: Net revenue in March 2026?
-- defect_category: wrong_status_filter
WITH march AS (SELECT o.order_id, o.discount_pct FROM orders o WHERE o.status = 'completed' AND o.ordered_at >= '2026-03-01' AND o.ordered_at < '2026-04-01') SELECT ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(m.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM march m JOIN order_items oi ON oi.order_id = m.order_id;

-- Q08: How many completed orders are there?
-- defect_category: wrong_status_filter
SELECT COUNT(*) AS completed_orders FROM orders WHERE status = 'completed';

-- Q09: Refund share: refunded orders as % of completed + refunded orders?
-- defect_category: wrong_status_filter
SELECT ROUND(100.0 * SUM(status = 'refunded') / SUM(status IN ('completed', 'refunded')), 2) AS refund_share_pct FROM orders;

-- Q10: Total amount collected from paid payments (PKR)?
-- defect_category: join_fanout_double_count
SELECT SUM(amount_pkr) AS collected_pkr FROM payments WHERE payment_status = 'paid';

-- Q11: Top 10 customers by net revenue (completed orders)?
-- defect_category: join_fanout_double_count
SELECT o.customer_id, ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'completed' AND o.customer_id IS NOT NULL GROUP BY o.customer_id ORDER BY net_revenue_pkr DESC, o.customer_id ASC LIMIT 10;

-- Q12: Average order lines per completed order?
-- defect_category: join_fanout_double_count
SELECT ROUND(AVG(lines), 4) AS avg_lines_per_order FROM (SELECT COUNT(*) AS lines FROM order_items oi JOIN orders o ON o.order_id = oi.order_id WHERE o.status = 'completed' GROUP BY oi.order_id);

-- Q13: Which customers have never placed an order?
-- defect_category: null_handling
SELECT c.customer_id, c.customer_name FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id WHERE o.order_id IS NULL ORDER BY c.customer_id;

-- Q14: Average discount % across completed orders (no discount = 0)?
-- defect_category: null_handling
SELECT ROUND(AVG(COALESCE(discount_pct, 0)), 4) AS avg_discount_pct FROM orders WHERE status = 'completed';

-- Q15: Net revenue in December 2025?
-- defect_category: date_boundary
SELECT ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'completed' AND o.ordered_at >= '2025-12-01' AND o.ordered_at < '2026-01-01';

-- Q16: How many completed orders in Jan-Jun 2026?
-- defect_category: date_boundary
SELECT COUNT(*) AS orders FROM orders WHERE status = 'completed' AND ordered_at >= '2026-01-01' AND ordered_at < '2026-07-01';

-- Q17: How many customers signed up in Q1 2026 (1 Jan - 31 Mar)?
-- defect_category: date_boundary
SELECT COUNT(*) AS signups FROM customers WHERE signup_date >= '2026-01-01' AND signup_date < '2026-04-01';

-- Q18: Average order value of completed orders (PKR)?
-- defect_category: aggregation_grain
SELECT ROUND(AVG(order_total), 2) AS avg_order_value_pkr FROM (SELECT SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)) AS order_total FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'completed' GROUP BY o.order_id);

-- Q19: Top 10 customers by net revenue, showing customer name?
-- defect_category: aggregation_grain
SELECT o.customer_id, c.customer_name, ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN customers c ON c.customer_id = o.customer_id WHERE o.status = 'completed' GROUP BY o.customer_id, c.customer_name ORDER BY net_revenue_pkr DESC, o.customer_id ASC LIMIT 10;

-- Q20: How many distinct customers bought Groceries on completed orders?
-- defect_category: count_vs_count_distinct
SELECT COUNT(DISTINCT o.customer_id) AS buyers FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id WHERE o.status = 'completed' AND LOWER(TRIM(p.category)) = 'groceries';

-- Q21: How many distinct products sold in June 2026 (completed)?
-- defect_category: count_vs_count_distinct
SELECT COUNT(DISTINCT oi.product_id) AS products_sold FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'completed' AND o.ordered_at >= '2026-06-01' AND o.ordered_at < '2026-07-01';

-- Q22: Every customer with their completed-order count, including zeros?
-- defect_category: wrong_join_type
SELECT c.customer_id, COUNT(o.order_id) AS completed_orders FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id AND o.status = 'completed' GROUP BY c.customer_id ORDER BY c.customer_id;

-- Q23: Which products have never sold on a completed order?
-- defect_category: wrong_join_type
SELECT p.product_id, p.sku, p.product_name FROM products p WHERE NOT EXISTS (SELECT 1 FROM order_items oi JOIN orders o ON o.order_id = oi.order_id WHERE oi.product_id = p.product_id AND o.status = 'completed') ORDER BY p.product_id;

-- Q24: Order completion rate % (completed / all orders)?
-- defect_category: integer_division_rounding
SELECT ROUND(100.0 * SUM(status = 'completed') / COUNT(*), 2) AS completion_rate_pct FROM orders;

-- Q25: Gross margin % on completed orders where product cost is known?
-- defect_category: integer_division_rounding
SELECT ROUND(100.0 * SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0) - oi.quantity * p.unit_cost_pkr) / SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS gross_margin_pct FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id WHERE o.status = 'completed' AND p.unit_cost_pkr IS NOT NULL;

-- Q26: Net revenue from customers in Lahore (completed orders)?
-- defect_category: case_sensitive_text
SELECT ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN customers c ON c.customer_id = o.customer_id WHERE o.status = 'completed' AND LOWER(TRIM(c.city)) = 'lahore';

-- Q27: Net revenue from the Online channel (completed orders)?
-- defect_category: case_sensitive_text
SELECT ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'completed' AND LOWER(TRIM(o.channel)) = 'online';

-- Q28: Top 5 cities by completed orders (ties broken by city name)?
-- defect_category: missing_limit_tiebreak
SELECT LOWER(TRIM(c.city)) AS city, COUNT(*) AS completed_orders FROM orders o JOIN customers c ON c.customer_id = o.customer_id WHERE o.status = 'completed' GROUP BY LOWER(TRIM(c.city)) ORDER BY completed_orders DESC, city ASC LIMIT 5;

-- Q29: Which categories earned over PKR 80,000,000 net revenue?
-- defect_category: having_vs_where
SELECT LOWER(TRIM(p.category)) AS category, ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id WHERE o.status = 'completed' GROUP BY LOWER(TRIM(p.category)) HAVING SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)) > 80000000 ORDER BY net_revenue_pkr DESC;

-- Q30: Net revenue by sales channel (completed orders)?
-- defect_category: schema_hallucination
SELECT LOWER(TRIM(o.channel)) AS channel, ROUND(SUM(oi.quantity * oi.unit_price_pkr * (1 - COALESCE(o.discount_pct, 0) / 100.0)), 2) AS net_revenue_pkr FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'completed' GROUP BY LOWER(TRIM(o.channel)) ORDER BY channel;
