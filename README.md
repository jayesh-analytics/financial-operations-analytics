# Financial Operations Analytics

**Live dashboard** · [jayesh-analytics.github.io/financial-operations-analytics/](https://jayesh-analytics.github.io/financial-operations-analytics/)  
**Dataset** · [UCI Online Retail, Daqing Chen (2015), CC BY 4.0](https://archive.ics.uci.edu/dataset/352/online+retail)

## Project overview

I built a retail finance dashboard to answer three questions: which products and customers drive gross profit, which overdue invoices should be collected first, and how much cash is tied up in inventory? The analysis covers **January–November 2011**, with **355,834 cleaned transaction lines** and all financial results reported in GBP.

Sales and returns come from the original transactions. Costs, invoice payments, and inventory balances were modeled to illustrate how a finance team could analyze working capital.

![Executive overview of the Financial Operations Analytics dashboard](dashboard/screenshots/01-executive-overview.png)

## What I built

- **[Data preparation](python-notebook/pipeline.py)** — Cleaned transaction records, kept returns as negative sales, and documented exclusions before calculating the metrics.
- **[MySQL data model and queries](sql/)** — Connected sales, customers, invoices, payments, and inventory. Wrote queries for monthly trends, customer concentration, receivables aging, and inventory turnover.
- **[Python analysis notebook](python-notebook/financial_analysis.ipynb)** — Calculated gross profit, aging balances, and stock metrics, with charts and reconciliation checks.
- **[Excel reconciliation workbook](reports/Financial-Reconciliation.xlsx)** — Tied invoice totals to payments received and balances outstanding at the reporting date.
- **[Interactive Next.js dashboard](dashboard/)** — Built four views: executive overview, receivables and collections, profitability, and inventory risk. Added region filters and invoice drill-through. [View all four screenshots](dashboard/screenshots/).
- **[Analysis and handover reports](reports/)** — Documented the findings, data model, technical tickets, metric definitions, exceptions, and DAX formulas.

## Results

| Metric | Result |
| --- | ---: |
| Net sales from retained transactions | £7.37m |
| Modeled gross profit and margin | £2.27m · 30.77% |
| Modeled outstanding receivables | £1.70m |
| Modeled overdue receivables | £745.7k |
| Modeled closing inventory | £822.9k |

The findings suggest three priorities: follow up on the largest overdue balances, review low-margin products with meaningful sales, and investigate slow-moving stock. [Read the case study](reports/Financial-Analytics-Case-Study.pdf).

## Run the dashboard locally

```bash
cd dashboard
npm install
npm run dev
```

The local dashboard reads the analytical snapshot at `dashboard/public/data/analysis.json`.
