# Power BI Desktop: Retail Performance Report

**Status:** This is a reproducible build specification with tested input data, not a finished or tested PBIX. Follow it yourself before listing Power BI as demonstrated proficiency.

## Import and transform

1. Run Python's download and pipeline steps from the README. Open Power BI Desktop → Get Data → Text/CSV → choose `data/processed/fact_transactions.csv` → Transform Data.
2. Name the query **FactTransactions**. Remove an automatically generated Changed Type step if it changed identifiers. Set `invoice_no`, `stock_code`, `description`, `customer_id`, `country`, `line_type`, and `month` to Text. Empty customer IDs remain null. Set `invoice_date` to Date/Time and `date` to Date. Set the integer fields `line_id`, `quantity`, `unit_price_1e4`, `value_1e4`, `cancel_flag`, `high_value_flag` to Whole Number. Never treat invoice numbers as a numerical measure.
3. Import `data/processed/dim_date.csv`, name it **DimDate**. Set `date` to Date, `year` and `month_number` to Whole Number, `month` to Text. Close & Apply.
4. In Model view, create one-to-many (*single direction*) relationship **DimDate[date] (1) → FactTransactions[date] (*)**. Mark DimDate as date table using its date column. Turn off auto date/time if appropriate.
5. Keep the fact's integer-scaled monetary fields hidden from report consumers and expose measures from `measures.dax`. Create each measure separately using Modeling → New measure; select the FactTransactions table as home. Use GBP currency formatting with two decimals, ratio and repeat rate as percentage; invoice and customer counts as whole numbers.

## Data dictionary

| Column | Meaning |
|---|---|
| line_id | Generated unique source row ordinal, not an original transaction ID |
| invoice_no | Original invoice ID; C prefix indicates cancellation |
| stock_code | Original line code; can include fees and charges |
| description | Original line description, trimmed |
| quantity | Signed item quantity |
| invoice_date | Original invoice timestamp (time zone not established) |
| date / month | Date and YYYY-MM from invoice timestamp |
| unit_price_1e4 | Unit price in 1/10,000 GBP |
| customer_id | Source customer ID; null if unknown |
| country | Recorded customer country |
| line_type | positive or negative financially valid line |
| cancel_flag | 1 for invoice IDs beginning C |
| value_1e4 | Signed quantity × scaled unit price |
| high_value_flag | 1 for positive lines above global IQR upper fence; not a fraud flag |

## Report design

### Page 1 — Sales performance

- Header: **Online Retail | Historical invoice analytics (GBP)**
- Cards: Positive Billed Value, Negative Line Value, Net Line Value, Positive Invoices, Negative Value Ratio.
- Column/line visual: DimDate[month] on axis, Positive Billed Value and Net Line Value as values. Mark Dec 2011 partial (1–9 Dec) and avoid interpreting it as a normal month.
- Horizontal bar: top 8 countries by Positive Billed Value.
- Slicers: DimDate[date] and FactTransactions[country].
- Footnote: Positive/negative line amounts include adjustments; net line value is not profit.

### Page 2 — Customer & data quality

- Cards: Known Positive Customers, Repeat Customers, Repeat Customer Rate, Unknown Customer Value Share.
- Country table: positive value, negative value and negative ratio sorted by positive value.
- Stock-code table: stock code, Positive Billed Value, Positive Quantity. Label as **line codes**, not products; some codes may represent fees.
- Page note: repeat customer rate uses observed known customers and is filter-dependent, not lifetime retention.
- Present raw workbook/exclusion counts as annotations referencing reports/data_quality.json, independent of filter context (do not pretend the cleaned fact contains excluded records).

## Acceptance checks (clear slicers)

Compare your Power BI outputs with reports/metrics.json:

| Measure | Expected |
|---|---:|
| Valid Lines | 534,129 |
| Positive Billed Value | £10,642,110.80 |
| Negative Line Value | £893,979.73 |
| Net Line Value | £9,748,131.07 |
| Positive Invoices | 19,960 |
| Known Positive Customers | 4,338 |
| Repeat Customers | 2,845 |
| Repeat Customer Rate | 65.58% |
| Unknown Customer Value Share | 16.49% |
| Negative Value Ratio | 8.40% |
| Average Positive Invoice Value | £533.17 |

Filter United Kingdom and compare to countries.csv. Filter November 2011 and compare monthly.csv. Check that selecting a date affects both fact values and customer counts. Fix mismatches before screenshots or resume claims.

Save a PBIX locally; .gitignore prevents accidental publication of embedded row-level data. Export screenshots of your completed report, add them to reports/figures if desired, and update your README only after verifying the report.
