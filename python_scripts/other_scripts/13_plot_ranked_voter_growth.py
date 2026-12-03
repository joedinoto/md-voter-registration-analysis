#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 08:47:11 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")
PNG_DIR = os.path.join(BASE_DIR, "output_png")
os.makedirs(PNG_DIR, exist_ok=True)

WIDE_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")

df = pd.read_csv(WIDE_CSV)
df["report_date"] = pd.to_datetime(df["report_date"])

# Filter to the 24 Maryland jurisdictions and sort chronologically
counties_df = df[df["county"] != "STATEWIDE TOTAL"].sort_values("report_date")

start_date_str = counties_df["report_date"].min().strftime("%b %Y")
end_date_str = counties_df["report_date"].max().strftime("%b %Y")

# Compute start, end, net voter gain, and percentage growth per county
summary_rows = []
for county, grp in counties_df.groupby("county"):
    start_val = int(grp["active_TOTAL"].iloc[0])
    end_val = int(grp["active_TOTAL"].iloc[-1])
    net_gain = end_val - start_val
    pct_growth = (net_gain / start_val) * 100
    clean_name = county.title().replace("'S", "'s")
    summary_rows.append({
        "county": clean_name,
        "start_val": start_val,
        "end_val": end_val,
        "net_gain": net_gain,
        "pct_growth": pct_growth,
    })

growth_df = pd.DataFrame(summary_rows)

# Sort ascending for horizontal barh (so the #1 ranked county sits at the top)
by_pct = growth_df.sort_values("pct_growth", ascending=True).reset_index(drop=True)
by_net = growth_df.sort_values("net_gain", ascending=True).reset_index(drop=True)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 10), dpi=180)

# --- PANEL 1: Ranked by Percentage Growth (%) ---
colors_pct = ["#2b5c8f" if v >= 0 else "#c0392b" for v in by_pct["pct_growth"]]
bars1 = ax1.barh(by_pct["county"], by_pct["pct_growth"], color=colors_pct, height=0.72, alpha=0.9)

ax1.set_title(f"Ranked by Percentage Growth ({start_date_str} – {end_date_str})", fontsize=12, fontweight="bold", pad=10)
ax1.set_xlabel("Active Voter Growth (%)", fontsize=11)
ax1.grid(axis="x", linestyle="--", alpha=0.4)
ax1.axvline(0, color="black", linewidth=0.8)
ax1.set_xlim(min(0, by_pct["pct_growth"].min() * 1.15), by_pct["pct_growth"].max() * 1.18)

for bar, val in zip(bars1, by_pct["pct_growth"]):
    sign = "+" if val >= 0 else ""
    offset = 1.2 if val >= 0 else -1.2
    ha = "left" if val >= 0 else "right"
    ax1.text(
        val + offset,
        bar.get_y() + bar.get_height() / 2,
        f"{sign}{val:.1f}%",
        va="center",
        ha=ha,
        fontsize=9,
        fontweight="bold",
        color="#1a1a1a"
    )

# --- PANEL 2: Ranked by Net Voter Headcount Gain (#) ---
colors_net = ["#1f7a5c" if v >= 0 else "#c0392b" for v in by_net["net_gain"]]
bars2 = ax2.barh(by_net["county"], by_net["net_gain"], color=colors_net, height=0.72, alpha=0.9)

ax2.set_title(f"Ranked by Net Voter Headcount Gain ({start_date_str} – {end_date_str})", fontsize=12, fontweight="bold", pad=10)
ax2.set_xlabel("Net Change in Active Registered Voters", fontsize=11)
ax2.grid(axis="x", linestyle="--", alpha=0.4)
ax2.axvline(0, color="black", linewidth=0.8)
ax2.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x/1000):,}k"))
ax2.set_xlim(min(0, by_net["net_gain"].min() * 1.15), by_net["net_gain"].max() * 1.22)

for bar, val in zip(bars2, by_net["net_gain"]):
    sign = "+" if val >= 0 else ""
    offset = 3500 if val >= 0 else -3500
    ha = "left" if val >= 0 else "right"
    ax2.text(
        val + offset,
        bar.get_y() + bar.get_height() / 2,
        f"{sign}{val:,}",
        va="center",
        ha=ha,
        fontsize=9,
        fontweight="bold",
        color="#1a1a1a"
    )

fig.suptitle(
    "Maryland Active Registered Voter Growth Across All 24 Jurisdictions (2000–2026)",
    fontsize=15,
    fontweight="bold",
    y=0.98
)

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.95])

out_png = os.path.join(PNG_DIR, "md_ranked_county_voter_growth_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"Saved ranked comparison chart to: {out_png}")
