"""Independent Pandas analysis and SQLite execution of portable MySQL 8 queries."""
import json
import re
import sqlite3
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT/"data/processed"
REPORTS = ROOT/"reports"
SCALE = 10_000

def queries():
    content = (ROOT/"sql/01_analysis.sql").read_text()
    for chunk in re.split(r"^-- name: ",content,flags=re.M)[1:]:
        name, query = chunk.split("\n",1)
        yield name.strip(), query.strip()

def main():
    REPORTS.mkdir(exist_ok=True)
    (REPORTS/"figures").mkdir(exist_ok=True)
    fact = pd.read_csv(PROCESSED/"fact_transactions.csv",
        dtype={"invoice_no":"string","stock_code":"string","customer_id":"string",
               "country":"string","month":"string","description":"string"},
        keep_default_na=False, na_values=[""])
    positive = fact.loc[fact.line_type.eq("positive")].copy()
    negative = fact.loc[fact.line_type.eq("negative")].copy()
    known = positive.dropna(subset=["customer_id"])
    gross = int(positive.value_1e4.sum())
    neg = -int(negative.value_1e4.sum())
    kpi = {"lines":len(fact),"gross_positive_1e4":gross,"negative_1e4":neg,
           "net_1e4":gross-neg,"positive_invoices":positive.invoice_no.nunique(),
           "known_positive_customers":known.customer_id.nunique(),
           "unknown_customer_positive_1e4":int(positive.loc[positive.customer_id.isna(),"value_1e4"].sum())}
    repeat = int((known.groupby("customer_id").invoice_no.nunique()>=2).sum())
    # SQLite is built into Python. Same SELECT scripts work in MySQL 8+.
    results = {}
    with sqlite3.connect(":memory:") as con:
        fact.to_sql("fact_transactions",con,index=False)
        pd.read_csv(PROCESSED/"dim_date.csv").to_sql("dim_date",con,index=False)
        for name, sql in queries():
            result = pd.read_sql_query(sql,con)
            result.to_csv(REPORTS/f"{name}.csv",index=False)
            results[name] = result
    for key,value in kpi.items():
        assert int(results["kpis"].iloc[0][key]) == value, key
    quality = results["quality"].iloc[0]
    assert quality.row_count == quality.unique_line_ids == len(fact)
    assert all(quality[c]==0 for c in ["missing_required","invalid_values","invalid_sign","positive_cancellations"])
    assert int(results["customer_repeat"].iloc[0].repeat_customers) == repeat
    assert int(results["daily"].lines.sum()) == len(fact)
    assert int(results["daily"].net_1e4.sum()) == kpi["net_1e4"]
    # Independent grouped reconciliation of every monthly and country amount.
    for group, name in [("month","monthly"),("country","countries")]:
        sql = results[name].set_index(group).sort_index()
        for col, frame, sign in [("gross_positive_1e4",positive,1),("negative_1e4",negative,-1),("net_1e4",fact,1)]:
            check = (frame.groupby(group).value_1e4.sum()*sign).reindex(sql.index,fill_value=0)
            assert (check.to_numpy()==sql[col].to_numpy()).all(), (group,col)
    audit = json.loads((REPORTS/"data_quality.json").read_text())
    metrics = {**kpi,"repeat_customers":repeat,
        "negative_value_ratio_pct":100*neg/gross,
        "repeat_customer_pct":100*repeat/kpi["known_positive_customers"],
        "unknown_positive_value_pct":100*kpi["unknown_customer_positive_1e4"]/gross,
        "average_positive_invoice_gbp": gross/SCALE/kpi["positive_invoices"],
        "net_with_exact_repeats_gbp":(kpi["net_1e4"]+audit["repeat_net_value_if_included_1e4"])/SCALE,
        "cross_check":"SQL and Pandas KPI, monthly, country and repeat-customer results match exactly"}
    (REPORTS/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
    # Consistent GBP formatting; Dec 2011 is partial and visually marked.
    monthly = results["monthly"]
    fig, ax = plt.subplots(figsize=(10,5))
    ax.bar(monthly.month,monthly.gross_positive_1e4/SCALE/1e6,color="#166B75",label="Positive billed value")
    ax.plot(monthly.month,monthly.net_1e4/SCALE/1e6,color="#DE8B45",marker="o",label="Net line value")
    ax.axvspan(len(monthly)-1.5,len(monthly)-.5,color="#BAC4CB",alpha=.32,label="Partial month")
    ax.set(ylabel="GBP (millions)",title="Monthly billed value and net line value")
    ax.tick_params(axis="x",rotation=45)
    ax.legend(frameon=False)
    ax.grid(axis="y",alpha=.2)
    fig.tight_layout(); fig.savefig(REPORTS/"figures/monthly.png",dpi=160); plt.close(fig)
    c = results["countries"].head(8).sort_values("gross_positive_1e4")
    fig,ax=plt.subplots(figsize=(9,4.6))
    ax.barh(c.country,c.gross_positive_1e4/SCALE/1e6,color="#166B75")
    ax.set(xlabel="Positive billed value (GBP millions)",title="Top 8 customer countries by positive billed value")
    ax.grid(axis="x",alpha=.2)
    fig.tight_layout(); fig.savefig(REPORTS/"figures/countries.png",dpi=160); plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4.6))
    # Log scale shows tail without discarding extreme values.
    values = positive.value_1e4/SCALE
    bins = np.geomspace(values.min(), values.max()*1.00001, 45)
    ax.hist(values,bins=bins,color="#166B75")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set(xlabel="Positive line value (GBP, log scale)",ylabel="Line count (log scale)",title="Positive line value distribution (extremes retained)")
    fig.tight_layout(); fig.savefig(REPORTS/"figures/line_distribution.png",dpi=160); plt.close(fig)
    print(json.dumps(metrics,indent=2))
    print("PASS: SQL/Pandas reconciliation and quality checks.")

if __name__ == "__main__":
    main()
