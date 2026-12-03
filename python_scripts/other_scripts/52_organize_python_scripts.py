#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:59:19 2026

@author: linuxlaptop
"""

import os
import shutil

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
SCRIPTS_DIR = os.path.join(BASE_DIR, "python_scripts")
ARCHIVE_DIR = os.path.join(SCRIPTS_DIR, "other_scripts")

os.makedirs(ARCHIVE_DIR, exist_ok=True)

# Canonical final scripts to keep at the top level of python_scripts/
KEEP_PREFIXES = (
    "39_",  # Clean 26-year growth decomposition chart & notes update
    "40_",  # Maryland 24-jurisdiction shapefile & GeoParquet extraction
    "41_",  # Map: 2026 Unaffiliated share & 26-year shift
    "42_",  # Map: Partisan balance shift (DEM-REP) & cumulative party switches
    "43_",  # Analysis & chart: Voter registration channels (2000-2026)
    "44_",  # Markdown report: Registration channels analysis
    "45_",  # Analysis & chart: Partisan breakdown across registration channels
    "46_",  # Append partisan channel analysis to Markdown
    "47_",  # Analysis & chart: Voter-roll removal reasons (2000-2026)
    "48_",  # Markdown report: Removal reasons analysis
    "49_",  # Map: County-level electorate growth (2000-2026)
    "50_",  # Animation: 322-frame MP4 & WMV partisan evolution video
    "51_",  # Master executive summary & README.md generator
    "52_",  # This directory organizer script
)

all_py = sorted(
    f for f in os.listdir(SCRIPTS_DIR)
    if f.endswith(".py") and os.path.isfile(os.path.join(SCRIPTS_DIR, f))
)

kept = []
moved = []

for fname in all_py:
    src = os.path.join(SCRIPTS_DIR, fname)
    # Keep scripts 39..52 plus any final table builder explicitly named 'final' if desired;
    # move all early scraping/diagnostic/patch iterations (01..38) to other_scripts/
    if fname.startswith(KEEP_PREFIXES):
        kept.append(fname)
    else:
        dst = os.path.join(ARCHIVE_DIR, fname)
        shutil.move(src, dst)
        moved.append(fname)

print(f"=== Kept {len(kept)} Core Analysis & Visualization Scripts in python_scripts/ ===")
for f in kept:
    print("  [KEPT] ", f)

print(f"\n=== Moved {len(moved)} Early Scraping, Diagnostic & Patch Scripts to python_scripts/other_scripts/ ===")
for f in moved:
    print("  [MOVED]", f)

shutil.move(__file__, os.path.join(ARCHIVE_DIR, os.path.basename(__file__)))