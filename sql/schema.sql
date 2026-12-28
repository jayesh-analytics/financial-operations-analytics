CREATE DATABASE IF NOT EXISTS financial_operations_analytics CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE financial_operations_analytics;
CREATE TABLE IF NOT EXISTS customers (
  customer_id VARCHAR(20) PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS products (
  product_id VARCHAR(32) PRIMARY KEY,
  product_name VARCHAR(255) NOT NULL,
  unit_cost_pence BIGINT NOT NULL CHECK (unit_cost_pence > 0)
);
CREATE TABLE IF NOT EXISTS orders (
  line_id BIGINT PRIMARY KEY, order_id VARCHAR(32) NOT NULL,
  customer_id VARCHAR(20) NOT NULL, product_id VARCHAR(32) NOT NULL,
  order_date DATE NOT NULL, quantity INT NOT NULL CHECK (quantity <> 0),
  unit_price_pence BIGINT NOT NULL CHECK (unit_price_pence > 0),
  discount_pence BIGINT NOT NULL DEFAULT 0, region VARCHAR(20) NOT NULL,
  FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
  FOREIGN KEY (product_id) REFERENCES products(product_id),
  INDEX idx_orders_date_region (order_date,region), INDEX idx_order_id (order_id)
);
CREATE TABLE IF NOT EXISTS invoices (
  invoice_id VARCHAR(100) PRIMARY KEY, customer_id VARCHAR(20) NOT NULL,
  order_id VARCHAR(32) NOT NULL, region VARCHAR(20) NOT NULL,
  invoice_date DATE NOT NULL, due_date DATE NOT NULL,
  invoice_amount_pence BIGINT NOT NULL CHECK(invoice_amount_pence > 0),
  CHECK(due_date>=invoice_date), FOREIGN KEY(customer_id) REFERENCES customers(customer_id),
  INDEX idx_invoice_due (due_date)
);
CREATE TABLE IF NOT EXISTS payments (
  payment_id VARCHAR(120) PRIMARY KEY, invoice_id VARCHAR(100) NOT NULL,
  payment_date DATE NOT NULL, payment_amount_pence BIGINT NOT NULL CHECK(payment_amount_pence>0),
  FOREIGN KEY (invoice_id) REFERENCES invoices(invoice_id), INDEX idx_payment_date (payment_date)
);
CREATE TABLE IF NOT EXISTS inventory (
  product_id VARCHAR(32) NOT NULL, snapshot_date DATE NOT NULL, stock_quantity INT NOT NULL CHECK(stock_quantity>=0),
  monthly_sales_quantity BIGINT NOT NULL CHECK(monthly_sales_quantity>=0),
  PRIMARY KEY(product_id,snapshot_date), FOREIGN KEY(product_id) REFERENCES products(product_id)
);
