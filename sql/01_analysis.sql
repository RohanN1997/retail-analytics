-- name: kpis
SELECT COUNT(*) AS lines,
       SUM(CASE WHEN line_type='positive' THEN value_1e4 ELSE 0 END) AS gross_positive_1e4,
       -SUM(CASE WHEN line_type='negative' THEN value_1e4 ELSE 0 END) AS negative_1e4,
       SUM(value_1e4) AS net_1e4,
       COUNT(DISTINCT CASE WHEN line_type='positive' THEN invoice_no END) AS positive_invoices,
       COUNT(DISTINCT CASE WHEN line_type='positive' THEN customer_id END) AS known_positive_customers,
       SUM(CASE WHEN line_type='positive' AND customer_id IS NULL THEN value_1e4 ELSE 0 END) AS unknown_customer_positive_1e4
FROM fact_transactions;

-- name: monthly
SELECT month,
       SUM(CASE WHEN line_type='positive' THEN value_1e4 ELSE 0 END) AS gross_positive_1e4,
       -SUM(CASE WHEN line_type='negative' THEN value_1e4 ELSE 0 END) AS negative_1e4,
       SUM(value_1e4) AS net_1e4,
       COUNT(DISTINCT CASE WHEN line_type='positive' THEN invoice_no END) AS positive_invoices
FROM fact_transactions
GROUP BY month
ORDER BY month;

-- name: countries
SELECT country,
       SUM(CASE WHEN line_type='positive' THEN value_1e4 ELSE 0 END) AS gross_positive_1e4,
       -SUM(CASE WHEN line_type='negative' THEN value_1e4 ELSE 0 END) AS negative_1e4,
       SUM(value_1e4) AS net_1e4,
       COUNT(DISTINCT CASE WHEN line_type='positive' THEN invoice_no END) AS positive_invoices
FROM fact_transactions
GROUP BY country
ORDER BY gross_positive_1e4 DESC, country;

-- name: top_codes
SELECT stock_code, SUM(value_1e4) AS gross_positive_1e4,
       SUM(quantity) AS units
FROM fact_transactions
WHERE line_type='positive'
GROUP BY stock_code
ORDER BY gross_positive_1e4 DESC, stock_code
LIMIT 15;

-- name: customer_repeat
WITH customer_orders AS (
    SELECT customer_id, COUNT(DISTINCT invoice_no) AS invoices
    FROM fact_transactions
    WHERE line_type='positive' AND customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT COUNT(*) AS known_customers,
       SUM(CASE WHEN invoices>=2 THEN 1 ELSE 0 END) AS repeat_customers
FROM customer_orders;

-- name: month_over_month
-- Exclude boundary months: December 2010 begins on day 1 but is the
-- exposure boundary, and December 2011 ends on day 9. Compare Jan-Nov 2011.
WITH monthly AS (
    SELECT month, SUM(value_1e4) AS gross_positive_1e4
    FROM fact_transactions
    WHERE line_type='positive' AND month BETWEEN '2011-01' AND '2011-11'
    GROUP BY month
), previous_month AS (
    SELECT month, gross_positive_1e4,
           LAG(gross_positive_1e4) OVER (ORDER BY month) AS previous_1e4
    FROM monthly
)
SELECT month, gross_positive_1e4, previous_1e4,
       ROUND(100.0*(gross_positive_1e4-previous_1e4)/NULLIF(previous_1e4,0),2) AS mom_pct
FROM previous_month
ORDER BY month;

-- name: quality
SELECT COUNT(*) AS row_count,
       COUNT(DISTINCT line_id) AS unique_line_ids,
       SUM(CASE WHEN invoice_no IS NULL OR stock_code IS NULL OR country IS NULL OR invoice_date IS NULL THEN 1 ELSE 0 END) AS missing_required,
       SUM(CASE WHEN value_1e4 <> quantity*unit_price_1e4 OR quantity=0 OR unit_price_1e4<=0 THEN 1 ELSE 0 END) AS invalid_values,
       SUM(CASE WHEN (quantity>0 AND line_type<>'positive') OR (quantity<0 AND line_type<>'negative') THEN 1 ELSE 0 END) AS invalid_sign,
       SUM(CASE WHEN cancel_flag=1 AND quantity>0 THEN 1 ELSE 0 END) AS positive_cancellations
FROM fact_transactions;

-- name: daily
-- Calendar LEFT JOIN retains days with no transaction lines (zero is not missing).
SELECT d.date, COUNT(f.line_id) AS lines,
       COALESCE(SUM(f.value_1e4),0) AS net_1e4
FROM dim_date d
LEFT JOIN fact_transactions f ON d.date=f.date
GROUP BY d.date
ORDER BY d.date;
