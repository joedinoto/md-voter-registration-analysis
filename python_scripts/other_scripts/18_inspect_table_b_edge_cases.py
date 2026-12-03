#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 09:24:46 2026

@author: linuxlaptop
"""

import os, pdfplumber

DATA_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data/data"
for fname in ["MSR-2000_01.pdf", "MSR-2005_08.pdf", "MSR-2001_08.pdf", "MSR-2013_10.pdf"]:
    print("=" * 75)
    print(f"INSPECTING: {fname}")
    with pdfplumber.open(os.path.join(DATA_DIR, fname)) as pdf:
        for idx, p in enumerate(pdf.pages):
            txt = p.extract_text() or ""
            if "NEW REGISTRATION" in txt.upper() or "REMOVALS" in txt.upper() or len(pdf.pages) <= 2:
                print(f"--- Page {idx + 1} ---")
                for l in txt.splitlines()[:28]:
                    if l.strip():
                        print("  ", l.strip())
                if "SUMMARY" in txt.upper():
                    break
