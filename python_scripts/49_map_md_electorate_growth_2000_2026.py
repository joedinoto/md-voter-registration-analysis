#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:26:38 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.ticker as ticker

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
REG_CSV = os.path.join(BASE_DIR, "output_csv", "md_county_monthly_registration.csv")
PARQUET_PATH = os.path.join(BASE_DIR, "shapefiles", "md_counties_2025.parquet")
PNG_DIR = os.path.join(BASE_DIR, "output_png")
os.makedirs(PNG_DIR, exist_ok=True)

# 1. Load County Registration Snapshots (Jan 2000 vs. Nov 2026)
df = pd.read_csv(REG_CSV)
counties = df[df["county"] != "STATEWIDE TOTAL"].copy()

jan_2000 = (
    counties[counties["report_date"] == "2000-01-01"]
    .set_index("county")[["active_TOTAL", "active_DEM", "active_REP", "active_UNA", "active_UNA_OTH"]]
    .rename(columns={
        "active_TOTAL": "tot_2000",
        "active_DEM": "dem_2000",
        "active_REP": "rep_2000",
        "active_UNA": "una_2000",
        "active_UNA_OTH": "una_oth_2000",
    })
)

nov_2026 = (
    counties[counties["report_date"] == "2026-11-01"]
    .set_index("county")[["active_TOTAL", "active_DEM", "active_REP", "active_UNA"]]
    .rename(columns={
        "active_TOTAL": "tot_2026",
        "active_DEM": "dem_2026",
        "active_REP": "rep_2026",
        "active_UNA": "una_2026",
    })
)

summary = jan_2000.join(nov_2026, how="inner")
summary["net_gain"] = summary["tot_2026"] - summary["tot_2000"]
summary["pct_growth"] = (summary["net_gain"] / summary["tot_2000"]) * 100.0
state_net_gain = summary["net_gain"].sum()
summary["share_of_state_growth"] = (summary["net_gain"] / state_net_gain) * 100.0

summary = summary.reset_index().sort_values("pct_growth", ascending=False).reset_index(drop=True)

# Print Ranked 24-Jurisdiction Growth Table
print(f"=== Maryland Active Electorate Growth by Jurisdiction (Jan 2000 – Nov 2026 | Total Statewide Gain: {int(state_net_gain):+d}) ===")
disp = summary.copy()
disp["tot_2000"] = disp["tot_2000"].map(lambda x: f"{int(x):,}")
disp["tot_2026"] = disp["tot_2026"].map(lambda x: f"{int(x):,}")
disp["net_gain"] = disp["net_gain"].map(lambda x: f"{int(x):+,}")
disp["pct_growth"] = disp["pct_growth"].map(lambda x: f"{x:+.1f}%")
disp["share_of_state_growth"] = disp["share_of_state_growth"].map(lambda x: f"{x:.1f}%")
print(disp[["county", "tot_2000", "tot_2026", "net_gain", "pct_growth", "share_of_state_growth"]].to_string(index=False))

# 2. Join to Projected Maryland County Boundaries (EPSG:26985)
gdf = gpd.read_parquet(PARQUET_PATH)
gdf_map = gdf.merge(summary, on="county", how="left")
assert gdf_map["pct_growth"].isna().sum() == 0, "Unmatched counties after join!"

# 3. Build 2-Panel Choropleth Map
fig, axes = plt.subplots(2, 1, figsize=(15, 14), dpi=180)

LABEL_OFFSETS = {
    "BALTIMORE CITY": (16000, 12000),
    "BALTIMORE COUNTY": (-8000, 14000),
    "HOWARD": (-10000, -4000),
    "MONTGOMERY": (-10000, -4000),
    "PRINCE GEORGE'S": (8000, -6000),
    "CALVERT": (14000, -4000),
    "SOMERSET": (12000, -8000),
    "DORCHESTER": (-6000, -4000),
    "TALBOT": (-12000, 4000),
    "KENT": (-10000, 4000),
}

def format_short_name(c):
    if c == "BALTIMORE CITY":
        return "Balt. City"
    if c == "BALTIMORE COUNTY":
        return "Balt. Co."
    if c == "PRINCE GEORGE'S":
        return "P.G."
    if c == "QUEEN ANNE'S":
        return "Q. Anne's"
    return c.replace(" COUNTY", "").title()

# --- Panel A: Percentage Growth in Active Voters (Jan 2000 vs. Nov 2026) ---
ax1 = axes[0]
gdf_map.plot(
    column="pct_growth",
    ax=ax1,
    cmap="YlGn",
    edgecolor="#2c3e50",
    linewidth=0.85,
    legend=True,
    legend_kwds={
        "label": "Active Voter Roll Growth (%, Jan 2000 – Nov 2026)",
        "orientation": "vertical",
        "shrink": 0.72,
        "pad": 0.01,
        "format": "%+.0f%%",
    },
)

high_pct = gdf_map["pct_growth"].quantile(0.75)
for _, row in gdf_map.iterrows():
    pt = row.geometry.representative_point()
    dx, dy = LABEL_OFFSETS.get(row["county"], (0, 0))
    short_name = format_short_name(row["county"])
    val = row["pct_growth"]
    txt_color = "white" if val >= high_pct else "#111111"

    if (dx, dy) != (0, 0):
        ax1.annotate(
            f"{short_name}\n{val:+.1f}%",
            xy=(pt.x, pt.y),
            xytext=(pt.x + dx, pt.y + dy),
            ha="center",
            va="center",
            fontsize=6.8,
            fontweight="bold",
            color="#111111",
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#7f8c8d", alpha=0.88, lw=0.6),
            arrowprops=dict(arrowstyle="-", color="#555555", lw=0.7),
        )
    else:
        ax1.annotate(
            f"{short_name}\n{val:+.1f}%",
            xy=(pt.x, pt.y),
            ha="center",
            va="center",
            fontsize=7.0,
            fontweight="bold",
            color=txt_color,
        )

ax1.set_title("A. Relative Active Electorate Growth Rate by Jurisdiction (%, Jan 2000 vs. Nov 2026)", fontsize=12.5, fontweight="bold", pad=8)
ax1.set_axis_off()

# --- Panel B: Absolute Net Voter Gain (Voters Added, Jan 2000 vs. Nov 2026) ---
ax2 = axes[1]
gdf_map.plot(
    column="net_gain",
    ax=ax2,
    cmap="Blues",
    edgecolor="#2c3e50",
    linewidth=0.85,
    legend=True,
    legend_kwds={
        "label": "Net Active Voters Added (Jan 2000 – Nov 2026)",
        "orientation": "vertical",
        "shrink": 0.72,
        "pad": 0.01,
        "format": ticker.FuncFormatter(lambda x, pos: f"{int(x):+,}"),
    },
)

high_gain = gdf_map["net_gain"].quantile(0.80)
for _, row in gdf_map.iterrows():
    pt = row.geometry.representative_point()
    dx, dy = LABEL_OFFSETS.get(row["county"], (0, 0))
    short_name = format_short_name(row["county"])
    gain_k = row["net_gain"] / 1000.0
    txt_color = "white" if row["net_gain"] >= high_gain else "#111111"

    if (dx, dy) != (0, 0):
        ax2.annotate(
            f"{short_name}\n{gain_k:+.1f}k",
            xy=(pt.x, pt.y),
            xytext=(pt.x + dx, pt.y + dy),
            ha="center",
            va="center",
            fontsize=6.8,
            fontweight="bold",
            color="#111111",
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#7f8c8d", alpha=0.88, lw=0.6),
            arrowprops=dict(arrowstyle="-", color="#555555", lw=0.7),
        )
    else:
        ax2.annotate(
            f"{short_name}\n{gain_k:+.1f}k",
            xy=(pt.x, pt.y),
            ha="center",
            va="center",
            fontsize=7.0,
            fontweight="bold",
            color=txt_color,
        )

ax2.set_title("B. Absolute Net Active Voter Gain by Jurisdiction (Jan 2000 vs. Nov 2026)", fontsize=12.5, fontweight="bold", pad=8)
ax2.set_axis_off()

fig.suptitle(
    "Maryland Active Electorate Expansion Across 24 Jurisdictions: Relative Growth (%) vs. Net Voters Added (2000–2026)",
    fontsize=13.8,
    fontweight="bold",
    y=0.985,
)

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.965])
out_png = os.path.join(PNG_DIR, "md_electorate_growth_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved electorate growth map to: {out_png}")
