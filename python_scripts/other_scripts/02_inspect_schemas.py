#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 16:07:54 2026

@author: linuxlaptop
"""

import glob
import os
import pdfplumber
import pandas as pd

# 1. Define directories
BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")

pdf_files = sorted(glob.glob(os.path.join(DATA_DIR, "*.pdf")))
print(f"Inspecting {len(pdf_files)} PDF files...\n")

records = []

for idx, filepath in enumerate(pdf_files, start=1):
    filename = os.path.basename(filepath)
    
    try:
        with pdfplumber.open(filepath) as pdf:
            num_pages = len(pdf.pages)
            first_page = pdf.pages[0]
            
            # Extract raw text to check if file is searchable or a scanned image
            text = first_page.extract_text() or ""
            char_count = len(text.strip())
            
            # Grab the first 3 non-empty lines as a title/header fingerprint
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            header_preview = " | ".join(lines[:3]) if lines else "[NO TEXT / SCANNED IMAGE]"
            
            # Attempt basic table detection on page 1
            tables = first_page.extract_tables()
            num_tables = len(tables)
            first_table_cols = len(tables[0][0]) if (num_tables > 0 and tables[0]) else 0
            
            records.append({
                "filename": filename,
                "pages": num_pages,
                "char_count": char_count,
                "is_scanned": char_count < 50,
                "tables_p1": num_tables,
                "cols_p1": first_table_cols,
                "header_preview": header_preview[:150]
            })
            
    except Exception as e:
        records.append({
            "filename": filename,
            "pages": -1,
            "char_count": 0,
            "is_scanned": True,
            "tables_p1": 0,
            "cols_p1": 0,
            "header_preview": f"ERROR: {e}"
        })
        
    if idx % 50 == 0 or idx == len(pdf_files):
        print(f"Processed {idx}/{len(pdf_files)} files...")

# 2. Save full inventory to CSV for easy sorting in Spyder's Variable Explorer
df = pd.DataFrame(records)
inventory_path = os.path.join(OUTPUT_DIR, "pdf_schema_inventory.csv")
df.to_csv(inventory_path, index=False)

# 3. Print high-level summary in console
print("\n--- Inspection Summary ---")
print(f"Total PDFs scanned:       {len(df)}")
print(f"Likely scanned (no text): {df['is_scanned'].sum()}")
print("\nPage count distribution:")
print(df["pages"].value_counts().to_string())
print("\nDetected column count distribution (Page 1):")
print(df["cols_p1"].value_counts().to_string())
print(f"\nFull inventory saved to: {inventory_path}")
