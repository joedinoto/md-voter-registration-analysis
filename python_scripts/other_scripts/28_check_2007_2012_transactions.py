#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:02:20 2026

@author: linuxlaptop
"""

import os, pdfplumber
import pandas as pd

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
TX_CSV = os.path.join(BASE_DIR, "output_csv", "md_statewide_monthly_transactions.csv")
DATA_DIR = os.path.join(BASE_DIR, "data")

df = pd.read_csv(TX_CSV)
tot = df[df["category_std"] == "TOTAL"]

# 1. Check annual sums of TOTAL rows by year (2005–2014)
yr_check = (
    tot[tot["year"].between(2005, 2014)]
    .groupby(["year", "transaction_type"])[["DEM", "REP", "UNA", "TOTAL"]]
    .sum()
)
print("=== Annual Transaction Totals in CSV (2005–2014) ===")
print(yr_check.to_string())

# 2. Inspect raw Page 2 text of MSR-2009_06.pdf to see the 2007–2012 PDF layout
print("\n=== Raw Page 2 of MSR-2009_06.pdf ===")
with pdfplumber.open(os.path.join(DATA_DIR, "MSR-2009_06.pdf")) as pdf:
    for l in (pdf.pages[1].extract_text() or "").splitlines()[:25]:
        if l.strip():
            print("  ", l.strip())
