#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 16:21:00 2026

@author: linuxlaptop
"""

import os
import pdfplumber

DATA_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data/data"
flagged_samples = ["MSR-2000_09.pdf", "MSR-2004_02.pdf", "MSR-2025_04.pdf", "MSR-2026_01.pdf"]

for fname in flagged_samples:
    filepath = os.path.join(DATA_DIR, fname)
    print("=" * 80)
    print(f"DIAGNOSING: {fname}")
    print("=" * 80)
    with pdfplumber.open(filepath) as pdf:
        print(f"Total pages: {len(pdf.pages)}")
        for p_idx in range(min(3, len(pdf.pages))):
            text = pdf.pages[p_idx].extract_text() or ""
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            has_allegany = "ALLEGANY" in text.upper()
            print(f"\n[Page {p_idx+1}] Contains ALLEGANY: {has_allegany} | Line count: {len(lines)}")
            for l in lines[:12]:
                print("  ", l)
            if has_allegany:
                print("  --- Bottom 5 lines of county table ---")
                for l in lines[-6:]:
                    print("  ", l)
