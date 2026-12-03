#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 17:14:41 2026

@author: linuxlaptop
"""

import os
import pandas as pd

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")

WIDE_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")
TIDY_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_party_tidy.csv")

df = pd.read_csv(WIDE_CSV)

# Individual party codes (excluding TOTAL so party rows sum cleanly to 100%)
PARTIES = ["DEM", "REP", "UNA", "LIB", "GRN", "WCP", "CONST", "REF", "POP", "AME", "UNA_OTH", "OTH"]

PARTY_LABELS = {
    "DEM": "Democratic",
    "REP": "Republican",
    "UNA": "Unaffiliated",
    "LIB": "Libertarian",
    "GRN": "Green",
    "WCP": "Working Class",
    "CONST": "Constitution",
    "REF": "Reform",
    "POP": "Populist",
    "AME": "Americans Elect",
    "UNA_OTH": "Decline / Other (2000)",
    "OTH": "Other",
}

id_cols = [
    "report_date", "year", "month", "county",
    "active_TOTAL", "party_from_TOTAL",
    "address_changes", "name_changes", "conf_mailing", "inactive", "source_file"
]

# Reshape active_[PARTY] and party_from_[PARTY] simultaneously into tidy rows
records = []
for party in PARTIES:
    sub = df[id_cols].copy()
    sub["party_code"] = party
    sub["party_name"] = PARTY_LABELS[party]
    sub["active_voters"] = df[f"active_{party}"]
    sub["party_switches_from"] = df[f"party_from_{party}"]
    
    # Calculate party share percentage of active voters
    sub["active_share_pct"] = (
        (sub["active_voters"] / sub["active_TOTAL"]) * 100
    ).round(4).fillna(0.0)
    
    records.append(sub)

df_tidy = pd.concat(records, ignore_index=True)

# Reorder columns cleanly for plotting tools (seaborn, ggplot, Tableau, PowerBI)
final_cols = [
    "report_date", "year", "month", "county",
    "party_code", "party_name",
    "active_voters", "active_share_pct", "active_TOTAL",
    "party_switches_from", "party_from_TOTAL",
    "address_changes", "name_changes", "conf_mailing", "inactive", "source_file"
]

df_tidy = df_tidy[final_cols].sort_values(["report_date", "county", "party_code"]).reset_index(drop=True)
df_tidy.to_csv(TIDY_CSV, index=False)

print("=== Tidy Dataset Summary ===")
print(f"Input wide rows:   {len(df):,}")
print(f"Output tidy rows:  {len(df_tidy):,} ({len(df):,} x {len(PARTIES)} parties)")
print(f"Saved cleanly to:  {TIDY_CSV}")
print("\nSample Statewide rows (latest month):")
latest_date = df_tidy["report_date"].max()
print(
    df_tidy[(df_tidy["report_date"] == latest_date) & (df_tidy["county"] == "STATEWIDE TOTAL") & (df_tidy["active_voters"] > 0)]
    [["report_date", "party_code", "party_name", "active_voters", "active_share_pct"]]
    .to_string(index=False)
)
