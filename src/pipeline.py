"""Raw UCI workbook -> validated line-item fact table -> reproducible outputs."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/Online Retail.xlsx"
PROCESSED = ROOT / "data/processed"
REPORTS = ROOT / "reports"
EXPECTED = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate",
            "UnitPrice", "CustomerID", "Country"]
SCALE = 10_000  # integer ten-thousandths of GBP; preserves source price precision

def clean(raw):
    """Classify every row exactly once; preserve a source row identifier.
    Exact repeated rows are excluded for the primary estimate, but the
    unadjusted sensitivity total is also reported (duplicates may be valid).
    """
    if list(raw.columns) != EXPECTED:
        raise ValueError(f"Unexpected schema: {list(raw.columns)}")
    raw = raw.copy()
    duplicate = raw.duplicated(keep="first")
    d = raw.rename(columns={"InvoiceNo":"invoice_no", "StockCode":"stock_code",
        "Description":"description", "Quantity":"quantity", "InvoiceDate":"invoice_date",
        "UnitPrice":"unit_price", "CustomerID":"customer_id", "Country":"country"})
    d.insert(0, "line_id", np.arange(1, len(d)+1))
    for col in ["invoice_no","stock_code","description","country"]:
        d[col] = d[col].astype("string").str.strip().replace("", pd.NA)
    d["invoice_date"] = pd.to_datetime(d["invoice_date"], errors="coerce")
    d["quantity"] = pd.to_numeric(d["quantity"], errors="coerce")
    d["unit_price"] = pd.to_numeric(d["unit_price"], errors="coerce")
    ids = pd.to_numeric(d["customer_id"], errors="coerce")
    invalid_customer = d["customer_id"].notna() & (~np.isfinite(ids) | (ids % 1 != 0) | (ids <= 0))
    d["customer_id"] = ids.where(~invalid_customer).astype("Int64").astype("string")
    required = d[["invoice_no","stock_code","country","invoice_date","quantity","unit_price"]].isna().any(axis=1)
    invalid_num = (~np.isfinite(d["quantity"]) | ~np.isfinite(d["unit_price"]) |
                   (d["quantity"] % 1 != 0) | (d["unit_price"] < 0) |
                   ((d["unit_price"]*SCALE - (d["unit_price"]*SCALE).round()).abs() > 1e-6))
    is_cancel = d["invoice_no"].str.upper().str.startswith("C").fillna(False)
    # Disposition precedence produces mutually exclusive counts.
    reasons = np.select(
        [duplicate, required, invalid_num, d["quantity"].eq(0),
         d["unit_price"].eq(0), is_cancel & d["quantity"].gt(0)],
        ["exact_repeat","missing_required","invalid_numeric","zero_quantity",
         "zero_price","positive_cancellation"], default="included")
    d["disposition"] = reasons
    valid = d.loc[d["disposition"].eq("included")].copy()
    valid["quantity"] = valid["quantity"].astype("int64")
    valid["unit_price_1e4"] = (valid["unit_price"]*SCALE).round().astype("int64")
    valid["value_1e4"] = valid["quantity"] * valid["unit_price_1e4"]
    valid["line_type"] = np.where(valid["quantity"] > 0, "positive", "negative")
    valid["cancel_flag"] = valid["invoice_no"].str.upper().str.startswith("C").astype(int)
    valid["date"] = valid["invoice_date"].dt.strftime("%Y-%m-%d")
    valid["month"] = valid["invoice_date"].dt.strftime("%Y-%m")
    pos = valid.loc[valid["line_type"].eq("positive"), "value_1e4"]
    if len(pos):
        q1, q3 = pos.quantile([0.25,0.75])
        threshold = float(q3 + 1.5*(q3-q1))
    else:
        threshold = 0.0
    # Flag unusual high-value positive lines; do not silently discard them.
    valid["high_value_flag"] = ((valid["line_type"]=="positive") &
                                (valid["value_1e4"] > threshold)).astype(int)
    valid["invoice_date"] = valid["invoice_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    cols = ["line_id","invoice_no","stock_code","description","quantity",
            "invoice_date","date","month","unit_price_1e4","customer_id","country",
            "line_type","cancel_flag","value_1e4","high_value_flag"]
    fact = valid[cols].copy()
    # Sensitivity: compute comparable monetary totals if repeated rows retained.
    repeat_valid = duplicate & ~required & ~invalid_num & d["quantity"].ne(0) & d["unit_price"].gt(0) & ~(is_cancel & d["quantity"].gt(0))
    repeat_value = int((d.loc[repeat_valid,"quantity"] *
                       (d.loc[repeat_valid,"unit_price"]*SCALE).round()).sum())
    audit = {
        "raw_rows": int(len(raw)),
        "raw_missing_by_column": {k:int(v) for k,v in raw.isna().sum().items()},
        "raw_exact_repeats": int(duplicate.sum()),
        "dispositions": {str(k):int(v) for k,v in d["disposition"].value_counts().items()},
        "included_rows": int(len(fact)),
        "included_missing_customer_id": int(fact["customer_id"].isna().sum()),
        "included_missing_description": int(fact["description"].isna().sum()),
        "invalid_customer_ids_treated_as_unknown": int(invalid_customer.sum()),
        "high_value_positive_iqr_threshold_gbp": threshold/SCALE,
        "high_value_positive_lines": int(fact["high_value_flag"].sum()),
        "repeat_net_value_if_included_1e4": repeat_value,
    }
    assert sum(audit["dispositions"].values()) == len(raw)
    assert fact["line_id"].is_unique
    assert fact["value_1e4"].eq(fact["quantity"]*fact["unit_price_1e4"]).all()
    assert (fact["unit_price_1e4"] > 0).all()
    assert not fact[["invoice_no","stock_code","country","invoice_date"]].isna().any().any()
    excluded = d.loc[d["disposition"].ne("included"), ["line_id","disposition"]]
    return fact, audit, excluded

def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    if not RAW.exists():
        raise SystemExit("Run python src/download.py first")
    raw = pd.read_excel(RAW, dtype={"InvoiceNo":str,"StockCode":str})
    fact, audit, excluded = clean(raw)
    audit["source_sha256"] = hashlib.sha256(RAW.read_bytes()).hexdigest()
    audit["source_file"] = RAW.name
    audit["first_included_date"] = str(fact["date"].min())
    audit["last_included_date"] = str(fact["date"].max())
    fact.to_csv(PROCESSED/"fact_transactions.csv", index=False)
    excluded.to_csv(PROCESSED/"excluded_rows.csv", index=False)
    dates = pd.DataFrame({"date":pd.date_range(fact["date"].min(), fact["date"].max())})
    dates["year"] = dates["date"].dt.year
    dates["month_number"] = dates["date"].dt.month
    dates["month"] = dates["date"].dt.strftime("%Y-%m")
    dates["date"] = dates["date"].dt.strftime("%Y-%m-%d")
    dates.to_csv(PROCESSED/"dim_date.csv",index=False)
    (REPORTS/"data_quality.json").write_text(json.dumps(audit, indent=2)+"\n")
    print(json.dumps(audit, indent=2))

if __name__ == "__main__":
    main()
