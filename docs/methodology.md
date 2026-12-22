# Analytics methodology and detailed findings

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

Amounts rounded for display only; the full-precision outputs are under [reports/](../reports/). A negative-value ratio is **not** the percentage of returned orders or refunds; the data do not reliably match negative lines to original sales or show payment settlement. Positive billed value may include delivery, postage or adjustments. Net line value is not profit or audited accounting revenue.

### Monthly dynamics

![Monthly line values](../reports/figures/monthly.png)

November 2011 had the highest positive billed value among January–November 2011 (£1,503,866.78), up **30.63%** from October. January's negative-value ratio was about **19.04%**, higher than the overall ratio. December 2011 contains only the first nine days; it is shown but excluded from month-over-month analysis. These are descriptive trends, not a forecast or proof of seasonality.

### Geographic concentration

![Top customer countries](../reports/figures/countries.png)

The United Kingdom accounted for about **84.59%** of positive billed value. Country means the recorded customer country, not necessarily shipping destination; concentration may reflect the retailer's location and wholesale business model.

### Distribution and code mix

![Line value distribution](../reports/figures/line_distribution.png)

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

