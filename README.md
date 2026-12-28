# Financial Operations Analytics

**Live dashboard** · [jayesh-analytics.github.io/financial-operations-analytics/](https://jayesh-analytics.github.io/financial-operations-analytics/)

**Dataset** · [UCI Online Retail, Daqing Chen (2015), CC BY 4.0](https://archive.ics.uci.edu/dataset/352/online+retail)

![Executive overview of the Financial Operations Analytics dashboard](dashboard/screenshots/01-executive-overview.png)

## Why I built it

Sales totals tell only part of the story. I wanted to see which products contributed to gross profit, which overdue invoices to follow up on first, and how much cash was tied up in stock. The case study covers January–November 2011 in GBP.

## What I implemented

1. Cleaned the retail transactions, kept returns as negative sales, and documented the records excluded from the analysis.
2. Modeled orders, products, customers, invoices, payments, and stock in MySQL. Built queries for monthly trends, receivables aging, customer concentration, and inventory turnover.
3. Used Python to calculate the metrics and Excel to reconcile invoice amounts, payments, and outstanding balances.
4. Built four Next.js dashboard views covering the executive overview, collections, profitability, and inventory risk.

Sales and returns come from the source dataset. Unit costs, invoice payment activity, and stock balances are simulated because the dataset does not include them.

## What I found

| Metric | Result |
| --- | ---: |
| Net sales from the retained transactions | £7.37m |
| Gross profit and margin using modeled costs | £2.27m · 30.77% |
| Outstanding receivables in the modeled ledger | £1.70m |
| Overdue portion of modeled receivables | £745.7k |
| Closing inventory in the model | £822.9k |

The analysis points to three next steps: prioritize customers with the largest overdue balances, review low-margin products with meaningful sales, and investigate slow-moving stock.

## Project files

- [SQL](sql/) · [Schema](sql/schema.sql), [analytical views](sql/analytics.sql), and [step-by-step analysis queries](sql/analysis_queries.sql).
- [Python notebook](python-notebook/financial_analysis.ipynb) · Executed analysis with charts. [Data preparation script](python-notebook/pipeline.py).
- [Dashboard](dashboard/) · Next.js source and [four report screenshots](dashboard/screenshots/).
- [Reports](reports/) · Case study, executive memo, data model and technical tickets, Excel reconciliation, DAX reference, metric dictionary, and exception report.

## Run the dashboard locally

```bash
cd dashboard
npm install
npm run dev
```

The local dashboard reads the analytical snapshot at `dashboard/public/data/analysis.json`.
