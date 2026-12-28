USE financial_operations_analytics;
CREATE OR REPLACE VIEW v_sales AS
SELECT o.*, o.quantity*o.unit_price_pence-o.discount_pence AS revenue_pence,
       o.quantity*p.unit_cost_pence AS cogs_pence,
       o.quantity*o.unit_price_pence-o.discount_pence-o.quantity*p.unit_cost_pence AS gross_profit_pence
FROM orders o JOIN products p ON p.product_id=o.product_id;
CREATE OR REPLACE VIEW v_receivables AS
WITH allocated AS (
  SELECT invoice_id, SUM(payment_amount_pence) paid_pence, MAX(payment_date) last_payment_date
  FROM payments WHERE payment_date<='2011-11-30' GROUP BY invoice_id
), balances AS (
  SELECT i.*,COALESCE(a.paid_pence,0) paid_pence, i.invoice_amount_pence-COALESCE(a.paid_pence,0) outstanding_pence,
         a.last_payment_date
  FROM invoices i LEFT JOIN allocated a ON a.invoice_id=i.invoice_id
  WHERE i.invoice_date<='2011-11-30'
), aged AS (
 SELECT b.*, CASE WHEN outstanding_pence>0 THEN GREATEST(DATEDIFF('2011-11-30',due_date),0) ELSE 0 END days_overdue
 FROM balances b
)
SELECT aged.*, CASE WHEN days_overdue=0 THEN 'Current' WHEN days_overdue<=30 THEN '1-30'
 WHEN days_overdue<=60 THEN '31-60' WHEN days_overdue<=90 THEN '61-90' ELSE '90+' END AS aging,
 CASE WHEN outstanding_pence=0 THEN GREATEST(DATEDIFF(last_payment_date,due_date),0) END AS historical_delay_days
FROM aged;
CREATE OR REPLACE VIEW v_inventory AS
SELECT s.*,p.unit_cost_pence,s.stock_quantity*p.unit_cost_pence inventory_value_pence
FROM inventory s JOIN products p ON p.product_id=s.product_id;
CREATE OR REPLACE VIEW v_monthly_financials AS
SELECT DATE_FORMAT(order_date,'%Y-%m') month,region,SUM(revenue_pence) revenue_pence,
       SUM(cogs_pence) cogs_pence,SUM(gross_profit_pence) gross_profit_pence,
       SUM(gross_profit_pence)/NULLIF(SUM(revenue_pence),0) gross_margin,
       COUNT(DISTINCT CASE WHEN quantity>0 THEN order_id END) valid_orders
FROM v_sales GROUP BY DATE_FORMAT(order_date,'%Y-%m'),region;
CREATE OR REPLACE VIEW v_collections_priority AS
WITH exposure AS (
 SELECT customer_id,SUM(outstanding_pence) outstanding_pence,
        SUM(CASE WHEN days_overdue>0 THEN outstanding_pence ELSE 0 END) overdue_pence,
        SUM(CASE WHEN days_overdue>90 THEN outstanding_pence ELSE 0 END) severe_pence,
        AVG(historical_delay_days) avg_historical_delay
 FROM v_receivables GROUP BY customer_id
)
SELECT exposure.*,DENSE_RANK() OVER (ORDER BY overdue_pence DESC) priority_rank FROM exposure;
CREATE OR REPLACE VIEW v_product_profitability AS
SELECT product_id, SUM(revenue_pence) revenue_pence,SUM(gross_profit_pence) gross_profit_pence,
 CASE WHEN SUM(revenue_pence)>0 THEN SUM(gross_profit_pence)/SUM(revenue_pence) END AS gross_margin
FROM v_sales GROUP BY product_id;
CREATE OR REPLACE VIEW v_inventory_period AS
SELECT snapshot_date,SUM(stock_quantity) stock_quantity,SUM(inventory_value_pence) inventory_value_pence
FROM v_inventory GROUP BY snapshot_date;
