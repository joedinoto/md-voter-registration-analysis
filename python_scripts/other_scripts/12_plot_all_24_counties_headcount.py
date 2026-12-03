#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 08:45:16 2026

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

# All 24 Maryland jurisdictions in alphabetical order
all_counties = sorted(c for c in df["county"].unique() if c != "STATEWIDE TOTAL")
assert len(all_counties) == 24, f"Expected 24 counties, found {len(all_counties)}"

# Create a 4x6 grid with independent y-axes so both large and small counties show clear growth curves
fig, axes = plt.subplots(4, 6, figsize=(21, 13), dpi=180, sharex=True, sharey=False)
axes = axes.flatten()

for idx, county in enumerate(all_counties):
    ax = axes[idx]
    c_sub = df[df["county"] == county].sort_values("report_date")
    
    # Calculate 2000-to-2026 percentage change for the subplot title
    start_val = c_sub["active_TOTAL"].iloc[0]
    end_val = c_sub["active_TOTAL"].iloc[-1]
    pct_growth = ((end_val - start_val) / start_val) * 100
    sign = "+" if pct_growth >= 0 else ""
    
    ax.plot(c_sub["report_date"], c_sub["active_TOTAL"], color="#2b5c8f", linewidth=1.8)
    ax.fill_between(c_sub["report_date"], c_sub["active_TOTAL"], color="#2b5c8f", alpha=0.12)
    
    title_str = county.title().replace("'S", "'s")
    ax.set_title(f"{title_str} ({sign}{pct_growth:.1f}%)", fontsize=10, fontweight="bold", pad=4)
    ax.grid(True, linestyle="--", alpha=0.35)
    
    # Format y-axis with 'k' suffix (e.g., 45k, 600k) for clean readability
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x/1000):,}k"))
    ax.yaxis.set_major_locator(ticker.MaxNLocator(4))
    
    ax.xaxis.set_major_locator(mdates.YearLocator(6))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("'%y"))
    ax.tick_params(axis="both", labelsize=8)

fig.suptitle(
    "Maryland Total Active Registered Voter Headcount — All 24 Jurisdictions (2000–2026)",
    fontsize=15,
    fontweight="bold",
    y=0.98
)
fig.text(0.008, 0.5, "Active Registered Voters", va="center", rotation="vertical", fontsize=12)

plt.tight_layout(rect=[0.018, 0.01, 0.995, 0.955])

out_png = os.path.join(PNG_DIR, "md_all_24_counties_headcount_growth_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"Saved 24-county headcount growth chart to: {out_png}")
