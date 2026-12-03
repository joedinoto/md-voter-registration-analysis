#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 08:53:16 2026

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
state_df = df[df["county"] == "STATEWIDE TOTAL"].sort_values("report_date").copy()

# Combine 2000's combined 'UNA_OTH' with 'UNA' for consistent active and switching series
state_df["active_UNA_combined"] = state_df["active_UNA"] + state_df["active_UNA_OTH"]
state_df["switches_from_UNA"] = state_df["party_from_UNA"] + state_df["party_from_UNA_OTH"]
state_df["switches_from_DEM"] = state_df["party_from_DEM"]
state_df["switches_from_REP"] = state_df["party_from_REP"]

# Normalize as percentage of total active registered voters (%)
state_df["pct_total_switched"] = (state_df["party_from_TOTAL"] / state_df["active_TOTAL"]) * 100

# Normalize each party's switches as a percentage of THAT party's own active voter pool (%)
state_df["pct_of_UNA_switched"] = (state_df["switches_from_UNA"] / state_df["active_UNA_combined"]) * 100
state_df["pct_of_DEM_switched"] = (state_df["switches_from_DEM"] / state_df["active_DEM"]) * 100
state_df["pct_of_REP_switched"] = (state_df["switches_from_REP"] / state_df["active_REP"]) * 100

# 1. Print Top 15 Highest Party-Switching Months by Percentage of Electorate
top_spikes_pct = state_df.nlargest(15, "pct_total_switched")[
    [
        "report_date",
        "pct_total_switched",
        "party_from_TOTAL",
        "active_TOTAL",
        "pct_of_UNA_switched",
        "pct_of_DEM_switched",
        "pct_of_REP_switched",
    ]
].copy()
top_spikes_pct["report_date"] = top_spikes_pct["report_date"].dt.strftime("%Y-%m")
for col in ["pct_total_switched", "pct_of_UNA_switched", "pct_of_DEM_switched", "pct_of_REP_switched"]:
    top_spikes_pct[col] = top_spikes_pct[col].round(3)

print("=== Top 15 Monthly Party-Switching Spikes (% of Active Voters, 2000–2026) ===")
print(top_spikes_pct.to_string(index=False))

# 2. Plot Normalized Percentage Timeline
primary_dates = [
    ("2000-03-07", "2000 Pres."),
    ("2002-09-10", "2002 Gov."),
    ("2004-03-02", "2004 Pres."),
    ("2006-09-12", "2006 Gov."),
    ("2008-02-12", "2008 Pres."),
    ("2010-09-14", "2010 Gov."),
    ("2012-04-03", "2012 Pres."),
    ("2014-06-24", "2014 Gov."),
    ("2016-04-26", "2016 Pres."),
    ("2018-06-26", "2018 Gov."),
    ("2020-06-02", "2020 Pres."),
    ("2022-07-19", "2022 Gov."),
    ("2024-05-14", "2024 Pres."),
    ("2026-06-23", "2026 Gov."),
]

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 9), dpi=180, sharex=True)

# Top Panel: % of Total Maryland Active Electorate Switching Parties
ax1.plot(
    state_df["report_date"],
    state_df["pct_total_switched"],
    color="#2c3e50",
    linewidth=1.8,
    label="% of All Active Voters Switching"
)
ax1.fill_between(state_df["report_date"], state_df["pct_total_switched"], color="#2c3e50", alpha=0.12)

y1_max = state_df["pct_total_switched"].max() * 1.18
ax1.set_ylim(0, y1_max)

for p_str, p_label in primary_dates:
    p_dt = pd.to_datetime(p_str)
    if state_df["report_date"].min() <= p_dt <= state_df["report_date"].max():
        ax1.axvline(p_dt, color="#e67e22", linestyle=":", linewidth=1.1, alpha=0.8)
        ax1.text(p_dt, y1_max * 0.96, f" {p_label}", rotation=90, va="top", ha="left", fontsize=7.5, color="#b95800")

ax1.set_title("Maryland Monthly Party-Affiliation Switches as % of Active Voters (2000–2026)", fontsize=13, fontweight="bold", pad=10)
ax1.set_ylabel("% of Total Active Voters", fontsize=11)
ax1.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f%%"))
ax1.grid(True, linestyle="--", alpha=0.35)

# Bottom Panel: Within-Group Switching Rate (% of Each Party's Own Active Voters Leaving)
ax2.plot(state_df["report_date"], state_df["pct_of_UNA_switched"], color="#7f7f7f", linewidth=1.8, label="% of Active Unaffiliated (UNA) Leaving")
ax2.plot(state_df["report_date"], state_df["pct_of_DEM_switched"], color="#1f77b4", linewidth=1.6, label="% of Active Democrats (DEM) Leaving")
ax2.plot(state_df["report_date"], state_df["pct_of_REP_switched"], color="#d62728", linewidth=1.6, label="% of Active Republicans (REP) Leaving")

for p_str, _ in primary_dates:
    p_dt = pd.to_datetime(p_str)
    if state_df["report_date"].min() <= p_dt <= state_df["report_date"].max():
        ax2.axvline(p_dt, color="#e67e22", linestyle=":", linewidth=1.1, alpha=0.8)

ax2.set_title("Within-Party Churn Rate: % of Each Party's Own Active Voters Switching Out", fontsize=12, fontweight="bold", pad=8)
ax2.set_ylabel("% of Group's Active Voters", fontsize=11)
ax2.set_xlabel("Year (Vertical Dashed Lines = Primary Election Dates)", fontsize=11)
ax2.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f%%"))
ax2.grid(True, linestyle="--", alpha=0.35)
ax2.legend(loc="upper left", frameon=True, fontsize=9.5)

ax2.xaxis.set_major_locator(mdates.YearLocator(2))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

plt.tight_layout()

out_png = os.path.join(PNG_DIR, "md_primary_party_switching_pct_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved percentage party-switching chart to: {out_png}")
