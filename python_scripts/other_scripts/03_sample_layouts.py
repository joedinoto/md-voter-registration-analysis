#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 16:11:39 2026

@author: linuxlaptop
"""

import os
import pandas as pd
import pdfplumber

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")

inventory_path = os.path.join(OUTPUT_DIR, "pdf_schema_inventory.csv")
df = pd.read_csv(inventory_path)

# Pick one sample file from each page-count category
sample_files = (
    df.sort_values("filename")
      .groupby("pages", as_index=False)
      .first()
)

print("Representative files by page count:")
print(sample_files[["pages", "cols_p1", "filename", "header_preview"]].to_string(index=False))
print("\n" + "="*80 + "\n")

# Dump the first 2 pages of text and table structure for the main page groups (1, 2, 10, 14)
target_pages = [1, 2, 10, 14]
for _, row in sample_files[sample_files["pages"].isin(target_pages)].iterrows():
    filepath = os.path.join(DATA_DIR, row["filename"])
    print(f"FILE: {row['filename']} (Pages: {row['pages']}, Cols P1: {row['cols_p1']})")
    print("-" * 80)
    
    with pdfplumber.open(filepath) as pdf:
        for p_idx in range(min(2, len(pdf.pages))):
            print(f"--- Page {p_idx + 1} Text Snippet ---")
            text = pdf.pages[p_idx].extract_text() or ""
            print("\n".join(text.splitlines()[:25]))  # First 25 lines
            
            tables = pdf.pages[p_idx].extract_tables()
            if tables:
                print(f"\n[Page {p_idx + 1} Table 1 First 5 Rows]:")
                for t_row in tables[0][:5]:
                    print(t_row)
    print("\n" + "="*80 + "\n")
