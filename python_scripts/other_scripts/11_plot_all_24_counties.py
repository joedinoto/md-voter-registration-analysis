#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 08:43:04 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")
PNG_DIR = os.path.join(BASE_DIR, "output_png")
os.makedirs(PNG_DIR, exist_ok=True)

TIDY_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_party_tidy.csv")

df = pd.read_csv(TIDY_CSV)
df["report_date"] = pd.to_datetime(df["report_date"])
df["plot_group"] = df["party_code"].replace({"UNA_OTH": "UNA"})

# All 24 Maryland jurisdictions in alphabetical order (excluding STATEWIDE TOTAL)
all_counties = sorted(c for c in df["county"].unique() if c != "STATEWIDE TOTAL")
assert len(all_counties) == 24, f"Expected 24 counties, found {len(all_counties)}"

# Pre-aggregate party share series for fast plotting
plot_df = (
    df[(df["county"].isin(all_counties)) & (df["plot_group"].isin(["DEM", "REP", "UNA"]))]
    .groupby(["county", "report_date", "plot_group"], as_index=False)["active_share_pct"]
    .sum()
)

colors = {"DEM": "#1f77b4", "REP": "#d62728", "UNA": "#7f7f7f"}

# Create a 4x6 grid for all 24 jurisdictions
fig, axes = plt.subplots(4, 6, figsize=(20, 12), dpi=180, sharex=True, sharey=True)
axes = axes.flatten()

for idx, county in enumerate(all_counties):
    ax = axes[idx]
    c_sub = plot_df[plot_df["county"] == county].pivot(
        index="report_date", columns="plot_group", values="active_share_pct"
    )
    
    for party in ["DEM", "REP", "UNA"]:
        ax.plot(c_sub.index, c_sub[party], color=colors[party], linewidth=1.5, label=party)
    
    # Format title cleanly (preserving St. Mary's, Prince George's, Queen Anne's)
    title_str = county.title().replace("'S", "'s")
    ax.set_title(title_str, fontsize=10, fontweight="bold", pad=4)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.set_ylim(0, 85)
    ax.xaxis.set_major_locator(mdates.YearLocator(6))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("'%y"))
    ax.tick_params(axis="both", labelsize=8)

fig.suptitle(
    "Maryland Active Voter Registration Share by Party — All 24 Jurisdictions (2000–2026)",
    fontsize=15,
    fontweight="bold",
    y=0.98
)
fig.text(0.008, 0.5, "Share of Active Registered Voters (%)", va="center", rotation="vertical", fontsize=12)

handles, _ = axes[0].get_legend_handles_labels()
fig.legend(
    handles,
    ["Democratic", "Republican", "Unaffiliated (incl. 2000 Decline/Other)"],
    loc="upper right",
    bbox_to_anchor=(0.985, 0.965),
    ncol=3,
    frameon=True,
    fontsize=10
)

plt.tight_layout(rect=[0.018, 0.01, 0.995, 0.935])

out_png = os.path.join(PNG_DIR, "md_all_24_counties_party_share_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"Saved 24-county grid chart to: {out_png}")
