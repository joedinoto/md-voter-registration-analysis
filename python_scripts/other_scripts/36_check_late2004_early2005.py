#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:19:03 2026

@author: linuxlaptop
"""
import os
import pandas as pd

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
REG_CSV = os.path.join(BASE_DIR, "output_csv", "md_county_monthly_registration.csv")
TX_CSV = os.path.join(BASE_DIR, "output_csv", "md_statewide_monthly_transactions.csv")

df_reg = pd.read_csv(REG_CSV)
print("Available registration columns:", list(df_reg.columns))

st = df_reg[df_reg["county"] == "STATEWIDE TOTAL"].sort_values("report_date").copy()
st["d_DEM"] = st["active_DEM"].diff()
st["d_REP"] = st["active_REP"].diff()
st["d_UNA"] = st["active_UNA"].diff()

inact_cols = [c for c in st.columns if "inact" in c.lower()]
if inact_cols:
    st["d_INACT"] = st[inact_cols[0]].diff()

sub = st[st["report_date"].between("2004-08-01", "2005-06-01")]
print("\n=== Statewide Active & Inactive Totals (Aug 2004 – Jun 2005) ===")
cols = ["report_date", "active_DEM", "d_DEM", "active_REP", "d_REP", "active_UNA", "d_UNA"] + inact_cols + (["d_INACT"] if inact_cols else [])
print(sub[cols].to_string(index=False))

df_tx = pd.read_csv(TX_CSV)
rem = df_tx[(df_tx["report_date"].between("2004-08-01", "2005-06-01")) & (df_tx["transaction_type"] == "REMOVAL") & (df_tx["category_std"] == "TOTAL")]
print("\n=== Statewide Reported Removals TOTAL (Aug 2004 – Jun 2005) ===")
print(rem[["report_date", "DEM", "REP", "UNA", "TOTAL"]].to_string(index=False))
