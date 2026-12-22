"""Render a recruiter-readable executive summary from verified aggregate reports.

No new metrics are inferred from the figures. Run after src/analyze.py.
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
SCALE = 10_000
NAVY, TEAL, ORANGE, MUTED = "#17334a", "#157d82", "#c27d42", "#536778"

def main():
    metrics = json.loads((REPORTS / "metrics.json").read_text())
    quality = json.loads((REPORTS / "data_quality.json").read_text())
    monthly = pd.read_csv(REPORTS / "monthly.csv", dtype={"month":str})
    countries = pd.read_csv(REPORTS / "countries.csv")
    assert monthly["net_1e4"].sum() == metrics["net_1e4"]
    assert countries["gross_positive_1e4"].sum() == metrics["gross_positive_1e4"]
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"text.color":NAVY,
                         "axes.labelcolor":MUTED,"xtick.color":MUTED,"ytick.color":MUTED})
    fig = plt.figure(figsize=(14,8.3), facecolor="#f2f5f7")
    fig.text(.055,.945,"ONLINE RETAIL  /  SALES & CUSTOMER ANALYTICS",fontsize=23,weight="bold")
    fig.text(.055,.907,"UK online retailer  •  Dec 2010–Dec 2011  •  GBP  •  Historical UCI invoice data",fontsize=12,color=MUTED)
    cards=[
        ("Positive billed value",f'£{metrics["gross_positive_1e4"]/SCALE/1e6:.2f}M'),
        ("Net line value",f'£{metrics["net_1e4"]/SCALE/1e6:.2f}M'),
        ("Negative-value ratio",f'{metrics["negative_value_ratio_pct"]:.2f}%'),
        ("Repeat rate (known IDs)",f'{metrics["repeat_customer_pct"]:.2f}%'),
    ]
    for i,(label,value) in enumerate(cards):
        ax=fig.add_axes([.055+i*.228,.74,.211,.125]); ax.set_facecolor("white")
        ax.set_xticks([]); ax.set_yticks([])
        for spine in ax.spines.values(): spine.set_visible(False)
        ax.text(.07,.68,label,transform=ax.transAxes,color=MUTED,fontsize=10.5)
        ax.text(.07,.23,value,transform=ax.transAxes,weight="bold",fontsize=26,color=NAVY)
    ax=fig.add_axes([.067,.33,.55,.345],facecolor="white")
    x=range(len(monthly))
    ax.bar(x,monthly.gross_positive_1e4/SCALE/1e6,color=TEAL,width=.68,label="Positive billed value")
    ax.plot(x,monthly.net_1e4/SCALE/1e6,color=ORANGE,marker="o",ms=4,lw=2,label="Net line value")
    ax.axvspan(len(monthly)-1.5,len(monthly)-.5,color="#aebbc3",alpha=.24)
    ax.set_xticks(list(x),monthly.month.str[2:],rotation=45,ha="right",fontsize=9)
    ax.set_ylabel("GBP (millions)",fontsize=10)
    ax.set_title("Monthly billed and net value",loc="left",weight="bold",pad=11,fontsize=14)
    ax.grid(axis="y",alpha=.15); ax.set_axisbelow(True)
    ax.legend(frameon=False,fontsize=9,loc="upper left")
    ax.text(len(monthly)-1,1.58,"Partial",ha="center",fontsize=9,color=MUTED)
    ax.set_ylim(0,1.73)
    for loc in ["top","right","left"]: ax.spines[loc].set_visible(False)
    ax.spines["bottom"].set_color("#c4cdd3")
    ax=fig.add_axes([.742,.33,.212,.345],facecolor="white")
    top=countries.head(6).sort_values("gross_positive_1e4")
    values=top.gross_positive_1e4/SCALE/1e6
    ax.barh(top.country,values,color=[TEAL if c=="United Kingdom" else "#91b9bc" for c in top.country])
    ax.set_title("Top 6 customer countries",loc="left",weight="bold",pad=11,fontsize=13)
    ax.set_xlabel("Positive billed value (GBP millions)",fontsize=9)
    ax.set_xlim(0,max(values)*1.19)
    for i,v in enumerate(values): ax.text(v+.13,i,f"£{v:.2f}M",va="center",fontsize=9)
    ax.grid(axis="x",alpha=.15); ax.set_axisbelow(True)
    for loc in ["top","right","left"]: ax.spines[loc].set_visible(False)
    ax.spines["bottom"].set_color("#c4cdd3")
    fig.text(.055,.235,"Operational questions raised by the data",fontsize=15,weight="bold")
    uk=countries.loc[countries.country=="United Kingdom","gross_positive_1e4"].sum()
    unknown=metrics["unknown_positive_value_pct"]
    nov=int(monthly.loc[monthly.month=="2011-11","gross_positive_1e4"].iloc[0])
    oct_=int(monthly.loc[monthly.month=="2011-10","gross_positive_1e4"].iloc[0])
    fig.text(.055,.182,f'{(nov/oct_-1)*100:.2f}% November growth',fontsize=13,weight="bold",color=TEAL)
    fig.text(.055,.145,"Review capacity ahead of comparable peaks.",fontsize=10.5,color=MUTED)
    fig.text(.365,.182,f'{uk/metrics["gross_positive_1e4"]*100:.2f}% UK concentration',fontsize=13,weight="bold",color=TEAL)
    fig.text(.365,.145,"Assess country exposure with cost data.",fontsize=10.5,color=MUTED)
    fig.text(.678,.182,f'{unknown:.2f}% value with unknown ID',fontsize=13,weight="bold",color=TEAL)
    fig.text(.678,.145,"Investigate customer identifier coverage.",fontsize=10.5,color=MUTED)
    fig.text(.055,.072,f'QUALITY CHECK  •  {quality["raw_rows"]:,} raw rows → {quality["included_rows"]:,} included  •  SQL/Pandas reconciled  •  Dec 2011 partial (1–9 Dec)',fontsize=10,color=MUTED)
    fig.text(.055,.037,"Source: UCI Online Retail (Chen, 2015; CC BY 4.0). Net line value is not profit; negative-value ratio is not a return-order rate.",fontsize=9,color=MUTED)
    out=REPORTS/"figures"/"executive_dashboard.png"
    out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=160,facecolor=fig.get_facecolor(),bbox_inches=None)
    plt.close(fig)
    print(f"Dashboard written: {out}")

if __name__=="__main__":
    main()
