#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 08:49:11 2026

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

# Combine 2000's combined 'UNA_OTH' with 'UNA' for a consistent Unaffiliated series
state_df["switches_from_UNA"] = state_df["party_from_UNA"] + state_df["party_from_UNA_OTH"]
state_df["switches_from_DEM"] = state_df["party_from_DEM"]
state_df["switches_from_REP"] = state_df["party_from_REP"]
state_df["switches_from_OTHER"] = (
    state_df["party_from_TOTAL"]
    - (state_df["switches_from_UNA"] + state_df["switches_from_DEM"] + state_df["switches_from_REP"])
)

# 1. Print Top 15 Highest Party-Switching Months in Maryland History
top_spikes = state_df.nlargest(15, "party_from_TOTAL")[
    ["report_date", "party_from_TOTAL", "switches_from_UNA", "switches_from_DEM", "switches_from_REP"]
].copy()
top_spikes["report_date"] = top_spikes["report_date"].dt.strftime("%Y-%m")

print("=== Top 15 Highest Monthly Party-Switching Spikes (2000–2026) ===")
print(top_spikes.to_string(index=False))

# 2. Compare Primary Election Years (Even Years) vs. Off-Years (Odd Years)
state_df["is_election_year"] = state_df["year"] % 2 == 0
avg_comparison = (
    state_df.groupby("is_election_year")[["party_from_TOTAL", "switches_from_UNA", "switches_from_DEM", "switches_from_REP"]]
    .mean()
    .round(0)
    .astype(int)
)
avg_comparison.index = ["Odd Years (Non-Primary)", "Even Years (Primary/General)"]
print("\n=== Average Monthly Party Switches: Primary Years vs. Off-Years ===")
print(avg_comparison.to_string())

# 3. Plot 26-Year Monthly Party-Switching Timeline with Primary Election Markers
# Historical Maryland Primary Election dates (2000–2026)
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

# Top Panel: Total Monthly Party Switches
ax1.plot(state_df["report_date"], state_df["party_from_TOTAL"], color="#2c3e50", linewidth=1.8, label="Total Party Switches")
ax1.fill_between(state_df["report_date"], state_df["party_from_TOTAL"], color="#2c3e50", alpha=0.12)

for p_str, p_label in primary_dates:
    p_dt = pd.to_datetime(p_str)
    if state_df["report_date"].min() <= p_dt <= state_df["report_date"].max():
        ax1.axvline(p_dt, color="#e67e22", linestyle=":", linewidth=1.1, alpha=0.8)
        ax1.text(p_dt, ax1.get_ylim()[1] * 0.92, f" {p_label}", rotation=90, va="top", ha="left", fontsize=7.5, color="#b95800")

ax1.set_title("Maryland Monthly Party-Affiliation Switches Ahead of Primary Elections (2000–2026)", fontsize=13, fontweight="bold", pad=10)
ax1.set_ylabel("Monthly Party Switches", fontsize=11)
ax1.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x):,}"))
ax1.grid(True, linestyle="--", alpha=0.35)

# Bottom Panel: Breakdown by Prior Party ('Party From': UNA vs DEM vs REP)
ax2.plot(state_df["report_date"], state_df["switches_from_UNA"], color="#7f7f7f", linewidth=1.8, label="From Unaffiliated (UNA)")
ax2.plot(state_df["report_date"], state_df["switches_from_DEM"], color="#1f77b4", linewidth=1.6, label="From Democratic (DEM)")
ax2.plot(state_df["report_date"], state_df["switches_from_REP"], color="#d62728", linewidth=1.6, label="From Republican (REP)")

for p_str, _ in primary_dates:
    p_dt = pd.to_datetime(p_str)
    if state_df["report_date"].min() <= p_dt <= state_df["report_date"].max():
        ax2.axvline(p_dt, color="#e67e22", linestyle=":", linewidth=1.1, alpha=0.8)

ax2.set_title("Breakdown by Former Party Affiliation ('Party Affiliation From')", fontsize=12, fontweight="bold", pad=8)
ax2.set_ylabel("Monthly Switches by Prior Party", fontsize=11)
ax2.set_xlabel("Year (Vertical Dashed Lines = Primary Election Dates)", fontsize=11)
ax2.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x):,}"))
ax2.grid(True, linestyle="--", alpha=0.35)
ax2.legend(loc="upper left", frameon=True, fontsize=9.5)

ax2.xaxis.set_major_locator(mdates.YearLocator(2))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

plt.tight_layout()

out_png = os.path.join(PNG_DIR, "md_primary_party_switching_spikes_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved party-switching chart to: {out_png}")
