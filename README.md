# Online Retail | Sales, Cancellations & Customer Analytics

An end-to-end **Data Analyst portfolio case study** using a real UK retailer's invoice-line data. This is a retrospective public-data analysis, not paid client work or a claim of implemented business savings.

## Business problem

**Scenario (simulated stakeholder):** A retail operations manager wants to understand billed sales trends, monetary reversals, geographic concentration and customer repeat purchasing. The goal is to prioritize reporting, verification and operational investigations. We do not have costs, stock availability, return reasons, fulfilment status or marketing spend, so profitability, inventory shortages, causal effects and actual financial impact cannot be claimed.

| Business question | Deliverable |
| --- | --- |
| How much value was billed and how much was reversed? | Positive, negative and net value KPIs |
| When did billed value change? | Monthly trends; full-month comparison |
| Which customer countries dominate billed value? | Country concentration report |
| Which codes lead positive billed value? | Ranked stock-code table (may include fees) |
| How many identifiable customers bought on multiple invoices? | Repeat-customer calculation with coverage warning |
| Can management trust the analysis? | Quality audit, row disposition log, sensitivity analysis, SQL/Pandas reconciliation |

## Data source

- **Chen, D. (2015). Online Retail [Dataset]. UCI Machine Learning Repository.** [Dataset page](https://archive.ics.uci.edu/dataset/352/online+retail) · [DOI: 10.24432/C5BW33](https://doi.org/10.24432/C5BW33).
- [Official ZIP download](https://archive.ics.uci.edu/static/public/352/online+retail.zip); original Excel workbook (541,909 invoice-line observations).
- Period: 1 December 2010 through 9 December 2011; UK-based online retailer with many wholesale customers. Values are in GBP.
- Data license: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source credit retained; derived outputs are labeled and transformed.
- The original workbook is deliberately not committed. The download script pulls it directly from UCI. The run's SHA-256 fingerprint is in [data_quality.json](reports/data_quality.json).
- This historical dataset does not describe the present market or a Canadian company.

## Project architecture

```text
UCI Excel workbook
        |
Python schema and quality checks
        |
Validated invoice-line fact + calendar dimension + exclusion audit
        |                          |
Pandas analysis             SQL analysis (SQLite / MySQL 8)
        |                          |
        +---- independent KPI reconciliation ----+
                             |
                   Findings, charts & BI-ready CSVs
                             |
                   Power BI reporting build guide
```

## Repository structure

```text
retail-analytics/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/                 # downloaded workbook; ignored by Git
│   └── processed/           # generated fact, dates, exclusion log; ignored
├── src/
│   ├── download.py          # official source acquisition
│   ├── pipeline.py          # schema validation, cleaning, audit, exports
│   ├── analyze.py           # Pandas/SQL analysis, charts, cross-checks
│   └── load_mysql.py        # optional MySQL loader
├── sql/
│   ├── 00_schema_mysql.sql  # dedicated MySQL 8 tables and constraints
│   └── 01_analysis.sql      # business queries: aggregates, JOIN, CTE, LAG
├── powerbi/
│   ├── BUILD_GUIDE.md       # exact model, visuals and validation
│   └── measures.dax         # measures to enter one at a time
├── reports/
│   ├── data_quality.json    # counts, missing fields, source fingerprint
│   ├── metrics.json         # reproducible headline results
│   ├── *.csv                # SQL result tables, including QA
│   └── figures/             # generated EDA figures
└── tests/
    └── test_pipeline.py     # independent synthetic edge-case tests
```

## Reproduce results (Windows PowerShell)

Install Python 3.10+ and Git; open the extracted **retail-analytics** directory in VS Code or a terminal.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/download.py
.\.venv\Scripts\python.exe src/pipeline.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe src/analyze.py
```

On macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python` instead. If the official download is unavailable, manually download the workbook from UCI, place it at `data/raw/Online Retail.xlsx`, then start at the pipeline step. No credentials or proprietary data are required for the core workflow.

### Optional MySQL 8+ track

1. Install MySQL Server and Workbench; start the local server.
2. Run `sql/00_schema_mysql.sql` in Workbench. It creates a dedicated `retail_portfolio` schema without dropping existing data.
3. Install connector and load the exported dataset (password prompted, never stored):
   ```powershell
   .\.venv\Scripts\python.exe -m pip install mysql-connector-python
   .\.venv\Scripts\python.exe src/load_mysql.py --user root
   ```
4. In Workbench, run `USE retail_portfolio;` then execute the statements in `sql/01_analysis.sql` individually. Compare output with the committed CSVs. The loader deliberately refuses a nonempty project database to prevent duplicate inserts.
5. The included SQL queries were executed against SQLite and checked against Pandas. MySQL-specific loading and DDL were not executed in this environment; verify them on your own MySQL 8 instance before claiming MySQL execution. SQLite is the runnable, dependency-free SQL path.

### Optional Power BI

Follow [Build guide](powerbi/BUILD_GUIDE.md) and [DAX measures](powerbi/measures.dax) after running the pipeline. The source files are BI-ready; a native PBIX has **not** been created or tested.

## Methodology

1. **Acquire / inspect:** read the official workbook, assert the exact eight-column schema, preserve invoice and product identifiers as text and assign a source-line ID.
2. **Validate / classify:** check parseable dates and numeric data, integer quantities and valid monetary precision, required fields and cancellation sign. Report missing values, exact repeats and unusual positive values.
3. **Clean:** exclude exact repeated rows in the primary estimate (retain sensitivity), invalid numeric fields, zero prices, missing required values, zero quantities and inconsistent positive cancellation lines. Missing descriptions/customer IDs do not invalidate monetary totals. Do not automatically discard negative transactions or statistical outliers.
4. **Model:** one cleaned row per invoice line, with separately derived date dimension for time reporting. Use integer ten-thousandths of GBP (`_1e4`) to preserve monetary precision and reconcile exactly; divide by 10,000 for displayed GBP.
5. **Analyze:** Pandas and SQL independently calculate KPIs, monthly and geographic totals, repeat-customer counts. Use calendar LEFT JOIN to include days with no lines, and CTE + LAG for month-over-month change.
6. **Reconcile:** verify row dispositions sum to raw count; check uniqueness of the artificial line ID, monetary arithmetic, required fields, signs and grouped totals. A synthetic unit-test fixture checks edge cases; it is not used in the business analysis.
7. **Communicate:** label historical and partial-period data, quote calculated measures, preserve limitations and propose actions to investigate rather than claiming realized benefits.

## Data quality audit (executed on original workbook)

| Quality measure | Result |
| --- | ---: |
| Raw rows | 541,909 |
| Exact repeated rows after first occurrence | 5,268 |
| Zero-price rows excluded after repeat exclusion | 2,510 |
| Invalid numeric rows excluded after repeat exclusion | 2 |
| Included financially valid lines | 534,129 |
| Raw missing customer IDs | 135,080 |
| Included missing customer IDs | 132,565 |
| Positive lines above global IQR upper fence (£38.40) | 42,624 |

The exclusion categories are mutually exclusive by precedence; missingness and outlier flags are separate, overlapping diagnostics. Repeated identical invoice rows may represent legitimate repeated items, not errors. The primary analysis removes them as a reproducible assumption; retaining valid repeats raises net line value from £9,748,131.07 to £9,769,872.05 (difference £21,740.98). The IQR rule flags a heavy-tailed positive-value distribution; it does not establish fraud, and flagged rows are retained.

## KPI definitions and key findings

| KPI | Definition | Observed result |
| --- | --- | ---: |
| Positive billed value | Sum of positive valid line values | £10,642,110.80 |
| Negative line value | Absolute sum of negative valid line values | £893,979.73 |
| Net line value | Positive value minus negative value | £9,748,131.07 |
| Negative-value ratio | Negative value / positive billed value | 8.40% |
| Distinct positive invoices | Distinct invoice IDs with positive lines | 19,960 |
| Average positive invoice value | Positive billed value / distinct positive invoices | £533.17 |
| Identifiable customers | Distinct nonmissing customer IDs with positive invoices | 4,338 |
| Repeat purchasers | Known customers with 2+ distinct positive invoices | 2,845 (65.58%) |
| Value with unknown customer | Positive billed value without a customer ID / all positive billed value | 16.49% |

Amounts rounded for display only; the full-precision outputs are under [reports/](reports/). A negative-value ratio is **not** the percentage of returned orders or refunds; the data do not reliably match negative lines to original sales or show payment settlement. Positive billed value may include delivery, postage or adjustments. Net line value is not profit or audited accounting revenue.

### Monthly dynamics

![Monthly line values](reports/figures/monthly.png)

November 2011 had the highest positive billed value among January–November 2011 (£1,503,866.78), up **30.63%** from October. January's negative-value ratio was about **19.04%**, higher than the overall ratio. December 2011 contains only the first nine days; it is shown but excluded from month-over-month analysis. These are descriptive trends, not a forecast or proof of seasonality.

### Geographic concentration

![Top customer countries](reports/figures/countries.png)

The United Kingdom accounted for about **84.59%** of positive billed value. Country means the recorded customer country, not necessarily shipping destination; concentration may reflect the retailer's location and wholesale business model.

### Distribution and code mix

![Line value distribution](reports/figures/line_distribution.png)

The stock-code ranking includes non-merchandise codes, including `DOT`; it is a line-code ranking, not a manufactured list of product SKUs. Extreme values are flagged and retained. The data contain wholesale buyers, so large quantities may be legitimate.

## Business recommendations

| Evidence | Proposed action | Measurement to validate later |
| --- | --- | --- |
| January 2011 negative-value ratio ~19.04%; overall 8.40% | Ask finance to reconcile large negative lines with original invoices and categorize return vs correction causes | Reconciliation coverage, verified return value by cause |
| November positive billings increased 30.63% from October | Review fulfilment capacity and product availability before comparable future peak periods, after collecting stock and fulfilment data | Backorders, delivery time, forecast error |
| UK contributes ~84.59% of positive billed value | Monitor country concentration; assess non-UK operations with actual cost and delivery data before deciding to expand | Country margin, delivery service levels |
| 16.49% of positive value lacks customer ID | Investigate customer-ID capture and check whether anonymous purchases are expected | Identified-customer value coverage |
| 65.58% of customers with known IDs purchased on multiple observed invoices | Explore retention and repeat behavior after verifying customer coverage and cohorts | Cohort repeat rates over comparable periods |

These are proposed next steps, not implemented interventions, measured improvements or guaranteed savings.

## Limitations

- Historical, single-retailer data with many wholesale customers; not necessarily representative of modern retail or Canada.
- Data records invoice lines, not confirmed orders shipped, payments settled, refunds processed, customers acquired or inventory levels.
- Missing customer IDs restrict repeat-customer analysis. Observation-window repeat rate is not a lifetime retention rate.
- Exact repeats may be legitimate. Sensitivity quantifies their effect instead of silently assuming all duplicates are errors.
- December 2011 is partial; Jan–Nov comparison is descriptive, not causally established seasonality.
- Some stock codes represent fees or adjustments; no clean merchandise taxonomy, category or cost fields.
- No profit, margin, actual stockout rate, marketing ROI, causal effects or realized savings can be derived.
- MySQL and Power BI implementation instructions are provided but require local verification. In this environment, Python, SQLite, and cross-checks were executed.

## Upload to your GitHub

Create an empty GitHub repository named `retail-analytics` (do not initialize with a README). From this folder:

```bash
git init
git add .
git status
git diff --cached --stat
git commit -m "Build reproducible online retail analytics case study"
git branch -M main
git remote add origin https://github.com/RohanN1997/retail-analytics.git
git push -u origin main
```

If your account or repository name differs, replace the remote URL with the exact one shown by GitHub. Authenticate through Git Credential Manager or GitHub's supported authentication. Never commit credentials. Before pushing, check `git status` and ensure neither raw workbook nor processed invoice-level data are staged.

## Interview practice before listing this project on your resume

- Explain why invoice-line grain differs from order grain, and why distinct invoices are needed.
- Recreate the UK share, negative-value ratio and repeat-customer calculation without the solution.
- Explain why customer missingness does not justify dropping those rows from sales.
- Explain exact-repeat handling, sensitivity and why flagged extremes are retained.
- Rebuild the calendar LEFT JOIN and month-over-month CTE with LAG.
- Run the code yourself from a fresh clone, compare results, and rebuild the Power BI report independently. Document your learning and edits; be transparent about assisted code development.

## Attribution

Dataset: Chen, D. (2015), UCI Online Retail, DOI 10.24432/C5BW33, CC BY 4.0. Analysis and charts are derived from the downloaded source, with transformations described above. This repository is an educational portfolio project.
