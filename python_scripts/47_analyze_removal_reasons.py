#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:19:34 2026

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

# 1. Load Removal Transactions (excluding TOTAL summary rows)
df = pd.read_csv(TX_CSV)
rem = df[(df["transaction_type"] == "REMOVAL") & (df["category_std"] != "TOTAL")].copy()

REMOVAL_GROUPS = {
    "MAIL_VERIFICATION": "NVRA / Confirmation Mail",
    "CONFIRMATION_MAIL": "NVRA / Confirmation Mail",
    "COUNTY_TRANSFER_OUT": "County-to-County Transfer",
    "COUNTY_TRANSFER_OR_MOVED": "County-to-County Transfer",
    "MOVED_OUT_OF_STATE": "Moved Out of State",
    "DEATH_NOTICE": "Death Notice",
    "VOTER_REQUEST": "Voter Request",
    "DUPLICATE": "Duplicate Record",
    "CRIMINAL_CONVICTION": "Criminal Conviction",
}

rem["reason_group"] = rem["category_std"].map(REMOVAL_GROUPS).fillna("Other (Board Action, ERIC, Incompetency)")
rem["UNA_comb"] = rem["UNA"] + rem["UNA_OTH"]
rem["MINOR_comb"] = rem["TOTAL"] - (rem["DEM"] + rem["REP"] + rem["UNA_comb"])

# 2. Cumulative 26-Year Summary & Partisan Breakdown by Removal Reason
agg = (
    rem.groupby("reason_group")[["DEM", "REP", "UNA_comb", "MINOR_comb", "TOTAL"]]
    .sum()
    .sort_values("TOTAL", ascending=False)
)

summary = pd.DataFrame(index=agg.index)
summary["Total_Removals"] = agg["TOTAL"]
summary["Share_of_Removals"] = (agg["TOTAL"] / agg["TOTAL"].sum()) * 100.0
summary["DEM_%"] = (agg["DEM"] / agg["TOTAL"]) * 100.0
summary["REP_%"] = (agg["REP"] / agg["TOTAL"]) * 100.0
summary["UNA_%"] = (agg["UNA_comb"] / agg["TOTAL"]) * 100.0
summary["Minor_%"] = (agg["MINOR_comb"] / agg["TOTAL"]) * 100.0
summary["DEM_minus_REP_pp"] = summary["DEM_%"] - summary["REP_%"]

disp = summary.copy()
disp["Total_Removals"] = disp["Total_Removals"].map(lambda x: f"{int(x):,}")
for c in ["Share_of_Removals", "DEM_%", "REP_%", "UNA_%", "Minor_%"]:
    disp[c] = disp[c].map(lambda x: f"{x:.1f}%")
disp["DEM_minus_REP_pp"] = disp["DEM_minus_REP_pp"].map(lambda x: f"{x:+.1f} pp")

print("=== Cumulative Maryland Voter-Roll Removals by Reason & Party (Jan 2000 – Nov 2026) ===")
print(disp.to_string())

# 3. Odd-Year vs. Even-Year Removal Cycle Comparison (Post-Election List Maintenance)
rem["cycle_type"] = rem["year"].map(lambda y: "Odd Years (Post-Election Maintenance)" if y % 2 == 1 else "Even Years (Election Years)")
cycle_piv = (
    rem.pivot_table(
        index="cycle_type",
        columns="reason_group",
        values="TOTAL",
        aggfunc="sum",
        fill_value=0,
    )
)
# Normalize by number of years in each cycle type
n_odd = rem[rem["year"] % 2 == 1]["year"].nunique()
n_even = rem[rem["year"] % 2 == 0]["year"].nunique()
cycle_avg = cycle_piv.copy().astype(float)
cycle_avg.loc["Odd Years (Post-Election Maintenance)"] /= n_odd
cycle_avg.loc["Even Years (Election Years)"] /= n_even
cycle_avg["Annual_Avg_Total"] = cycle_avg.sum(axis=1)

print(f"\n=== Average Annual Removals: Odd Years ({n_odd} yrs) vs. Even Years ({n_even} yrs) ===")
print(cycle_avg.round(0).astype(int).to_string())

# 4. Build 2-Panel Visualization
monthly = (
    rem.pivot_table(
        index="report_date",
        columns="reason_group",
        values="TOTAL",
        aggfunc="sum",
        fill_value=0,
    )
    .sort_index()
)
monthly.index = pd.to_datetime(monthly.index)

ordered_reasons = [
    c for c in [
        "NVRA / Confirmation Mail",
        "County-to-County Transfer",
        "Death Notice",
        "Moved Out of State",
        "Voter Request",
        "Duplicate Record",
        "Criminal Conviction",
        "Other (Board Action, ERIC, Incompetency)",
    ]
    if c in monthly.columns
]

roll_12 = monthly[ordered_reasons].rolling(12).sum().dropna()

REASON_COLORS = [
    "#e74c3c",  # NVRA / Confirmation Mail (Red)
    "#3498db",  # County-to-County Transfer (Blue)
    "#34495e",  # Death Notice (Dark Slate)
    "#e67e22",  # Moved Out of State (Orange)
    "#9b59b6",  # Voter Request (Purple)
    "#1abc9c",  # Duplicate Record (Teal)
    "#95a5a6",  # Criminal Conviction (Gray)
    "#bdc3c7",  # Other (Light Gray)
]

fig, axes = plt.subplots(2, 1, figsize=(16, 12.5), dpi=180)

# --- Panel A: 12-Month Rolling Removal Volume by Reason (2000–2026) ---
ax1 = axes[0]
ax1.stackplot(roll_12.index, [roll_12[c] for c in ordered_reasons], labels=ordered_reasons, colors=REASON_COLORS, alpha=0.88)
ax1.set_title("A. 12-Month Rolling Voter-Roll Removal Volume by Reason (2000–2026)", fontsize=12.5, fontweight="bold", pad=8)
ax1.set_ylabel("Removals (12-Mo Rolling Sum)", fontsize=10.5)
ax1.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x):,}"))
ax1.xaxis.set_major_locator(mdates.YearLocator(2))
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax1.grid(True, linestyle="--", alpha=0.35)
ax1.legend(loc="upper left", ncol=2, frameon=True, fontsize=9)

# --- Panel B: 100% Horizontal Stacked Bar Chart of Partisan Share by Removal Reason ---
ax2 = axes[1]
bar_df = summary.loc[ordered_reasons].iloc[::-1]  # Reverse so largest is on top
y_pos = range(len(bar_df))

p_dem = bar_df["DEM_%"].values
p_rep = bar_df["REP_%"].values
p_una = bar_df["UNA_%"].values
p_min = bar_df["Minor_%"].values

ax2.barh(y_pos, p_dem, color="#1f77b4", height=0.62, label="Democratic (DEM)")
ax2.barh(y_pos, p_rep, left=p_dem, color="#d62728", height=0.62, label="Republican (REP)")
ax2.barh(y_pos, p_una, left=p_dem + p_rep, color="#7f8c8d", height=0.62, label="Unaffiliated (UNA)")
ax2.barh(y_pos, p_min, left=p_dem + p_rep + p_una, color="#f1c40f", height=0.62, label="Minor Parties")

for i, (d_v, r_v, u_v) in enumerate(zip(p_dem, p_rep, p_una)):
    if d_v >= 6:
        ax2.text(d_v / 2, i, f"{d_v:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.8)
    if r_v >= 6:
        ax2.text(d_v + r_v / 2, i, f"{r_v:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.8)
    if u_v >= 6:
        ax2.text(d_v + r_v + u_v / 2, i, f"{u_v:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=8.8)

ax2.set_yticks(list(y_pos))
ax2.set_yticklabels([f"{idx} ({int(summary.loc[idx, 'Total_Removals']):,})" for idx in bar_df.index], fontsize=9.2, fontweight="bold")
ax2.set_xlim(0, 100)
ax2.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x)}%"))
ax2.set_xlabel("Share of Removals (%)", fontsize=10.5)
ax2.set_title("B. Partisan Composition by Removal Reason (Cumulative 2000–2026)", fontsize=12.5, fontweight="bold", pad=8)
ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=4, frameon=True, fontsize=9.5)
ax2.grid(axis="x", linestyle="--", alpha=0.35)

fig.suptitle(
    "Maryland Voter-Roll Removals: Volume Cycles & Partisan Composition Across 322 Monthly Reports (2000–2026)",
    fontsize=14.0,
    fontweight="bold",
    y=0.985,
)

plt.tight_layout(rect=[0.01, 0.01, 0.995, 0.96])
out_png = os.path.join(PNG_DIR, "md_removal_reasons_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved removal reasons chart to: {out_png}")
