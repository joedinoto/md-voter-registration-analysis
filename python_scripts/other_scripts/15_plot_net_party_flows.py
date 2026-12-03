#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 08:58:22 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as ticker

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")
PNG_DIR = os.path.join(BASE_DIR, "output_png")
os.makedirs(PNG_DIR, exist_ok=True)

WIDE_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")

df = pd.read_csv(WIDE_CSV)
df["report_date"] = pd.to_datetime(df["report_date"])

# Filter to Statewide Totals sorted chronologically
state_df = df[df["county"] == "STATEWIDE TOTAL"].sort_values("report_date").reset_index(drop=True)

# Combine 2000's combined 'UNA_OTH' into 'UNA' for a continuous 2000-2026 series
state_df["active_UNA_comb"] = state_df["active_UNA"] + state_df["active_UNA_OTH"]
state_df["from_UNA_comb"] = state_df["party_from_UNA"] + state_df["party_from_UNA_OTH"]

# Calculate month-over-month net active voter change (Delta active)
state_df["net_change_UNA"] = state_df["active_UNA_comb"].diff()
state_df["net_change_DEM"] = state_df["active_DEM"].diff()
state_df["net_change_REP"] = state_df["active_REP"].diff()

# Plot outbound switches as negative values (-party_from_*) so outflows and net gains align visually
state_df["outflow_UNA"] = -state_df["from_UNA_comb"]
state_df["outflow_DEM"] = -state_df["party_from_DEM"]
state_df["outflow_REP"] = -state_df["party_from_REP"]

# 1. Print Average Post-Primary Rebound Profile (Months Around Primary Elections)
# Focus on Presidential Primary years where spring primaries occurred in Feb-Jun (2000, 2004, 2008, 2012, 2016, 2020, 2024)
pres_years = state_df[state_df["year"].isin([2000, 2004, 2008, 2012, 2016, 2020, 2024])]
monthly_flows = (
    pres_years.groupby("month")[
        ["net_change_UNA", "from_UNA_comb", "net_change_DEM", "party_from_DEM", "net_change_REP", "party_from_REP"]
    ]
    .mean()
    .round(0)
    .astype(int)
)
print("=== Average Monthly Net Change vs. Outbound Switches (Presidential Election Years) ===")
print(monthly_flows.to_string())

# 2. Plot 3-Panel Stacked Time Series (UNA, DEM, REP)
primary_dates = [
    ("2000-03-07", "2000 Prim."),
    ("2002-09-10", "2002 Prim."),
    ("2004-03-02", "2004 Prim."),
    ("2006-09-12", "2006 Prim."),
    ("2008-02-12", "2008 Prim."),
    ("2010-09-14", "2010 Prim."),
    ("2012-04-03", "2012 Prim."),
    ("2014-06-24", "2014 Prim."),
    ("2016-04-26", "2016 Prim."),
    ("2018-06-26", "2018 Prim."),
    ("2020-06-02", "2020 Prim."),
    ("2022-07-19", "2022 Prim."),
    ("2024-05-14", "2024 Prim."),
    ("2026-06-23", "2026 Prim."),
]

panels = [
    ("Unaffiliated (UNA)", "net_change_UNA", "outflow_UNA", "#5d6d7e", "#aab7b8"),
    ("Democratic (DEM)", "net_change_DEM", "outflow_DEM", "#1f77b4", "#85c1e9"),
    ("Republican (REP)", "net_change_REP", "outflow_REP", "#d62728", "#f1948a"),
]

fig, axes = plt.subplots(3, 1, figsize=(16, 12), dpi=180, sharex=True)

for idx, (title_lbl, net_col, out_col, main_color, fill_color) in enumerate(panels):
    ax = axes[idx]
    
    # Plot net monthly headcount change as solid line
    ax.plot(
        state_df["report_date"],
        state_df[net_col],
        color=main_color,
        linewidth=1.6,
        label=f"Net Monthly Change in Active {title_lbl.split()[0]} (Δ Active)"
    )
    
    # Plot outbound party switches below the zero line as shaded area
    ax.fill_between(
        state_df["report_date"],
        0,
        state_df[out_col],
        color=fill_color,
        alpha=0.55,
        label=f"Outbound Party Switches (-Party From {title_lbl.split()[0]})"
    )
    
    ax.axhline(0, color="black", linewidth=0.8, alpha=0.7)
    ax.set_title(f"{title_lbl}: Net Monthly Active Voter Change vs. Outbound Party Switches", fontsize=11.5, fontweight="bold", pad=6)
    ax.set_ylabel("Voters / Month", fontsize=10)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x):,}"))
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="upper left", frameon=True, fontsize=9)
    
    # Add primary election vertical markers
    y_min, y_max = ax.get_ylim()
    for p_str, p_label in primary_dates:
        p_dt = pd.to_datetime(p_str)
        if state_df["report_date"].min() <= p_dt <= state_df["report_date"].max():
            ax.axvline(p_dt, color="#e67e22", linestyle=":", linewidth=1.0, alpha=0.85)
            if idx == 0:
                ax.text(p_dt, y_max * 0.95, f" {p_label}", rotation=90, va="top", ha="left", fontsize=7, color="#b95800")

axes[-1].set_xlabel("Year (Vertical Orange Dotted Lines = Maryland Primary Elections)", fontsize=11)
axes[-1].xaxis.set_major_locator(mdates.YearLocator(2))
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

fig.suptitle(
    "Maryland Monthly Party Registration Flows: Net Active Gains/Losses vs. Outbound Switches (2000–2026)",
    fontsize=14,
    fontweight="bold",
    y=0.985
)

plt.tight_layout(rect=[0.01, 0.01, 0.995, 0.96])

out_png = os.path.join(PNG_DIR, "md_net_party_flows_una_dem_rep_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved 3-panel net party flows chart to: {out_png}")
