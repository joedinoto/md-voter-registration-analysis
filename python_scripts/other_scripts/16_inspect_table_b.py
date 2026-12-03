#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 09:12:48 2026

@author: linuxlaptop
"""

import os
import pdfplumber

DATA_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data/data"
samples = ["MSR-2000_09.pdf", "MSR-2004_02.pdf", "MSR-2016_04.pdf", "MSR-2024_05.pdf"]

for fname in samples:
    fpath = os.path.join(DATA_DIR, fname)
    print("=" * 80)
    print(f"INSPECTING TABLE B IN: {fname}")
    print("=" * 80)
    with pdfplumber.open(fpath) as pdf:
        for p_idx, page in enumerate(pdf.pages):
            txt = page.extract_text() or ""
            up = txt.upper()
            # Statewide Table B has NEW REGISTRATION + REMOVALS without a county name header
            if "NEW REGISTRATION" in up and "REMOVALS" in up and "ALLEGANY" not in up:
                print(f"[Found on Page {p_idx + 1}]")
                for line in txt.splitlines()[:25]:
                    if line.strip():
                        print("  ", line.strip())
                break
