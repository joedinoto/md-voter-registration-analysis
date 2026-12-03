#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:08:57 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as ticker

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
TX_CSV = os.path.join(BASE_DIR, "output_csv", "md_statewide_monthly_transactions.csv")
PNG_DIR = os.path.join(BASE_DIR, "output_png")
os.makedirs(PNG_DIR, exist_ok=True)

# 1. Load New Registration Transactions (excluding TOTAL rows)
df = pd.read_csv(TX_CSV)
new_reg = df[(df["transaction_type"] == "NEW_REGISTRATION") & (df["category_std"] != "TOTAL")].copy()

# Map standardized categories into clean analytical channels
CHANNEL_GROUPS = {
    "MVA": "MVA (Motor Vehicle Admin.)",
    "ONLINE_REGISTRATION": "Online Registration",
    "BY_MAIL": "By Mail (Paper & NVRA)",
    "NVRA_BY_MAIL": "By Mail (Paper & NVRA)",
    "SAME_DAY_REGISTRATION": "Same-Day Registration",
    "ERIC_REPORT": "ERIC Report",
    "FROM_ANOTHER_BOARD": "County-to-County Transfer",
}

new_reg["channel"] = new_reg["category_std"].map(CHANNEL_GROUPS).fillna("Other (Agencies, Drives, In-Person)")

# 2. Pivot to Monthly Time Series by Channel
monthly = (
    new_reg.pivot_table(
        index="report_date",
        columns="channel",
        values="TOTAL",
        aggfunc="sum",
        fill_value=0,
    )
    .sort_index()
)

ordered_cols = [
    "MVA (Motor Vehicle Admin.)",
    "Online Registration",
    "By Mail (Paper & NVRA)",
    "County-to-County Transfer",
    "Same-Day Registration",
    "ERIC Report",
    "Other (Agencies, Drives, In-Person)",
]
for c in ordered_cols:
    if c not in monthly.columns:
        monthly[c] = 0
monthly = monthly[ordered_cols]

# 3. Print Cumulative 26-Year Channel Breakdown & Presidential Cycle Comparison
cum_totals = monthly.sum().sort_values(ascending=False)
cum_df = pd.DataFrame({
    "Channel": cum_totals.index,
    "Total_Registrations_2000_2026": cum_totals.values,
    "Share_of_All_26_Yrs": (cum_totals.values / cum_totals.sum() * 100.0),
})
cum_df["Total_Registrations_2000_2026"] = cum_df["Total_Registrations_2000_2026"].map(lambda x: f"{int(x):,}")
cum_df["Share_of_All_26_Yrs"] = cum_df["Share_of_All_26_Yrs"].map(lambda x: f"{x:.1f}%")

print("=== Cumulative Maryland New Registrations by Channel (Jan 2000 – Nov 2026) ===")
print(cum_df.to_string(index=False))

# Annual percentage share across Presidential Election Years
monthly_dt = monthly.copy()
monthly_dt.index = pd.to_datetime(monthly_dt.index)
annual = monthly_dt.resample("YE").sum()
annual["Year"] = annual.index.year

pres_years = annual[annual["Year"].isin([2000, 2004, 2008, 2012, 2016, 2020, 2024])].set_index("Year")
pres_pct = pres_pct_raw = pres_years[ordered_cols].div(pres_years[ordered_cols].sum(axis=1), axis=0) * 100.0

print("\n=== Presidential Election Years: Channel Share (%) of New Registrations ===")
print(pres_pct.round(1).to_string())

# 4. Build 2-Panel Visualization (12-Month Rolling Volume & 12-Month Rolling Share %)
roll_12 = monthly_dt[ordered_cols].rolling(12).sum().dropna()
roll_12_pct = roll_12.div(roll_12.sum(axis=1), axis=0) * 100.0

COLORS = [
    "#1f77b4",  # MVA (Blue)
    "#17becf",  # Online Registration (Teal)
    "#ff7f0e",  # By Mail (Orange)
    "#9467bd",  # County-to-County Transfer (Purple)
    "#2ca02c",  # Same-Day Registration (Green)
    "#e377c2",  # ERIC Report (Pink)
    "#7f7f7f",  # Other (Gray)
]

fig, axes = plt.subplots(2, 1, figsize=(16, 11.5), dpi=180, sharex=True)

# Panel A: 12-Month Rolling Registration Volume by Channel
ax1 = axes[0]
ax1.stackplot(roll_12.index, [roll_12[c] for c in ordered_cols], labels=ordered_cols, colors=COLORS, alpha=0.88)
ax1.set_title("A. 12-Month Rolling New Registration Volume by Channel (2000–2026)", fontsize=12.5, fontweight="bold", pad=8)
ax1.set_ylabel("New Registrations (12-Mo Rolling)", fontsize=10.5)
ax1.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x):,}"))
ax1.grid(True, linestyle="--", alpha=0.35)
ax1.legend(loc="upper left", ncol=2, frameon=True, fontsize=9)

# Panel B: 12-Month Rolling Share (%) by Channel
ax2 = axes[1]
ax2.stackplot(roll_12_pct.index, [roll_12_pct[c] for c in ordered_cols], labels=ordered_cols, colors=COLORS, alpha=0.88)
ax2.set_title("B. 12-Month Rolling Share (%) of New Registrations by Channel (2000–2026)", fontsize=12.5, fontweight="bold", pad=8)
ax2.set_ylabel("Share of New Registrations (%)", fontsize=10.5)
ax2.set_ylim(0, 100)
ax2.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x)}%"))
ax2.grid(True, linestyle="--", alpha=0.35)

# Annotate key structural milestones on Panel B
milestones = [
    ("2012-07-01", "Online Portal\nLaunches (2012)", 82),
    ("2016-04-26", "Same-Day Reg.\nBegins (2016)", 65),
    ("2019-07-01", "Automatic MVA\nReg. (2019)", 45),
]
for dt_str, label_txt, y_pos in milestones:
    dt = pd.to_datetime(dt_str)
    ax2.axvline(dt, color="black", linestyle=":", linewidth=1.1, alpha=0.8)
    ax2.annotate(
        label_txt,
        xy=(dt, y_pos),
        xytext=(10, 0),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color="#111111",
        bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#333333", alpha=0.9, lw=0.7),
    )

axes[-1].set_xlabel("Year", fontsize=11)
axes[-1].xaxis.set_major_locator(mdates.YearLocator(2))
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

fig.suptitle(
    "How Marylanders Register to Vote: Channel Evolution Across 322 Monthly Reports (2000–2026)",
    fontsize=14.0,
    fontweight="bold",
    y=0.985,
)

plt.tight_layout(rect=[0.01, 0.01, 0.995, 0.965])
out_png = os.path.join(PNG_DIR, "md_registration_channels_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved channel evolution chart to: {out_png}")
