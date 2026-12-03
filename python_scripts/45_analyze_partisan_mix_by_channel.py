#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:14:08 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as ticker

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
TX_CSV = os.path.join(BASE_DIR, "output_csv", "md_statewide_monthly_transactions.csv")
PNG_DIR = os.path.join(BASE_DIR, "output_png")
os.makedirs(PNG_DIR, exist_ok=True)

# 1. Load New Registration Transactions (excluding TOTAL summary rows)
df = pd.read_csv(TX_CSV)
new_reg = df[(df["transaction_type"] == "NEW_REGISTRATION") & (df["category_std"] != "TOTAL")].copy()

CHANNEL_GROUPS = {
    "MVA": "MVA (Motor Vehicle Admin.)",
    "ONLINE_REGISTRATION": "Online Registration",
    "BY_MAIL": "By Mail (Paper & NVRA)",
    "NVRA_BY_MAIL": "By Mail (Paper & NVRA)",
    "SAME_DAY_REGISTRATION": "Same-Day Registration",
    "ERIC_REPORT": "ERIC Report",
    "FROM_ANOTHER_BOARD": "County-to-County Transfer",
}

new_reg["channel"] = new_reg["category_std"].map(CHANNEL_GROUPS).fillna("Other (Agencies, Drives, In-Person)")
new_reg["UNA_comb"] = new_reg["UNA"] + new_reg["UNA_OTH"]
new_reg["MINOR_comb"] = new_reg["TOTAL"] - (new_reg["DEM"] + new_reg["REP"] + new_reg["UNA_comb"])

def summarize_channels(sub_df):
    agg = (
        sub_df.groupby("channel")[["DEM", "REP", "UNA_comb", "MINOR_comb", "TOTAL"]]
        .sum()
        .sort_values("TOTAL", ascending=False)
    )
    res = pd.DataFrame(index=agg.index)
    res["Total_Regs"] = agg["TOTAL"]
    res["DEM_%"] = (agg["DEM"] / agg["TOTAL"]) * 100.0
    res["REP_%"] = (agg["REP"] / agg["TOTAL"]) * 100.0
    res["UNA_%"] = (agg["UNA_comb"] / agg["TOTAL"]) * 100.0
    res["Minor_%"] = (agg["MINOR_comb"] / agg["TOTAL"]) * 100.0
    res["DEM_minus_REP_pp"] = res["DEM_%"] - res["REP_%"]
    return res

# 2. Print Partisan Mix Tables (Full 2000–2026 vs. Modern 2016–2026 Era)
full_mix = summarize_channels(new_reg)
print("=== Partisan Composition by Registration Channel: Full 26-Year Window (2000–2026) ===")
disp_full = full_mix.copy()
disp_full["Total_Regs"] = disp_full["Total_Regs"].map(lambda x: f"{int(x):,}")
for c in ["DEM_%", "REP_%", "UNA_%", "Minor_%"]:
    disp_full[c] = disp_full[c].map(lambda x: f"{x:.1f}%")
disp_full["DEM_minus_REP_pp"] = disp_full["DEM_minus_REP_pp"].map(lambda x: f"{x:+.1f} pp")
print(disp_full.to_string())

modern_df = new_reg[new_reg["year"] >= 2016].copy()
mod_mix = summarize_channels(modern_df)
print("\n=== Partisan Composition by Registration Channel: Modern Multi-Channel Era (2016–2026) ===")
disp_mod = mod_mix.copy()
disp_mod["Total_Regs"] = disp_mod["Total_Regs"].map(lambda x: f"{int(x):,}")
for c in ["DEM_%", "REP_%", "UNA_%", "Minor_%"]:
    disp_mod[c] = disp_mod[c].map(lambda x: f"{x:.1f}%")
disp_mod["DEM_minus_REP_pp"] = disp_mod["DEM_minus_REP_pp"].map(lambda x: f"{x:+.1f} pp")
print(disp_mod.to_string())

# 3. Build 2-Panel Visualization
fig, axes = plt.subplots(2, 1, figsize=(15, 11.5), dpi=180)

# --- Panel A: 100% Horizontal Stacked Bar Chart (2016–2026 Era) ---
ax1 = axes[0]
plot_order = [
    c for c in [
        "MVA (Motor Vehicle Admin.)",
        "Online Registration",
        "Other (Agencies, Drives, In-Person)",
        "By Mail (Paper & NVRA)",
        "ERIC Report",
        "Same-Day Registration",
    ]
    if c in mod_mix.index
]
bar_df = mod_mix.loc[plot_order].iloc[::-1]  # Reverse so largest is on top

y_pos = range(len(bar_df))
p_dem = bar_df["DEM_%"].values
p_rep = bar_df["REP_%"].values
p_una = bar_df["UNA_%"].values
p_min = bar_df["Minor_%"].values

ax1.barh(y_pos, p_dem, color="#1f77b4", height=0.62, label="Democratic (DEM)")
ax1.barh(y_pos, p_rep, left=p_dem, color="#d62728", height=0.62, label="Republican (REP)")
ax1.barh(y_pos, p_una, left=p_dem + p_rep, color="#7f8c8d", height=0.62, label="Unaffiliated (UNA)")
ax1.barh(y_pos, p_min, left=p_dem + p_rep + p_una, color="#f1c40f", height=0.62, label="Minor Parties")

for i, (d_v, r_v, u_v) in enumerate(zip(p_dem, p_rep, p_una)):
    ax1.text(d_v / 2, i, f"{d_v:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=9.5)
    ax1.text(d_v + r_v / 2, i, f"{r_v:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=9.5)
    ax1.text(d_v + r_v + u_v / 2, i, f"{u_v:.1f}%", va="center", ha="center", color="white", fontweight="bold", fontsize=9.5)

ax1.set_yticks(list(y_pos))
ax1.set_yticklabels([f"{idx}\n({int(mod_mix.loc[idx, 'Total_Regs']):,} regs)" for idx in bar_df.index], fontsize=9.5, fontweight="bold")
ax1.set_xlim(0, 100)
ax1.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x)}%"))
ax1.set_xlabel("Share of New Registrations (%)", fontsize=10.5)
ax1.set_title("A. Partisan Breakdown by Registration Channel (Modern Multi-Channel Era, 2016–2026)", fontsize=12.5, fontweight="bold", pad=8)
ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=4, frameon=True, fontsize=9.5)
ax1.grid(axis="x", linestyle="--", alpha=0.35)

# --- Panel B: Unaffiliated Share (%) Over Time by Key Channel (2012–2026, Annual) ---
ax2 = axes[1]
modern_time = new_reg[new_reg["year"] >= 2012].copy()
annual_ch = (
    modern_time.groupby(["year", "channel"])[["UNA_comb", "TOTAL"]]
    .sum()
    .reset_index()
)
annual_ch["una_share"] = (annual_ch["UNA_comb"] / annual_ch["TOTAL"]) * 100.0

line_specs = [
    ("MVA (Motor Vehicle Admin.)", "#1f77b4", "o", "-"),
    ("Online Registration", "#17becf", "s", "-"),
    ("By Mail (Paper & NVRA)", "#ff7f0e", "^", "--"),
    ("Same-Day Registration", "#2ca02c", "D", "-"),
]

for ch_name, col, mk, ls in line_specs:
    sub = annual_ch[(annual_ch["channel"] == ch_name) & (annual_ch["TOTAL"] >= 500)]
    if not sub.empty:
        ax2.plot(sub["year"], sub["una_share"], label=ch_name, color=col, marker=mk, linestyle=ls, linewidth=2.1, markersize=5.5)

ax2.axvline(2019.5, color="black", linestyle=":", linewidth=1.2, alpha=0.8)
ax2.annotate(
    "Automatic MVA Reg.\nTakes Effect (Mid-2019)",
    xy=(2019.5, 42),
    xytext=(12, 0),
    textcoords="offset points",
    fontsize=8.5,
    fontweight="bold",
    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#333333", alpha=0.9),
)

ax2.set_title("B. Annual Unaffiliated (UNA %) Share Among New Registrants by Channel (2012–2026)", fontsize=12.5, fontweight="bold", pad=8)
ax2.set_ylabel("Unaffiliated Share of Channel (%)", fontsize=10.5)
ax2.set_xlabel("Calendar Year", fontsize=10.5)
ax2.set_xticks(range(2012, 2027))
ax2.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x)}%"))
ax2.grid(True, linestyle="--", alpha=0.35)
ax2.legend(loc="upper left", ncol=2, frameon=True, fontsize=9.5)

fig.suptitle(
    "Partisan Composition Across Maryland Voter Registration Channels (MVA vs. Online vs. Same-Day)",
    fontsize=14.0,
    fontweight="bold",
    y=0.985,
)

plt.tight_layout(rect=[0.01, 0.01, 0.995, 0.96])
out_png = os.path.join(PNG_DIR, "md_partisan_mix_by_channel.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved partisan channel comparison chart to: {out_png}")
