#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:56:37 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
REG_CSV = os.path.join(BASE_DIR, "output_csv", "md_county_monthly_registration.csv")
PARQUET_PATH = os.path.join(BASE_DIR, "shapefiles", "md_counties_2025.parquet")
PNG_DIR = os.path.join(BASE_DIR, "output_png")
os.makedirs(PNG_DIR, exist_ok=True)

# 1. Load County Registration Panel (2000–2026)
df = pd.read_csv(REG_CSV)
counties = df[df["county"] != "STATEWIDE TOTAL"].copy()

counties["dem_pct"] = (counties["active_DEM"] / counties["active_TOTAL"]) * 100.0
counties["rep_pct"] = (counties["active_REP"] / counties["active_TOTAL"]) * 100.0
counties["margin_pp"] = counties["dem_pct"] - counties["rep_pct"]

# January 2000 vs. November 2026 Partisan Balance
jan_2000 = (
    counties[counties["report_date"] == "2000-01-01"]
    .set_index("county")[["dem_pct", "rep_pct", "margin_pp"]]
    .rename(columns={"dem_pct": "dem_2000", "rep_pct": "rep_2000", "margin_pp": "margin_2000"})
)

nov_2026 = (
    counties[counties["report_date"] == "2026-11-01"]
    .set_index("county")[["dem_pct", "rep_pct", "margin_pp", "active_TOTAL"]]
    .rename(columns={"dem_pct": "dem_2026", "rep_pct": "rep_2026", "margin_pp": "margin_2026", "active_TOTAL": "active_2026"})
)

# Cumulative Party-Switch Outflows across all 322 reports (excluding the 2 zero-county report months)
valid_months = counties[counties["active_TOTAL"] > 0]
switch_agg = valid_months.groupby("county").agg(
    cum_switches=("party_from_TOTAL", "sum"),
    cum_dem_out=("party_from_DEM", "sum"),
    cum_rep_out=("party_from_REP", "sum"),
    cum_una_out=("party_from_UNA", "sum"),
    cum_una_oth_out=("party_from_UNA_OTH", "sum"),
    avg_active=("active_TOTAL", "mean"),
)
switch_agg["cum_una_all_out"] = switch_agg["cum_una_out"] + switch_agg["cum_una_oth_out"]
switch_agg["switch_rate_pct"] = (switch_agg["cum_switches"] / switch_agg["avg_active"]) * 100.0

summary = jan_2000.join(nov_2026, how="inner").join(switch_agg, how="inner")
summary["margin_shift_pp"] = summary["margin_2026"] - summary["margin_2000"]
summary = summary.reset_index().sort_values("margin_shift_pp", ascending=False).reset_index(drop=True)

# Print Ranked Comparison Table
print("=== Maryland Partisan Balance Shift (DEM % - REP %, 2000 vs. 2026) & Cumulative Party Switches ===")
disp = summary.copy()
disp["margin_2000"] = disp["margin_2000"].map(lambda x: f"{x:+.1f}")
disp["margin_2026"] = disp["margin_2026"].map(lambda x: f"{x:+.1f}")
disp["margin_shift_pp"] = disp["margin_shift_pp"].map(lambda x: f"{x:+.1f} pp")
disp["cum_switches"] = disp["cum_switches"].map(lambda x: f"{int(x):,}")
disp["switch_rate_pct"] = disp["switch_rate_pct"].map(lambda x: f"{x:.1f}%")
print(disp[["county", "margin_2000", "margin_2026", "margin_shift_pp", "cum_switches", "switch_rate_pct"]].to_string(index=False))

# 2. Join to Projected Maryland County Boundaries (EPSG:26985)
gdf = gpd.read_parquet(PARQUET_PATH)
gdf_map = gdf.merge(summary, on="county", how="left")
assert gdf_map["margin_shift_pp"].isna().sum() == 0, "Unmatched counties after join!"

# 3. Plot 2-Panel Choropleth Map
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

# --- Panel A: 26-Year Shift in Partisan Registration Balance (DEM % - REP %) ---
ax1 = axes[0]
max_abs_shift = max(abs(gdf_map["margin_shift_pp"].min()), abs(gdf_map["margin_shift_pp"].max()))
norm_div = mcolors.TwoSlopeNorm(vmin=-max_abs_shift, vcenter=0.0, vmax=max_abs_shift)

gdf_map.plot(
    column="margin_shift_pp",
    ax=ax1,
    cmap="RdBu",
    norm=norm_div,
    edgecolor="#2c3e50",
    linewidth=0.85,
    legend=True,
    legend_kwds={
        "label": "26-Year Shift in DEM − REP Registration Margin (pp, 2000–2026)",
        "orientation": "vertical",
        "shrink": 0.72,
        "pad": 0.01,
        "format": "%+.0f pp",
    },
)

for _, row in gdf_map.iterrows():
    pt = row.geometry.representative_point()
    dx, dy = LABEL_OFFSETS.get(row["county"], (0, 0))
    short_name = format_short_name(row["county"])
    val = row["margin_shift_pp"]
    txt_color = "white" if abs(val) >= (max_abs_shift * 0.62) else "#111111"

    if (dx, dy) != (0, 0):
        ax1.annotate(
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
        ax1.annotate(
            f"{short_name}\n{val:+.1f} pp",
            xy=(pt.x, pt.y),
            ha="center",
            va="center",
            fontsize=7.0,
            fontweight="bold",
            color=txt_color,
        )

ax1.set_title("A. 26-Year Shift in Partisan Registration Balance (DEM % − REP %, Jan 2000 vs. Nov 2026)", fontsize=12.5, fontweight="bold", pad=8)
ax1.set_axis_off()

# --- Panel B: Cumulative Party-Switch Outflow Rate (2000–2026) ---
ax2 = axes[1]
gdf_map.plot(
    column="switch_rate_pct",
    ax=ax2,
    cmap="OrRd",
    edgecolor="#2c3e50",
    linewidth=0.85,
    legend=True,
    legend_kwds={
        "label": "Cumulative Party Switches as % of Avg. Active Roll (2000–2026)",
        "orientation": "vertical",
        "shrink": 0.72,
        "pad": 0.01,
        "format": "%.0f%%",
    },
)

mid_rate = gdf_map["switch_rate_pct"].quantile(0.75)
for _, row in gdf_map.iterrows():
    pt = row.geometry.representative_point()
    dx, dy = LABEL_OFFSETS.get(row["county"], (0, 0))
    short_name = format_short_name(row["county"])
    val = row["switch_rate_pct"]
    txt_color = "white" if val >= mid_rate else "#111111"

    if (dx, dy) != (0, 0):
        ax2.annotate(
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
        ax2.annotate(
            f"{short_name}\n{val:.1f}%",
            xy=(pt.x, pt.y),
            ha="center",
            va="center",
            fontsize=7.0,
            fontweight="bold",
            color=txt_color,
        )

ax2.set_title("B. Cumulative Party-Switch Activity by Jurisdiction (Total Switches ÷ Avg. Active Voters, 2000–2026)", fontsize=12.5, fontweight="bold", pad=8)
ax2.set_axis_off()

fig.suptitle(
    "Maryland Partisan Registration Balance Shift & Party-Switching Intensity Across 24 Jurisdictions (2000–2026)",
    fontsize=14.0,
    fontweight="bold",
    y=0.985,
)

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.965])
out_png = os.path.join(PNG_DIR, "md_partisan_balance_and_switch_outflows_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved choropleth map to: {out_png}")
