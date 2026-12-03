#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 14:29:23 2026

@author: linuxlaptop
"""

import glob, os, re
import pandas as pd

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_CSV = os.path.join(BASE_DIR, "output_csv", "md_statewide_monthly_transactions.csv")

# Expected dates from all 322 MSR-YYYY_MM.pdf files
expected_dates = set()
for f in glob.glob(os.path.join(DATA_DIR, "MSR-*_*.pdf")):
    m = re.search(r"MSR-(\d{4})_(\d{2})", os.path.basename(f))
    if m:
        expected_dates.add(f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-01")

df = pd.read_csv(OUT_CSV)
present_dates = set(df["report_date"].unique())

missing = sorted(expected_dates - present_dates)
print(f"Expected months: {len(expected_dates)} | Present in CSV: {len(present_dates)} | Missing: {len(missing)}")
if missing:
    print("Missing dates:", missing)

# Check if any month has 0 for TOTAL on NEW_REGISTRATION or REMOVAL (indicating a spilled column)
zero_tots = df[(df["category_std"] == "TOTAL") & (df["TOTAL"] == 0)]
print(f"\nMonths with TOTAL == 0 on Summary TOTAL row: {len(zero_tots)}")
if not zero_tots.empty:
    print(zero_tots[["report_date", "transaction_type", "DEM", "REP", "UNA", "TOTAL"]].to_string(index=False))
