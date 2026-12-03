#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 17:15:42 2026

@author: linuxlaptop
"""
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")
PNG_DIR = os.path.join(BASE_DIR, "output_png")

# Ensure the /output_png folder exists
os.makedirs(PNG_DIR, exist_ok=True)

TIDY_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_party_tidy.csv")

df = pd.read_csv(TIDY_CSV)
df["report_date"] = pd.to_datetime(df["report_date"])

# Combine 2000's combined 'UNA_OTH' into 'UNA' for a continuous 2000-2026 Unaffiliated series
df["plot_group"] = df["party_code"].replace({"UNA_OTH": "UNA"})

# --- CHART 1: Statewide Party Share Over Time (2000-2026) ---
state_df = (
    df[(df["county"] == "STATEWIDE TOTAL") & (df["plot_group"].isin(["DEM", "REP", "UNA"]))]
    .groupby(["report_date", "plot_group"], as_index=False)["active_share_pct"]
    .sum()
)

pivot_state = state_df.pivot(index="report_date", columns="plot_group", values="active_share_pct")

plt.figure(figsize=(12, 6), dpi=150)
colors = {"DEM": "#1f77b4", "REP": "#d62728", "UNA": "#7f7f7f"}
labels = {"DEM": "Democratic", "REP": "Republican", "UNA": "Unaffiliated (incl. 2000 Decline/Other)"}

for party in ["DEM", "REP", "UNA"]:
    plt.plot(
        pivot_state.index,
        pivot_state[party],
        label=labels[party],
        color=colors[party],
        linewidth=2.2
    )

plt.title("Maryland Active Voter Registration Share by Party (2000–2026)", fontsize=14, fontweight="bold", pad=12)
plt.ylabel("Share of Active Registered Voters (%)", fontsize=11)
plt.xlabel("Year", fontsize=11)
plt.ylim(0, 65)
plt.grid(True, linestyle="--", alpha=0.4)
plt.legend(frameon=True, fontsize=10, loc="upper right")
plt.gca().xaxis.set_major_locator(mdates.YearLocator(2))
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
plt.tight_layout()

chart1_path = os.path.join(PNG_DIR, "md_statewide_party_share_2000_2026.png")
plt.savefig(chart1_path)
plt.show()

# --- CHART 2: Multi-County Small Multiples (6 Major Jurisdictions) ---
target_counties = [
    "MONTGOMERY", "PRINCE GEORGE'S", "BALTIMORE COUNTY",
    "ANNE ARUNDEL", "BALTIMORE CITY", "FREDERICK"
]

fig, axes = plt.subplots(2, 3, figsize=(15, 8), dpi=150, sharex=True, sharey=True)
axes = axes.flatten()

for idx, county in enumerate(target_counties):
    ax = axes[idx]
    c_df = (
        df[(df["county"] == county) & (df["plot_group"].isin(["DEM", "REP", "UNA"]))]
        .groupby(["report_date", "plot_group"], as_index=False)["active_share_pct"]
        .sum()
        .pivot(index="report_date", columns="plot_group", values="active_share_pct")
    )
    for party in ["DEM", "REP", "UNA"]:
        ax.plot(c_df.index, c_df[party], color=colors[party], linewidth=1.8, label=party)

    ax.set_title(county.title(), fontsize=11, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.set_ylim(0, 85)
    ax.xaxis.set_major_locator(mdates.YearLocator(4))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

fig.suptitle("Maryland County-Level Party Share Trends (2000–2026)", fontsize=14, fontweight="bold", y=0.98)
fig.text(0.01, 0.5, "Share of Active Voters (%)", va="center", rotation="vertical", fontsize=11)
handles, leg_labels = axes[0].get_legend_handles_labels()
fig.legend(handles, ["Democratic", "Republican", "Unaffiliated"], loc="upper right", frameon=True)
plt.tight_layout(rect=[0.02, 0, 1, 0.94])

chart2_path = os.path.join(PNG_DIR, "md_county_party_share_grid_2000_2026.png")
plt.savefig(chart2_path)
plt.show()

print(f"Saved Chart 1: {chart1_path}")
print(f"Saved Chart 2: {chart2_path}")
