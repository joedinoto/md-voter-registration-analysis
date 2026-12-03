#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 09:32:54 2026

@author: linuxlaptop
"""

import os, pdfplumber

DATA_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data/data"
samples = [
    ("MSR-2000_02.pdf", 1),   # Page 2 (0-indexed 1)
    ("MSR-2005_08.pdf", -1),  # Last page
    ("MSR-2020_07.pdf", 1),   # Page 2
    ("MSR-2026_08.pdf", 1),   # Page 2
]

for fname, p_idx in samples:
    print("=" * 75)
    print(f"INSPECTING: {fname} (page index {p_idx})")
    with pdfplumber.open(os.path.join(DATA_DIR, fname)) as pdf:
        txt = pdf.pages[p_idx].extract_text() or ""
        for l in txt.splitlines():
            if l.strip():
                print("  ", l.strip())
