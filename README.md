# Online Retail Sales & Customer Analytics

A guided portfolio case study in retail performance, customer behavior, and data quality using the original UCI Online Retail transactions. The analysis examines a UK-based online retailer from December 2010 to December 2011. It is a historical case study, not work commissioned by the retailer.

![Executive dashboard: billed value, monetary reversals, repeat purchasing and geographic concentration](reports/figures/executive_dashboard.png)

## Business questions and results

The analysis gives a retail operations team a starting point for reviewing monthly performance, negative transactions, country concentration, and customer coverage.

| Metric | Result |
|---|---:|
| Source invoice lines | 541,909 |
| Financially valid lines included | 534,129 |
| Positive billed value | £10,642,110.80 |
| Absolute negative line value | £893,979.73 |
| Net line value | £9,748,131.07 |
| Negative-value ratio | 8.40% |
| Distinct positive invoices | 19,960 |
| Identifiable purchasing customers | 4,338 |
| Repeat customers among identifiable purchasers | 2,845 (65.58%) |
| Positive billed value missing customer ID | 16.49% |

Results are calculated from the source workbook and independently reconciled using Pandas and SQLite. See [metrics.json](reports/metrics.json), [monthly results](reports/monthly.csv), [country results](reports/countries.csv) and the [full methodology](docs/methodology.md).

### Findings and recommended investigations

- **Monthly performance:** November 2011 had the highest billed value among January–November, up 30.63% from October. Review fulfillment capacity and stock availability ahead of comparable future peaks; confirm with operational data first.
- **Negative transactions:** January 2011 had a 19.04% negative-value ratio against 8.40% overall. Reconcile large negative lines against original invoices and distinguish returns from corrections.
- **Country concentration:** 84.59% of positive billed value came from customers recorded in the UK. Review exposure and service costs by country before considering expansion.
- **Customer coverage:** Customer IDs are missing for 16.49% of positive billed value. Check whether anonymous purchases are expected and improve reporting coverage where appropriate.

These are proposed investigations, not claims of implemented savings or operational improvements.

## Workflow

```mermaid
flowchart LR
    A[UCI workbook] --> B[Python validation and cleaning]
    B --> C[Invoice-line fact and date dimension]
    C --> D[Pandas analysis]
    C --> E[SQL analysis]
    D --> F[Reconciled results]
    E --> F
    F --> G[Executive dashboard and recommendations]
    C --> H[Power BI model specification]
```

| Component | Implementation |
|---|---|
| Acquisition | [download.py](src/download.py) downloads the official UCI workbook |
| Quality and transformation | [pipeline.py](src/pipeline.py) checks schema, missing values, duplicates, numeric validity and outliers |
| SQL analysis | [01_analysis.sql](sql/01_analysis.sql) uses aggregates, calendar LEFT JOIN, CTEs and LAG |
| Independent cross-check | [analyze.py](src/analyze.py) compares Pandas and SQL calculations and exports aggregate results |
| Reporting | [dashboard.py](src/dashboard.py) generates the executive dashboard from verified reports |
| Testing | [test_pipeline.py](tests/test_pipeline.py) exercises cleaning edge cases with a small synthetic test fixture |

### Data quality decisions

The pipeline excludes 5,268 exact repeated rows, 2,510 zero-price rows and 2 invalid numeric rows using mutually exclusive disposition rules. The remaining 534,129 lines have consistent line IDs, signs and monetary arithmetic. Exact repeats may be legitimate; retaining financially valid repeats increases net line value by £21,740.98. Missing customer IDs remain in monetary totals but are excluded from customer counts. The IQR rule flags extreme positive line values without dropping them.

The [quality audit](reports/data_quality.json) records exclusion counts, missingness, source SHA-256 and date coverage. The [SQL quality report](reports/quality.csv) documents the completed integrity checks.

## Reproduce the analysis

Python 3.10+ and the dependencies in [requirements.txt](requirements.txt) are required. Clone the repository, change into the project directory and run:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python src/download.py
python src/pipeline.py
python -m unittest discover -s tests -v
python src/analyze.py
python src/dashboard.py
```

The raw workbook and generated transaction-level data are deliberately excluded from version control. Aggregate results, charts and quality reports are committed. No credentials are required for the Python/SQLite workflow.

**Optional MySQL 8:** run [00_schema_mysql.sql](sql/00_schema_mysql.sql) in MySQL Workbench, install `mysql-connector-python`, run `python src/load_mysql.py --user root` and execute the analytical SQL. The loader prompts for credentials and refuses to overwrite a nonempty database. MySQL-specific DDL and loading require verification on a MySQL instance.

**Power BI:** [model and report build instructions](powerbi/BUILD_GUIDE.md) and [DAX measures](powerbi/measures.dax) use the generated BI-ready fact and date files. The completed executive dashboard above is a Python-generated report, not a Power BI PBIX. Native Power BI rendering and DAX execution have not been verified.

## Source and limitations

Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. [Dataset](https://archive.ics.uci.edu/dataset/352/online+retail) · [DOI 10.24432/C5BW33](https://doi.org/10.24432/C5BW33) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This analysis transforms the original 541,909 invoice lines of a UK online retailer, including many wholesale customers.

- Net line value is not profit or audited revenue; the dataset has no costs or settlement records.
- Negative-value ratio measures the value of negative lines relative to positive billed value, not a count of returned orders.
- The last month ends December 9, 2011 and is excluded from full-month comparisons.
- Repeat purchasing is measured only over the observed period and among known IDs; some line codes represent fees rather than merchandise.

The original dataset and transformations are attributed above. This is an educational portfolio project developed with assisted implementation; code, tests, and results are available for review and reproduction.
