#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:21:59 2026

@author: linuxlaptop
"""

import os, pdfplumber
import pandas as pd

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
REG_CSV = os.path.join(BASE_DIR, "output_csv", "md_county_monthly_registration.csv")
PDF_PATH = os.path.join(BASE_DIR, "data", "MSR-2004_11.pdf")

df = pd.read_csv(REG_CSV)
nov04 = df[df["report_date"] == "2004-11-01"]
print(f"Counties present in CSV for 2004-11-01 ({len(nov04)} rows):")
print(nov04[["county", "active_DEM", "active_REP", "active_UNA", "active_TOTAL"]].to_string(index=False))

print("\n=== Checking MSR-2004_11.pdf Page 1 ===")
with pdfplumber.open(PDF_PATH) as pdf:
    for l in (pdf.pages[0].extract_text() or "").splitlines():
        if l.strip():
            print("  ", l.strip())
