#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:00:25 2026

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

REG_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")
TX_CSV = os.path.join(OUTPUT_DIR, "md_statewide_monthly_transactions.csv")

# 1. Load Statewide Active Registration & Party-From Switches (Table A)
df_reg = pd.read_csv(REG_CSV)
state_reg = (
    df_reg[df_reg["county"] == "STATEWIDE TOTAL"]
    .sort_values("report_date")
    .reset_index(drop=True)
)

# Combine 2000's UNA_OTH into UNA for a continuous 26-year series
state_reg["act_UNA"] = state_reg["active_UNA"] + state_reg["active_UNA_OTH"]
state_reg["act_DEM"] = state_reg["active_DEM"]
state_reg["act_REP"] = state_reg["active_REP"]

state_reg["out_UNA"] = state_reg["party_from_UNA"] + state_reg["party_from_UNA_OTH"]
state_reg["out_DEM"] = state_reg["party_from_DEM"]
state_reg["out_REP"] = state_reg["party_from_REP"]

# Month-over-month net change in Active voters
for p in ["DEM", "REP", "UNA"]:
    state_reg[f"d_act_{p}"] = state_reg[f"act_{p}"].diff()

# 2. Load Statewide New Registrations & Removals TOTAL rows (Table B)
df_tx = pd.read_csv(TX_CSV)
tx_tot = df_tx[df_tx["category_std"] == "TOTAL"].copy()
tx_tot["UNA_comb"] = tx_tot["UNA"] + tx_tot["UNA_OTH"]

new_reg = tx_tot[tx_tot["transaction_type"] == "NEW_REGISTRATION"].set_index("report_date")
removals = tx_tot[tx_tot["transaction_type"] == "REMOVAL"].set_index("report_date")

merged = state_reg.set_index("report_date").copy()
for p, col_tx in [("DEM", "DEM"), ("REP", "REP"), ("UNA", "UNA_comb")]:
    merged[f"new_{p}"] = new_reg[col_tx]
    merged[f"rem_{p}"] = removals[col_tx]
    merged[f"net_ext_{p}"] = merged[f"new_{p}"] - merged[f"rem_{p}"]
    # Implied Net Party Switch + Inactive Status Shift:
    # d_act = (new - rem) + net_switch_and_status
    merged[f"net_switch_status_{p}"] = merged[f"d_act_{p}"] - merged[f"net_ext_{p}"]
    # Estimated Inbound Party Switches = net_switch_status + outbound_switches
    merged[f"est_in_{p}"] = merged[f"net_switch_status_{p}"] + merged[f"out_{p}"]

merged = merged.reset_index()
merged["report_date_dt"] = pd.to_datetime(merged["report_date"])

# 3. Print Cumulative 26-Year Growth Decomposition (2000–2026)
valid = merged.dropna(subset=["d_act_DEM"]).copy()
summary_rows = []
for p, label in [("DEM", "Democratic (DEM)"), ("REP", "Republican (REP)"), ("UNA", "Unaffiliated (UNA)")]:
    summary_rows.append({
        "Party": label,
        "Net_Active_Gain": int(valid[f"d_act_{p}"].sum()),
        "New_Registrations": int(valid[f"new_{p}"].sum()),
        "Removals": int(valid[f"rem_{p}"].sum()),
        "Net_External_Flow": int(valid[f"net_ext_{p}"].sum()),
        "Net_Switch_&_Status": int(valid[f"net_switch_status_{p}"].sum()),
        "Outbound_Switches": int(valid[f"out_{p}"].sum()),
    })

summary_df = pd.DataFrame(summary_rows)
print("=== Cumulative 26-Year Maryland Voter Growth Decomposition (Feb 2000 – Nov 2026) ===")
print(summary_df.to_string(index=False))

# 4. Print Seasonal Presidential-Year Decomposition by Calendar Month
pres = valid[valid["year"].isin([2000, 2004, 2008, 2012, 2016, 2020, 2024])]
print("\n=== Presidential Years: Monthly New Reg vs. Removals vs. Net Switch/Status (UNA) ===")
una_season = (
    pres.groupby("month")[["d_act_UNA", "new_UNA", "rem_UNA", "net_ext_UNA", "net_switch_status_UNA", "out_UNA"]]
    .mean()
    .round(0)
    .astype(int)
)
print(una_season.to_string())

# 5. Plot 3-Panel Stacked Growth Decomposition (12-Month Rolling Sum for Smooth Trend Visibility)
fig, axes = plt.subplots(3, 1, figsize=(16, 12.5), dpi=180, sharex=True)

panels = [
    ("Democratic (DEM)", "DEM", "#1f77b4"),
    ("Republican (REP)", "REP", "#d62728"),
    ("Unaffiliated (UNA)", "UNA", "#5d6d7e"),
]

primary_dates = [
    "2000-03-07", "2002-09-10", "2004-03-02", "2006-09-12", "2008-02-12",
    "2010-09-14", "2012-04-03", "2014-06-24", "2016-04-26", "2018-06-26",
    "2020-06-02", "2022-07-19", "2024-05-14", "2026-06-23"
]

for idx, (title_lbl, p, color_main) in enumerate(panels):
    ax = axes[idx]
    # 12-month rolling sums reveal multi-year structural drivers clearly
    r_new = merged[f"new_{p}"].rolling(12).sum()
    r_rem = -merged[f"rem_{p}"].rolling(12).sum()
    r_sw = merged[f"net_switch_status_{p}"].rolling(12).sum()
    r_net = merged[f"d_act_{p}"].rolling(12).sum()

    ax.bar(merged["report_date_dt"], r_new, width=25, color="#2ecc71", alpha=0.55, label="New Registrations (12-Mo Rolling)")
    ax.bar(merged["report_date_dt"], r_rem, width=25, color="#e74c3c", alpha=0.50, label="Removals (-12-Mo Rolling)")
    ax.plot(merged["report_date_dt"], r_sw, color="#8e44ad", linewidth=1.8, linestyle="--", label="Net Party Switch + Status Flow (12-Mo Rolling)")
    ax.plot(merged["report_date_dt"], r_net, color="black", linewidth=2.0, label="Total Net Active Growth (12-Mo Rolling)")

    ax.axhline(0, color="black", linewidth=0.8, alpha=0.7)
    ax.set_title(f"{title_lbl}: 12-Month Rolling Growth Decomposition", fontsize=11.5, fontweight="bold", pad=6)
    ax.set_ylabel("Voters (12-Mo Sum)", fontsize=10)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f"{int(x):,}"))
    ax.grid(True, linestyle="--", alpha=0.35)
    if idx == 0:
        ax.legend(loc="upper left", ncol=2, frameon=True, fontsize=9)

    for p_str in primary_dates:
        p_dt = pd.to_datetime(p_str)
        if merged["report_date_dt"].min() <= p_dt <= merged["report_date_dt"].max():
            ax.axvline(p_dt, color="#e67e22", linestyle=":", linewidth=1.0, alpha=0.8)

axes[-1].set_xlabel("Year (Vertical Orange Dotted Lines = Maryland Primary Elections)", fontsize=11)
axes[-1].xaxis.set_major_locator(mdates.YearLocator(2))
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

fig.suptitle(
    "Maryland Voter Registration Growth Decomposition: New Registrations vs. Removals vs. Party Switching (2000–2026)",
    fontsize=13.5,
    fontweight="bold",
    y=0.985
)

plt.tight_layout(rect=[0.01, 0.01, 0.995, 0.96])

out_png = os.path.join(PNG_DIR, "md_party_growth_decomposition_2000_2026.png")
plt.savefig(out_png)
plt.show()

print(f"\nSaved growth decomposition chart to: {out_png}")
