#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:24:56 2026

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
MD_PATH = os.path.join(BASE_DIR, "PDF_PARSING_NOTES.md")

REG_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")
TX_CSV = os.path.join(OUTPUT_DIR, "md_statewide_monthly_transactions.csv")

# 1. Append Section 10 to PDF_PARSING_NOTES.md
sec10 = """
### 10. Source-Report County Omissions (`MSR-2000_05.pdf` Worcester & `MSR-2004_11.pdf` Baltimore County)
* **How It Was Caught:** Visual inspection of the 12-month rolling growth decomposition chart showed a sharp single-month V-shaped drop (`-253k DEM`, `-119k REP`, `-48k UNA`) in November 2004 followed by an immediate December 2004 rebound, confirmed by a zero-count scan across all 7,728 county-month rows.
* **Challenge:** In two official SBE reports—**May 2000** (`Worcester County`) and **November 2004** (`Baltimore County`)—the local board did not submit monthly figures before the SBE publication cutoff, leaving all columns recorded as `0` in the official PDF and depressing that month's `STATEWIDE TOTAL`.
* **Resolution:** Kept raw CSV records faithful to the published SBE reports, documented both source omissions, and linearly interpolated `2000-05-01` and `2004-11-01` in analytical time-series visualizations so temporary county reporting lags do not distort rolling growth scales.
"""

with open(MD_PATH, "r", encoding="utf-8") as f:
    existing_md = f.read()

if "10. Source-Report County Omissions" not in existing_md:
    with open(MD_PATH, "w", encoding="utf-8") as f:
        f.write(existing_md.rstrip() + "\n" + sec10.strip() + "\n")
    print(f"Appended Section 10 to: {MD_PATH}")

# 2. Load Statewide Active Registration (Table A) and interpolate the 2 single-county omission months for clean trend analysis
df_reg = pd.read_csv(REG_CSV)
state_reg = (
    df_reg[df_reg["county"] == "STATEWIDE TOTAL"]
    .sort_values("report_date")
    .reset_index(drop=True)
)

state_reg["act_UNA"] = state_reg["active_UNA"] + state_reg["active_UNA_OTH"]
state_reg["act_DEM"] = state_reg["active_DEM"]
state_reg["act_REP"] = state_reg["active_REP"]

state_reg["out_UNA"] = state_reg["party_from_UNA"] + state_reg["party_from_UNA_OTH"]
state_reg["out_DEM"] = state_reg["party_from_DEM"]
state_reg["out_REP"] = state_reg["party_from_REP"]

# Mask 2000-05-01 (Worcester = 0) and 2004-11-01 (Baltimore County = 0) and linearly interpolate active totals
omission_mask = state_reg["report_date"].isin(["2000-05-01", "2004-11-01"])
for p in ["DEM", "REP", "UNA"]:
    state_reg.loc[omission_mask, f"act_{p}"] = pd.NA
    state_reg[f"act_{p}"] = state_reg[f"act_{p}"].astype(float).interpolate(method="linear")
    state_reg[f"d_act_{p}"] = state_reg[f"act_{p}"].diff()

# 3. Load Statewide New Registrations & Removals TOTAL rows (Table B)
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
    merged[f"net_switch_status_{p}"] = merged[f"d_act_{p}"] - merged[f"net_ext_{p}"]

merged = merged.reset_index()
merged["report_date_dt"] = pd.to_datetime(merged["report_date"])

# 4. Print Cumulative 26-Year Growth Decomposition Table
valid = merged.dropna(subset=["d_act_DEM"]).copy()
summary_rows = []
for p, label in [("DEM", "Democratic (DEM)"), ("REP", "Republican (REP)"), ("UNA", "Unaffiliated (UNA)")]:
    summary_rows.append({
        "Party": label,
        "Net_Active_Gain": int(round(valid[f"d_act_{p}"].sum())),
        "New_Registrations": int(valid[f"new_{p}"].sum()),
        "Removals": int(valid[f"rem_{p}"].sum()),
        "Net_External_Flow": int(valid[f"net_ext_{p}"].sum()),
        "Net_Switch_&_Status": int(round(valid[f"net_switch_status_{p}"].sum())),
        "Outbound_Switches": int(valid[f"out_{p}"].sum()),
    })

print("\n=== Cumulative 26-Year Maryland Voter Growth Decomposition (Feb 2000 – Nov 2026) ===")
print(pd.DataFrame(summary_rows).to_string(index=False))

# 5. Plot Clean 3-Panel Stacked Growth Decomposition
fig, axes = plt.subplots(3, 1, figsize=(16, 12.5), dpi=180, sharex=True)

panels = [
    ("Democratic (DEM)", "DEM"),
    ("Republican (REP)", "REP"),
    ("Unaffiliated (UNA)", "UNA"),
]

primary_dates = [
    "2000-03-07", "2002-09-10", "2004-03-02", "2006-09-12", "2008-02-12",
    "2010-09-14", "2012-04-03", "2014-06-24", "2016-04-26", "2018-06-26",
    "2020-06-02", "2022-07-19", "2024-05-14", "2026-06-23"
]

for idx, (title_lbl, p) in enumerate(panels):
    ax = axes[idx]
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

print(f"Saved clean chart to: {out_png}")
