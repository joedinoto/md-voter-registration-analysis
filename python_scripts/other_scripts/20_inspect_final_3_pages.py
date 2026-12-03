#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 14:20:11 2026

@author: linuxlaptop
"""

import os, pdfplumber

DATA_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data/data"

with pdfplumber.open(os.path.join(DATA_DIR, "MSR-2020_07.pdf")) as pdf:
    print("=== MSR-2020_07.pdf (Page 3) ===")
    for l in (pdf.pages[2].extract_text() or "").splitlines():
        if l.strip():
            print("  ", l.strip())

with pdfplumber.open(os.path.join(DATA_DIR, "MSR-2026_01.pdf")) as pdf:
    print("\n=== MSR-2026_01.pdf (Page 2, lines 0 to 70) ===")
    for i, l in enumerate((pdf.pages[1].extract_text() or "").splitlines()[:70]):
        print(f"{i:02d}: {l}")
