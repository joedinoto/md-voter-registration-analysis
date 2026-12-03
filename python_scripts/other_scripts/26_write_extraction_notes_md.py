#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 14:58:45 2026

@author: linuxlaptop
"""

import os

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
MD_PATH = os.path.join(BASE_DIR, "PDF_PARSING_NOTES.md")

md_content = """# Maryland Voter Registration PDF Extraction Notes (2000–2026)

## Overview
Extracting **Table A** (`md_county_monthly_registration.csv`) and **Table B** (`md_statewide_monthly_transactions.csv`) across all **322 monthly reports** (`MSR-2000_01.pdf` through `MSR-2026_11.pdf`) required handling several structural and font-encoding quirks across different eras of Maryland State Board of Elections (SBE) reporting.

---

## Subtle Challenges & How Each Was Resolved

### 1. Reversed Custom-Subset CID Fonts (`MSR-2025_04.pdf` & `MSR-2026_01.pdf`)
* **Challenge:** Two modern reports were exported without standard Unicode `ToUnicode` font maps. `pdfplumber` extracted raw glyph codes (such as `(cid:28)`, `:`, `;`, `<`, `=`, `>`) printed **right-to-left**, and Page 1 and Page 2 inside each file used separate subset font tables.
* **Resolution:** Reversed each token sequence right-to-left, anchored known digits from human-verified reference rows, and solved the remaining digit-to-glyph permutations against exact horizontal and vertical party-sum constraints (`DEM + REP + ... == TOTAL`).

### 2. Horizontal Page Spillover of the Rightmost `TOTAL` Column (`MSR-2005_01.pdf` & `MSR-2005_08.pdf`)
* **Challenge:** Wide landscape tables in 2005 reports were printed onto portrait pages without scaling, causing the rightmost `REMOVALS -> TOTAL` column to spill onto a separate trailing page (`pdf.pages[-1]` or `pdf.pages[-2]`).
* **Resolution:** Detected trailing overflow pages containing standalone numeric columns and re-attached each spilled `TOTAL` cell to its corresponding row on the preceding `SUMMARY` page.

### 3. Multi-Line Wrapped Header Labels (`MSR-2000_02.pdf` through `MSR-2000_07.pdf`)
* **Challenge:** In early 2000 reports, the column header `DECLINE and OTHER` wrapped across three vertical lines above and below `DEM REP LIB TOTAL`, leaving the main header line short by one party column.
* **Resolution:** Inspected the line immediately preceding the party header for `DECLINE` and inserted `UNA_OTH` before each `TOTAL` token to keep column alignment intact.

### 4. Wrapped Single-Digit Orphan Lines (`MSR-2026_11.pdf`)
* **Challenge:** On the `ABSENTEE BALLOT (FPCA)` row in November 2026, a single trailing `0` in the `OTH` column wrapped onto its own line below the row, shifting subsequent columns left by one slot.
* **Resolution:** Re-inserted the wrapped `0` into its proper `OTH` column position prior to numeric parsing.

### 5. Omitted Trailing Zeros on Zero-Count Removal Rows (`MSR-2020_07.pdf`)
* **Challenge:** On the `BOARD ACTION` removal row in July 2020, all party counts were zero and the final `TOTAL` `0` was omitted from the text layer (`6` numbers instead of `7`).
* **Resolution:** Allowed side-by-side lines with `n_left + n_right - 1` numeric tokens to append `0` for the omitted `REMOVALS -> TOTAL` cell.

### 6. `NA` Placeholders & Evolving Minor-Party Columns
* **Challenge:** Certain 2026 rows (such as `FROM ANOTHER BOARD` and `SOCIAL SERVICES`) used `NA` strings instead of `0`, while minor-party columns changed across eras (including `REF`, `CONST`, `POP`, `AME`, `BAR` in 2020, `NLM` in 2024–2025, and `WCP`).
* **Resolution:** Treated `NA` tokens as `0` during extraction and mapped all historical and current party codes into a unified schema (`ALL_COLS`) while preserving `0` mismatches across all 322 months.
"""

with open(MD_PATH, "w", encoding="utf-8") as f:
    f.write(md_content.strip() + "\n")

print(f"Wrote markdown documentation to: {MD_PATH}")
