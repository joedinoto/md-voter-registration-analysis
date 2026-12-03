#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:11:37 2026

@author: linuxlaptop
"""

import os
import pandas as pd

OUT_CSV = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data/output_csv/md_statewide_monthly_transactions.csv"
df = pd.read_csv(OUT_CSV)

for (r_date, tx_type), grp in df.groupby(["report_date", "transaction_type"]):
    tot_rows = grp[grp["category_std"] == "TOTAL"]
    item_rows = grp[grp["category_std"] != "TOTAL"]
    rep = int(tot_rows["TOTAL"].iloc[0]) if len(tot_rows) == 1 else -1
    calc = int(item_rows["TOTAL"].sum())
    if rep != calc:
        print(f"{r_date} | {tx_type}: Reported={rep:,} vs Sum={calc:,} (tot_rows={len(tot_rows)})")
        print(grp[["category_std", "category_raw", "TOTAL"]].to_string(index=False))
