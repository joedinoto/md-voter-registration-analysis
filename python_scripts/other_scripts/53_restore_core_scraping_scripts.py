#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 17:01:33 2026

@author: linuxlaptop
"""

import os
import shutil

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
SCRIPTS_DIR = os.path.join(BASE_DIR, "python_scripts")
ARCHIVE_DIR = os.path.join(SCRIPTS_DIR, "other_scripts")

if not os.path.isdir(ARCHIVE_DIR):
    print(f"Archive directory not found: {ARCHIVE_DIR}")
    raise SystemExit(1)

archived_files = sorted(
    f for f in os.listdir(ARCHIVE_DIR)
    if f.endswith(".py") and os.path.isfile(os.path.join(ARCHIVE_DIR, f))
)

print(f"Found {len(archived_files)} scripts in other_scripts/:\n")
for f in archived_files:
    print("  -", f)

# Keywords/prefixes identifying original web-scraping scripts and the final working Table A & Table B pipeline
SCRAPE_KEYWORDS = ("scrape", "scraper", "download", "fetch", "crawl", "sbe_pdf")
CORE_ETL_PREFIXES = (
    "01_",  # Typically the initial SBE PDF scraper/downloader
    "24_",  # Final CID cipher solver for Table B (2025-04 & 2026-01)
    "25_",  # Final 2-row patch for Table B (2005-08 & 2026-11)
    "30_",  # Batch repair of all 92 county-contaminated Table B months
    "32_",  # Reconstruction of 2001-02 from all 24 counties + 2009-09 fix
    "34_",  # Final exact-line fix for 2009-09 double-bolded row (0 mismatches across 322 months)
)

restored = []
kept_archived = []

for fname in archived_files:
    low = fname.lower()
    is_scraper = any(kw in low for kw in SCRAPE_KEYWORDS)
    is_core_etl = fname.startswith(CORE_ETL_PREFIXES) or ("table_a" in low and "check" not in low and "debug" not in low)

    if is_scraper or is_core_etl:
        src = os.path.join(ARCHIVE_DIR, fname)
        dst = os.path.join(SCRIPTS_DIR, fname)
        shutil.move(src, dst)
        restored.append(fname)
    else:
        kept_archived.append(fname)

print(f"\n=== Restored {len(restored)} Core Scraping & Final ETL Scripts to python_scripts/ ===")
for f in restored:
    print("  [RESTORED]", f)

print(f"\n=== Kept {len(kept_archived)} Superseded/Diagnostic Scripts in python_scripts/other_scripts/ ===")
for f in kept_archived:
    print("  [ARCHIVED]", f)
