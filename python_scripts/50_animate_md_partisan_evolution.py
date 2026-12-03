#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:35:09 2026

@author: linuxlaptop
"""

import os
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.dates as mdates
import matplotlib.ticker as ticker
from matplotlib.animation import FuncAnimation, FFMpegWriter, PillowWriter

# --- Output & Animation Settings ---
BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
REG_CSV = os.path.join(BASE_DIR, "output_csv", "md_county_monthly_registration.csv")
PARQUET_PATH = os.path.join(BASE_DIR, "shapefiles", "md_counties_2025.parquet")
OUT_VID_DIR = os.path.join(BASE_DIR, "output_video")
os.makedirs(OUT_VID_DIR, exist_ok=True)

FPS = 12                  # 12 fps -> ~27 seconds for all 322 months
EXPORT_MP4 = True         # High-quality H.264 MP4 (recommended)
EXPORT_WMV = True         # Windows Media Video (.wmv via ffmpeg)
EXPORT_GIF = False        # Set True if you also want an animated GIF (larger file)

# 1. Load & Clean County + Statewide Data (322 Months)
df = pd.read_csv(REG_CSV)

# Combine UNA + UNA_OTH (2000 era) into UNA, and all remaining minor parties into OTH
df["una_all"] = df["active_UNA"] + df["active_UNA_OTH"]
df["oth_all"] = (df["active_TOTAL"] - (df["active_DEM"] + df["active_REP"] + df["una_all"])).clip(lower=0)

# Separate Counties vs. Statewide
counties = df[df["county"] != "STATEWIDE TOTAL"].copy()
state = df[df["county"] == "STATEWIDE TOTAL"].sort_values("report_date").copy()

# Forward-fill the 2 single-county source reporting omissions (2000-05 Worcester, 2004-11 Baltimore County)
# so neither county flashes zero/white during animation
counties = counties.sort_values(["county", "report_date"]).reset_index(drop=True)
zero_mask = counties["active_TOTAL"] == 0
for col in ["active_DEM", "active_REP", "una_all", "oth_all", "active_TOTAL"]:
    counties.loc[zero_mask, col] = np.nan
    counties[col] = counties.groupby("county")[col].ffill()

counties["margin_pp"] = ((counties["active_DEM"] - counties["active_REP"]) / counties["active_TOTAL"]) * 100.0

# Recompute clean statewide totals from the 24 counties so the 2 omission months are smooth
state_clean = (
    counties.groupby("report_date")[["active_DEM", "active_REP", "una_all", "oth_all", "active_TOTAL"]]
    .sum()
    .sort_index()
    .reset_index()
)
state_clean["dt"] = pd.to_datetime(state_clean["report_date"])
state_clean["pct_DEM"] = (state_clean["active_DEM"] / state_clean["active_TOTAL"]) * 100.0
state_clean["pct_REP"] = (state_clean["active_REP"] / state_clean["active_TOTAL"]) * 100.0
state_clean["pct_UNA"] = (state_clean["una_all"] / state_clean["active_TOTAL"]) * 100.0
state_clean["pct_OTH"] = (state_clean["oth_all"] / state_clean["active_TOTAL"]) * 100.0

dates = state_clean["report_date"].tolist()
dts = state_clean["dt"].tolist()
n_frames = len(dates)

# Pre-pivot county margin matrix (rows = report_date, cols = county) aligned to GeoDataFrame order
gdf = gpd.read_parquet(PARQUET_PATH).sort_values("county").reset_index(drop=True)
county_order = gdf["county"].tolist()

margin_piv = (
    counties.pivot(index="report_date", columns="county", values="margin_pp")
    .loc[dates, county_order]
)

# 2. Set Up Figure Layout (Map + Inset Pie + Share Timeline + Count Timeline)
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
fig = plt.figure(figsize=(16, 14), dpi=130, facecolor="white")
gs = fig.add_gridspec(3, 1, height_ratios=[2.35, 1.0, 1.0], hspace=0.26, left=0.07, right=0.95, top=0.92, bottom=0.05)

ax_map = fig.add_subplot(gs[0])
ax_pct = fig.add_subplot(gs[1])
ax_cnt = fig.add_subplot(gs[2], sharex=ax_pct)

# Diverging Red-to-Blue colormap locked across all frames (-75 pp = Dark Red, +75 pp = Dark Blue)
cmap = plt.get_cmap("RdBu")
norm = mcolors.TwoSlopeNorm(vmin=-75.0, vcenter=0.0, vmax=75.0)

# Initial map draw (Frame 0)
gdf["margin_pp"] = margin_piv.iloc[0].values
gdf.plot(
    column="margin_pp",
    ax=ax_map,
    cmap=cmap,
    norm=norm,
    edgecolor="#2c3e50",
    linewidth=0.75,
)
poly_coll = ax_map.collections[0]

# Add fixed colorbar for the map
sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax_map, orientation="vertical", fraction=0.024, pad=0.01, shrink=0.78)
cbar.set_label("Partisan Registration Margin (DEM % − REP %)", fontsize=9.5, fontweight="bold")
cbar.set_ticks([-75, -50, -25, 0, 25, 50, 75])
cbar.set_ticklabels(["+75% REP", "+50% REP", "+25% REP", "Even (0%)", "+25% DEM", "+50% DEM", "+75% DEM"])

# Add subtle county outlines/short labels on the map
SHORT_NAMES = {
    "BALTIMORE CITY": "Balt. City",
    "BALTIMORE COUNTY": "Balt. Co.",
    "PRINCE GEORGE'S": "P.G.",
    "QUEEN ANNE'S": "Q. Anne's",
    "ST. MARY'S": "St. Mary's",
}
for _, row in gdf.iterrows():
    if row["county"] in ("BALTIMORE CITY", "CALVERT", "SOMERSET", "KENT", "TALBOT"):
        continue  # Keep tiny polygons uncluttered during animation
    pt = row.geometry.representative_point()
    lbl = SHORT_NAMES.get(row["county"], row["county"].title())
    ax_map.text(pt.x, pt.y, lbl, ha="center", va="center", fontsize=6.5, color="#111111", alpha=0.72, fontweight="bold")

ax_map.set_axis_off()

# Top-right date & statewide roll readout in negative space above Eastern Shore
date_text = ax_map.text(
    0.98, 0.94, "",
    transform=ax_map.transAxes,
    ha="right", va="top",
    fontsize=16, fontweight="bold", color="#1a252f",
    bbox=dict(boxstyle="round,pad=0.35", fc="#f8f9fa", ec="#bdc3c7", lw=1.0),
)
tot_text = ax_map.text(
    0.98, 0.81, "",
    transform=ax_map.transAxes,
    ha="right", va="top",
    fontsize=10.5, fontweight="bold", color="#34495e",
)

# 3. Inset Pie Chart in Bottom-Left Negative Space of the Map
ax_pie = ax_map.inset_axes([0.01, 0.02, 0.31, 0.48])
PARTY_COLORS = {
    "DEM": "#1f77b4",
    "REP": "#d62728",
    "UNA": "#7f8c8d",
    "OTH": "#f1c40f",
}
pie_colors = [PARTY_COLORS["DEM"], PARTY_COLORS["REP"], PARTY_COLORS["UNA"], PARTY_COLORS["OTH"]]

# 4. Middle Panel: Statewide Share (%) Timeline
ax_pct.plot(dts, state_clean["pct_DEM"], color=PARTY_COLORS["DEM"], lw=2.0, label="DEM (%)")
ax_pct.plot(dts, state_clean["pct_REP"], color=PARTY_COLORS["REP"], lw=2.0, label="REP (%)")
ax_pct.plot(dts, state_clean["pct_UNA"], color=PARTY_COLORS["UNA"], lw=2.0, label="UNA (%)")
ax_pct.plot(dts, state_clean["pct_OTH"], color=PARTY_COLORS["OTH"], lw=1.8, label="OTH / Third Parties (%)")

ax_pct.set_ylabel("Share of Active Voters (%)", fontsize=10, fontweight="bold")
ax_pct.set_title("Statewide Party Registration Share (%) — January 2000 to November 2026", fontsize=11, fontweight="bold", pad=5)
ax_pct.set_ylim(0, 62)
ax_pct.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x)}%"))
ax_pct.grid(True, linestyle="--", alpha=0.35)
ax_pct.legend(loc="upper right", ncol=4, frameon=True, fontsize=8.8)

cursor_pct = ax_pct.axvline(dts[0], color="#111111", linestyle="--", lw=1.3, alpha=0.85)
dots_pct = [
    ax_pct.plot([dts[0]], [state_clean[col].iloc[0]], marker="o", markersize=6, color=PARTY_COLORS[p])[0]
    for p, col in [("DEM", "pct_DEM"), ("REP", "pct_REP"), ("UNA", "pct_UNA"), ("OTH", "pct_OTH")]
]

# 5. Bottom Panel: Statewide Active Voter Count Timeline
ax_cnt.plot(dts, state_clean["active_DEM"] / 1e6, color=PARTY_COLORS["DEM"], lw=2.0, label="DEM Voters")
ax_cnt.plot(dts, state_clean["active_REP"] / 1e6, color=PARTY_COLORS["REP"], lw=2.0, label="REP Voters")
ax_cnt.plot(dts, state_clean["una_all"] / 1e6, color=PARTY_COLORS["UNA"], lw=2.0, label="UNA Voters")
ax_cnt.plot(dts, state_clean["oth_all"] / 1e6, color=PARTY_COLORS["OTH"], lw=1.8, label="OTH Voters")

ax_cnt.set_ylabel("Active Voters (Millions)", fontsize=10, fontweight="bold")
ax_cnt.set_title("Statewide Active Registered Voters by Party (Millions) — January 2000 to November 2026", fontsize=11, fontweight="bold", pad=5)
ax_cnt.set_ylim(0, 2.55)
ax_cnt.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{x:.1f}M"))
ax_cnt.xaxis.set_major_locator(mdates.YearLocator(2))
ax_cnt.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax_cnt.set_xlim(dts[0], dts[-1])
ax_cnt.grid(True, linestyle="--", alpha=0.35)

cursor_cnt = ax_cnt.axvline(dts[0], color="#111111", linestyle="--", lw=1.3, alpha=0.85)
dots_cnt = [
    ax_cnt.plot([dts[0]], [state_clean[col].iloc[0] / 1e6], marker="o", markersize=6, color=PARTY_COLORS[p])[0]
    for p, col in [("DEM", "active_DEM"), ("REP", "active_REP"), ("UNA", "una_all"), ("OTH", "oth_all")]
]

fig.suptitle(
    "Maryland Voter Registration Evolution: County Partisan Balance & Statewide Trends (2000–2026)",
    fontsize=14.5,
    fontweight="bold",
    y=0.965,
)

# 6. Frame Update Function
def update(frame_idx):
    row_st = state_clean.iloc[frame_idx]
    cur_dt = dts[frame_idx]

    # Update map polygon colors
    vals = margin_piv.iloc[frame_idx].values
    poly_coll.set_facecolor(cmap(norm(vals)))

    # Update date & total active voters text
    date_text.set_text(cur_dt.strftime("%B %Y"))
    tot_text.set_text(f"Active Voters: {int(row_st['active_TOTAL']):,}")

    # Update inset pie chart
    ax_pie.clear()
    sizes = [row_st["pct_DEM"], row_st["pct_REP"], row_st["pct_UNA"], row_st["pct_OTH"]]
    labels = [
        f"DEM\n{sizes[0]:.1f}%",
        f"REP\n{sizes[1]:.1f}%",
        f"UNA\n{sizes[2]:.1f}%",
        f"OTH ({sizes[3]:.1f}%)" if sizes[3] >= 1.5 else "",
    ]
    ax_pie.pie(
        sizes,
        labels=labels,
        colors=pie_colors,
        startangle=140,
        counterclock=False,
        labeldistance=1.16,
        textprops={"fontsize": 8.0, "fontweight": "bold", "color": "#1a252f"},
        wedgeprops={"edgecolor": "white", "linewidth": 1.0},
    )
    ax_pie.set_title("Statewide Share", fontsize=9.5, fontweight="bold", pad=2)

    # Update moving cursors & dots on both timelines
    cursor_pct.set_xdata([cur_dt, cur_dt])
    for dot, col in zip(dots_pct, ["pct_DEM", "pct_REP", "pct_UNA", "pct_OTH"]):
        dot.set_data([cur_dt], [row_st[col]])

    cursor_cnt.set_xdata([cur_dt, cur_dt])
    for dot, col in zip(dots_cnt, ["active_DEM", "active_REP", "una_all", "oth_all"]):
        dot.set_data([cur_dt], [row_st[col] / 1e6])

    if (frame_idx + 1) % 50 == 0 or frame_idx == n_frames - 1:
        print(f"Rendered frame {frame_idx + 1} / {n_frames} ({cur_dt.strftime('%Y-%m')})")

    return [poly_coll, date_text, tot_text, cursor_pct, cursor_cnt] + dots_pct + dots_cnt

print(f"Building animation across {n_frames} monthly frames at {FPS} FPS...")
anim = FuncAnimation(fig, update, frames=n_frames, blit=False)

if EXPORT_MP4:
    mp4_path = os.path.join(OUT_VID_DIR, "md_partisan_evolution_2000_2026.mp4")
    writer_mp4 = FFMpegWriter(fps=FPS, codec="libx264", bitrate=2400, extra_args=["-pix_fmt", "yuv420p"])
    anim.save(mp4_path, writer=writer_mp4)
    print(f"Saved MP4 video to: {mp4_path}")

if EXPORT_WMV:
    wmv_path = os.path.join(OUT_VID_DIR, "md_partisan_evolution_2000_2026.wmv")
    writer_wmv = FFMpegWriter(fps=FPS, codec="wmv2", bitrate=2800)
    anim.save(wmv_path, writer=writer_wmv)
    print(f"Saved WMV video to: {wmv_path}")

if EXPORT_GIF:
    gif_path = os.path.join(OUT_VID_DIR, "md_partisan_evolution_2000_2026.gif")
    anim.save(gif_path, writer=PillowWriter(fps=FPS))
    print(f"Saved GIF animation to: {gif_path}")

plt.close(fig)
print("Done!")
