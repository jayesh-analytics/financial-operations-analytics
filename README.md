# Financial & Operations Analytics

**Portfolio case study:** financial performance, receivables, profitability and working capital for a retail business.

**Reporting period:** 1 January–30 November 2011 (334 days). **Currency:** GBP.  
**Live dashboard:** [GitHub Pages](https://jayesh-analytics.github.io/financial-operations-analytics/) · [Successful build, deployment and browser verification](https://github.com/jayesh-analytics/financial-operations-analytics/actions/runs/52224046929).

## Business questions

- Where is cash tied up in overdue receivables and stock?
- Which customers show historical late-payment behavior?
- Which products and customer groups have weak gross margin?
- What operational exposure warrants investigation?

## Data and provenance

Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. [Dataset](https://archive.ics.uci.edu/dataset/352/online+retail) · [DOI](https://doi.org/10.24432/C5BW33) · CC BY 4.0.

Original dataset: 541,909 transaction lines; 355,834 included merchandise lines, 4,184 pseudonymized customers and 3,580 products in the reporting scope. Source SHA-256: `43465a06f2ccf7c8b5bd2892bc7defb52f97487934fe93b16ae4c3936424676d`.

Observed: quantity, price, dates, product and customer identifiers, region, returns.  
Simulated: unit cost, credit invoices/due dates/payment allocations and opening/month-end stock. The deterministic model is illustrative, not real-company accounting or credit assessment. Customer identifiers are pseudonymized; no names or private data are used. Non-merchandise codes, missing customers, invalid prices and duplicate-identical lines are excluded; signed returns remain except products lacking a positive-sale reference. Duplicates might be legitimate repeats. No independent discount or credit-note field; credit model uses positive sales only, with no assumed credit-note links.

## Results and limits

| Metric | Value |
|---|---:|
| Net sales, observed scoped transactions | £7,366,524.51 |
| Gross profit, modeled costs | £2,266,354.24 |
| Gross margin | 30.77% |
| Outstanding modeled receivables | £1,703,888.04 |
| Overdue modeled receivables | £745,696.07 |
| Closing modeled inventory | £822,866.54 |
| Closing-AR DSO approximation | 74.43 days |
| Period inventory turnover | 10.51x |
| Period inventory days | 31.79 |

Gross margin is not net profitability. DSO uses closing AR / modeled credit sales × 334 days, not average AR. Inventory turnover/DIO use twelve modeled snapshots, including opening December 2010. Stockout and slow-moving flags indicate investigation, not confirmed problems.

## Reproduce

Requires Python 3.12+ with compatible packages, MySQL 8.0, Node.js 22+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Downloads the original UCI workbook if --source is omitted.
python analytics/pipeline.py
# Or use the authorized local downloaded workbook:
python analytics/pipeline.py --source "/path/to/Online Retail.xlsx"
```

Generated CSVs are stored under ignored `work/`; dashboard analytical snapshot under `dashboard/public/data/`. The Python notebook independently recalculates from these prepared tables. Run `jupyter notebook analytics/financial_analysis.ipynb` from project root or set `FINANCE_WORK` to an alternate processed directory.

### MySQL 8 independent reconciliation

Start MySQL, then use a credential with permission to create the dedicated `financial_operations_analytics` schema. Do not store a real password in Git. The loader refuses to overwrite populated project tables.

```bash
export MYSQL_USER="your_mysql_user"
read -s MYSQL_PASSWORD
export MYSQL_PASSWORD
python analytics/pipeline.py --mysql
unset MYSQL_PASSWORD
```

SQL scripts are in `sql/`. The loader validates MySQL totals against independently calculated Python totals before marking the snapshot SQL-verified. Local MySQL execution was unavailable in the restricted authoring environment; GitHub Actions successfully ran the independent reconciliation using an isolated MySQL 8 service before deploying.

### Dashboard

```bash
cd dashboard
npm install
npm run dev
```

Next.js static export: `npm run build`. On GitHub Pages the dashboard reads validated snapshot data and computes interactive views in the browser, without an exposed local MySQL service or backend API. Sales region/month filters scope sales; as-of receivables use region only; inventory is global. The GitHub Actions workflow builds from this same repository, verifies SQL/Python, and deploys to Pages. The repository has GitHub Actions configured as its Pages publishing source.

## Deliverables

PDF reports and the Excel workbook listed below were generated in the local project workspace; their binary upload is pending device reconnection. The source code and four live dashboard screenshots are already in this repository.

- [SQL schema](sql/schema.sql), [views](sql/analytics.sql), [analysis queries](sql/analysis_queries.sql)
- [Data model and technical specification](reports/Data-Model-and-Technical-Specification.pdf)
- [Excel reconciliation](reports/Financial-Reconciliation.xlsx); complete invoice register and reusable Power Query M definition (native connection and refresh not verified)
- [Executed Python notebook](analytics/financial_analysis.ipynb) and [repeatable pipeline](analytics/pipeline.py)
- [Metric dictionary and data quality](reports/Metric-Dictionary-and-Data-Quality.pdf)
- [DAX measures](reports/DAX-Measures.pdf) (not executed in Power BI Desktop)
- [Two-page case study](reports/Financial-Analytics-Case-Study.pdf)
- [Executive memo](reports/Executive-Memo.pdf)
- [AI-assisted exception report](reports/AI-Assisted-Exception-Report.pdf)
- [Next.js dashboard](dashboard/) and [single-repository publishing workflow](.github/workflows/pages.yml)
- [Four verified live dashboard screenshots](screenshots/)

## Independent verification

The executed notebook and pipeline recalculate monetary controls and isolate test exceptions. AI is used for explanation only. All monetary totals are computed deterministically, integer pence. The production dashboard build, isolated MySQL 8 reconciliation and live Playwright checks passed. Browser checks covered all four dashboard sections, the regional filter/reset, invoice drill-through, narrow mobile viewport and runtime errors. Native Power Query refresh and DAX execution in Power BI Desktop have not been verified.

## Design

The dashboard is a compact, responsive finance operating interface using Impeccable's operate-mode workflow: source labels, reporting cutoffs, legible trends, accessible controls, reconciliation strip and direct invoice detail. See [product context](PRODUCT.md) and [design direction](DESIGN.md).
