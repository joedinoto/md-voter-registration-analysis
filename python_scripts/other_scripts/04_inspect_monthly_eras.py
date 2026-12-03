#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 16:14:47 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import pdfplumber

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")

df = pd.read_csv(os.path.join(OUTPUT_DIR, "pdf_schema_inventory.csv"))

# Find a modern 2-page monthly report (e.g., from 2024 or 2025)
modern_2p = df[(df["pages"] == 2) & (df["filename"].str.contains("_"))].sort_values("filename").iloc[-1]["filename"]

# Check all pages of MSR-2000_01.pdf and the modern 2-page file
for fname in ["MSR-2000_01.pdf", "MSR-2001_08.pdf", modern_2p]:
    filepath = os.path.join(DATA_DIR, fname)
    print("=" * 80)
    print(f"INSPECTING ALL PAGES OF: {fname}")
    print("=" * 80)
    
    with pdfplumber.open(filepath) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            print(f"\n[Page {i+1}] Top 8 lines:")
            for l in lines[:8]:
                print("  ", l)
