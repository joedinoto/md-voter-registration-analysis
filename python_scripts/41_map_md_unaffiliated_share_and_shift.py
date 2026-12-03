#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:53:00 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
REG_CSV = os.path.join(BASE_DIR, "output_csv", "md_county_monthly_registration.csv")
PARQUET_PATH = os.path.join(BASE_DIR, "shapefiles", "md_counties_2025.parquet")
PNG_DIR = os.path.join(BASE_DIR, "output_png")
os.makedirs(PNG_DIR, exist_ok=True)

# 1. Load County Registration Data (Jan 2000 vs. Nov 2026)
df = pd.read_csv(REG_CSV)
df["una_comb"] = df["active_UNA"] + df["active_UNA_OTH"]
df["una_pct"] = (df["una_comb"] / df["active_TOTAL"]) * 100.0

counties_only = df[df["county"] != "STATEWIDE TOTAL"].copy()

jan_2000 = (
    counties_only[counties_only["report_date"] == "2000-01-01"]
    .set_index("county")[["una_comb", "active_TOTAL", "una_pct"]]
    .rename(columns={"una_comb": "una_2000", "active_TOTAL": "tot_2000", "una_pct": "pct_2000"})
)

nov_2026 = (
    counties_only[counties_only["report_date"] == "2026-11-01"]
    .set_index("county")[["una_comb", "active_TOTAL", "una_pct"]]
    .rename(columns={"una_comb": "una_2026", "active_TOTAL": "tot_2026", "una_pct": "pct_2026"})
)

summary = jan_2000.join(nov_2026, how="inner")
summary["shift_pp"] = summary["pct_2026"] - summary["pct_2000"]
summary = summary.reset_index().sort_values("pct_2026", ascending=False).reset_index(drop=True)

# Print Ranked 24-Jurisdiction Summary Table
print("=== Maryland Unaffiliated (UNA) Registration Share by Jurisdiction (Jan 2000 vs. Nov 2026) ===")
disp = summary.copy()
disp["pct_2000"] = disp["pct_2000"].map(lambda x: f"{x:.1f}%")
disp["pct_2026"] = disp["pct_2026"].map(lambda x: f"{x:.1f}%")
disp["shift_pp"] = disp["shift_pp"].map(lambda x: f"{x:+.1f} pp")
print(disp[["county", "una_2026", "tot_2026", "pct_2000", "pct_2026", "shift_pp"]].to_string(index=False))

# 2. Join to Projected Maryland County Boundaries (EPSG:26985)
gdf = gpd.read_parquet(PARQUET_PATH)
gdf_map = gdf.merge(summary, on="county", how="left")
assert gdf_map["pct_2026"].isna().sum() == 0, "Unmatched counties after join!"

# 3. Plot 2-Panel Side-by-Side / Stacked Choropleth Map
fig, axes = plt.subplots(2, 1, figsize=(15, 14), dpi=180)

# Custom label offsets (in meters) for small / dense jurisdictions (Baltimore City, Howard, Montgomery, Calvert, Somerset)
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

# --- Panel 1: November 2026 Unaffiliated Share (%) ---
ax1 = axes[0]
gdf_map.plot(
    column="pct_2026",
    ax=ax1,
    cmap="YlGnBu",
    edgecolor="#2c3e50",
    linewidth=0.85,
    legend=True,
    legend_kwds={
        "label": "November 2026 Unaffiliated Share (% of Active Voters)",
        "orientation": "vertical",
        "shrink": 0.72,
        "pad": 0.01,
        "format": "%.0f%%",
    },
)

for _, row in gdf_map.iterrows():
    pt = row.geometry.representative_point()
    dx, dy = LABEL_OFFSETS.get(row["county"], (0, 0))
    short_name = row["county"].replace(" COUNTY", "").title()
    if row["county"] == "BALTIMORE CITY":
        short_name = "Balt. City"
    elif row["county"] == "BALTIMORE COUNTY":
        short_name = "Balt. Co."
    elif row["county"] == "PRINCE GEORGE'S":
        short_name = "P.G."
    elif row["county"] == "QUEEN ANNE'S":
        short_name = "Q. Anne's"

    val = row["pct_2026"]
    txt_color = "white" if val >= 24.5 else "#111111"
    if (dx, dy) != (0, 0):
        ax1.annotate(
            f"{short_name}\n{val:.1f}%",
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
            f"{short_name}\n{val:.1f}%",
            xy=(pt.x, pt.y),
            ha="center",
            va="center",
            fontsize=7.0,
            fontweight="bold",
            color=txt_color,
        )

ax1.set_title("A. November 2026 Unaffiliated (UNA) Registration Share by Jurisdiction", fontsize=12.5, fontweight="bold", pad=8)
ax1.set_axis_off()

# --- Panel 2: 26-Year Shift (Jan 2000 to Nov 2026, Percentage Points) ---
ax2 = axes[1]
gdf_map.plot(
    column="shift_pp",
    ax=ax2,
    cmap="PuBuGn",
    edgecolor="#2c3e50",
    linewidth=0.85,
    legend=True,
    legend_kwds={
        "label": "26-Year Change in Unaffiliated Share (Percentage Points, 2000–2026)",
        "orientation": "vertical",
        "shrink": 0.72,
        "pad": 0.01,
        "format": "%+.1f pp",
    },
)

for _, row in gdf_map.iterrows():
    pt = row.geometry.representative_point()
    dx, dy = LABEL_OFFSETS.get(row["county"], (0, 0))
    short_name = row["county"].replace(" COUNTY", "").title()
    if row["county"] == "BALTIMORE CITY":
        short_name = "Balt. City"
    elif row["county"] == "BALTIMORE COUNTY":
        short_name = "Balt. Co."
    elif row["county"] == "PRINCE GEORGE'S":
        short_name = "P.G."
    elif row["county"] == "QUEEN ANNE'S":
        short_name = "Q. Anne's"

    val = row["shift_pp"]
    txt_color = "white" if val >= 11.5 else "#111111"
    if (dx, dy) != (0, 0):
        ax2.annotate(
            f"{short_name}\n{val:+.1f} pp",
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
            f"{short_name}\n{val:+.1f} pp",
            xy=(pt.x, pt.y),
            ha="center",
            va="center",
            fontsize=7.0,
            fontweight="bold",
            color=txt_color,
        )

ax2.set_title("B. 26-Year Shift in Unaffiliated Share (January 2000 vs. November 2026)", fontsize=12.5, fontweight="bold", pad=8)
ax2.set_axis_off()

fig.suptitle(
    "The Rise of Unaffiliated Voters Across Maryland's 24 Jurisdictions (2000–2026)",
    fontsize=14.5,
    fontweight="bold",
    y=0.985,
)

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.965])
out_png = os.path.join(PNG_DIR, "md_unaffiliated_share_and_shift_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved choropleth map to: {out_png}")
