#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:23:43 2026

@author: linuxlaptop
"""

import os
import pandas as pd

REG_CSV = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data/output_csv/md_county_monthly_registration.csv"
df = pd.read_csv(REG_CSV)

zeros = df[df["active_TOTAL"] == 0]
print(f"Total county-month rows with active_TOTAL == 0 across all 322 months: {len(zeros)}")
if not zeros.empty:
    print(zeros[["report_date", "county", "active_DEM", "active_REP", "active_UNA", "active_TOTAL"]].to_string(index=False))
