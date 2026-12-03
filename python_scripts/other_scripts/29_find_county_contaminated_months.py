#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:03:36 2026

@author: linuxlaptop
"""

import os
import pandas as pd

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
TX_CSV = os.path.join(BASE_DIR, "output_csv", "md_statewide_monthly_transactions.csv")

df = pd.read_csv(TX_CSV)
tot = df[(df["category_std"] == "TOTAL") & (df["transaction_type"] == "NEW_REGISTRATION")].sort_values("report_date")

low = tot[tot["TOTAL"] < 2500]
print(f"Total months with suspiciously low (< 2,500) New Registrations: {len(low)}")
print(f"Date range: {low['report_date'].min()} through {low['report_date'].max()}")
print("\nSample affected months:")
print(low[["report_date", "DEM", "REP", "UNA", "TOTAL"]].head(10).to_string(index=False))
print(low[["report_date", "DEM", "REP", "UNA", "TOTAL"]].tail(10).to_string(index=False))
