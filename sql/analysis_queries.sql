USE financial_operations_analytics;
-- Executive reconciliation (pence)
SELECT SUM(revenue_pence) revenue, SUM(cogs_pence) cogs, SUM(gross_profit_pence) gross_profit,
CASE WHEN SUM(revenue_pence)>0 THEN SUM(gross_profit_pence)/SUM(revenue_pence) END margin,
SUM(revenue_pence)/NULLIF(COUNT(DISTINCT CASE WHEN quantity>0 THEN order_id END),0) avg_order_value
FROM v_sales;
-- CTE + window functions: month-on-month trends
WITH totals AS (SELECT month,SUM(revenue_pence) revenue,SUM(gross_profit_pence) profit FROM v_monthly_financials GROUP BY month)
SELECT *, (revenue-LAG(revenue) OVER(ORDER BY month))/NULLIF(LAG(revenue) OVER(ORDER BY month),0) revenue_mom
FROM totals;
SELECT aging,SUM(outstanding_pence) exposure FROM v_receivables WHERE outstanding_pence>0 GROUP BY aging;
SELECT * FROM v_collections_priority WHERE overdue_pence>0 ORDER BY priority_rank LIMIT 20;
SELECT * FROM v_receivables WHERE days_overdue>0 ORDER BY days_overdue DESC,outstanding_pence DESC;
SELECT * FROM v_product_profitability WHERE revenue_pence>0 ORDER BY gross_margin LIMIT 25;
WITH rev AS (SELECT customer_id,SUM(revenue_pence) revenue FROM v_sales GROUP BY customer_id)
SELECT *,revenue/NULLIF(SUM(revenue) OVER(),0) share,DENSE_RANK() OVER(ORDER BY revenue DESC) revenue_rank FROM rev ORDER BY revenue_rank;
SELECT DATE_FORMAT(p.payment_date,'%Y-%m') month,SUM(payment_amount_pence) collected
FROM payments p WHERE payment_date<='2011-11-30' GROUP BY DATE_FORMAT(p.payment_date,'%Y-%m') ORDER BY month;
-- Closing AR / simulated credit sales x days, explicitly a closing-AR approximation.
SELECT SUM(outstanding_pence)/NULLIF(SUM(invoice_amount_pence),0)*334 closing_dso FROM v_receivables;
WITH stock AS (SELECT AVG(inventory_value_pence) avg_inventory FROM v_inventory_period),
 costs AS (SELECT SUM(cogs_pence) cogs FROM v_sales)
SELECT cogs/NULLIF(avg_inventory,0) turnover, CASE WHEN cogs>0 THEN avg_inventory/cogs*334 END dio
FROM stock CROSS JOIN costs;
-- Validation: expect zero differences, no overallocated balances and no orphan payments.
SELECT SUM(invoice_amount_pence-paid_pence-outstanding_pence) reconciliation_delta,
 SUM(CASE WHEN outstanding_pence<0 THEN 1 ELSE 0 END) negative_balances FROM v_receivables;
SELECT p.payment_id FROM payments p LEFT JOIN invoices i ON p.invoice_id=i.invoice_id WHERE i.invoice_id IS NULL;
SELECT invoice_id,COUNT(*) payment_count,SUM(payment_amount_pence) payment_total FROM payments GROUP BY invoice_id HAVING COUNT(*)>1;
