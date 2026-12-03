# Maryland Voter Registration PDF Extraction Notes (2000–2026)

## Overview
Extracting **Table A** (`md_county_monthly_registration.csv`) and **Table B** (`md_statewide_monthly_transactions.csv`) across all **322 monthly reports** (`MSR-2000_01.pdf` through `MSR-2026_11.pdf`) required handling nine structural, layout, and font-encoding quirks across different eras of Maryland State Board of Elections (SBE) reporting.

---

## Subtle Challenges & How Each Was Resolved

### 1. County Sub-Table Contamination via Report Title Collision (92 Months, 2001–2012)
* **How It Was Caught:** Visual inspection of the 12-month rolling growth decomposition chart revealed an unexpected flatline in New Registrations and Removals between 2007 and 2012, followed by a threshold audit (`TOTAL < 2,500`) that flagged 92 affected months.
* **Challenge:** During this era, Page 2 began with **Allegany County's** single-county transaction table under the document header `SUMMARY OF VOTER REGISTRATION ACTIVITY REPORT`. Because the report title itself contained the word `SUMMARY`, forward-scanning parsers matched Allegany County (~100–350 monthly transactions) instead of skipping to the Statewide `SUMMARY` table on the final page.
* **Resolution:** Reversed the page scan (`reversed(pdf.pages)`) to locate the standalone `SUMMARY` table section at the end of each report while explicitly ignoring the `SUMMARY OF VOTER REGISTRATION ACTIVITY REPORT` document header.

### 2. Fake-Bolding Double-Printed Character Line (`MSR-2009_09.pdf`)
* **How It Was Caught:** Automated row-sum reconciliation flagged `2009-09-01` with a `+222,000` surplus on New Registrations and `+6,590` surplus on Removals.
* **Challenge:** A single row in the September 2009 Statewide `SUMMARY` table was drawn twice in the PDF text layer for visual bolding, duplicating every non-space character (`NNVVRRAA BBYY MMAAIILL ... 222222 115544 OOTTHHEERR ... 6655`), turning `222` into `222,222` and `65` into `6,655`.
* **Resolution:** Normalized that specific double-struck line back to its single-character values (`NVRA BY MAIL ... 222 154 OTHER ... 65`), reconciling both `NEW_REGISTRATION` (`10,649`) and `REMOVAL` (`9,950`) totals to zero discrepancy.

### 3. Truncated Statewide `SUMMARY` Table Footer (`MSR-2001_02.pdf`)
* **How It Was Caught:** Re-extraction of the 92 county-contaminated months failed on `2001-02-01` (`MSR-2001_02.pdf`).
* **Challenge:** In February 2001, the `SUMMARY NEW REGISTRATION BY PARTY REMOVALS` header printed at the very bottom of the final page, but the report cut off before printing any Statewide `SUMMARY` data rows.
* **Resolution:** Parsed and summed all **24 county transaction tables** across `MSR-2001_02.pdf` by standardized category and party to reconstruct the exact Statewide totals.

### 4. Reversed Custom-Subset CID Fonts (`MSR-2025_04.pdf` & `MSR-2026_01.pdf`)
* **How It Was Caught:** `pdfplumber` returned raw `(cid:XX)` and punctuation glyph codes instead of readable numbers.
* **Challenge:** Two modern reports were exported without standard Unicode `ToUnicode` font maps. Text extracted as raw glyph codes printed **right-to-left**, and Page 1 and Page 2 inside each file used independent subset font tables.
* **Resolution:** Reversed each token sequence right-to-left, anchored known digits from human-verified reference rows, and solved the remaining digit-to-glyph permutations against exact horizontal and vertical party-sum constraints (`DEM + REP + ... == TOTAL`).

### 5. Horizontal Page Spillover of the Rightmost `TOTAL` Column (`MSR-2005_01.pdf` & `MSR-2005_08.pdf`)
* **How It Was Caught:** Human visual inspection of `MSR-2005_01.pdf` and `REMOVAL` sum mismatches on `2005-08-01`.
* **Challenge:** Wide landscape tables in 2005 reports were printed onto portrait pages without scaling, causing the rightmost `REMOVALS -> TOTAL` column to spill onto a separate trailing page (`pdf.pages[-1]`).
* **Resolution:** Detected trailing overflow pages containing standalone numeric columns and re-attached each spilled `TOTAL` cell to its corresponding row on the preceding `SUMMARY` page.

### 6. Multi-Line Wrapped Header Labels (`MSR-2000_02.pdf` through `MSR-2000_07.pdf`)
* **How It Was Caught:** `Reported=-1` total mismatches on February–July 2000 during the initial 322-month audit.
* **Challenge:** In early 2000 reports, the column header `DECLINE and OTHER` wrapped across three vertical lines above and below `DEM REP LIB TOTAL`, leaving the main header line short by one party column.
* **Resolution:** Inspected the line immediately preceding the party header for `DECLINE` and inserted `UNA_OTH` before each `TOTAL` token to preserve column alignment.

### 7. Wrapped Single-Digit Orphan Lines (`MSR-2026_11.pdf`)
* **How It Was Caught:** A 26-voter sum gap on `2026-11-01 | NEW_REGISTRATION`.
* **Challenge:** On the `ABSENTEE BALLOT (FPCA)` row in November 2026, a single trailing `0` in the `OTH` column wrapped onto its own line below the row, shifting subsequent columns left by one slot.
* **Resolution:** Re-inserted the wrapped `0` into its proper `OTH` column position prior to numeric parsing.

### 8. Omitted Trailing Zeros on Zero-Count Removal Rows (`MSR-2020_07.pdf`)
* **How It Was Caught:** A 93-voter sum gap on `2020-07-01 | NEW_REGISTRATION`.
* **Challenge:** On the `BOARD ACTION` removal row in July 2020, all party counts were zero and the final `TOTAL` `0` was omitted from the text layer (`6` numbers instead of `7`).
* **Resolution:** Allowed side-by-side lines with `n_left + n_right - 1` numeric tokens to append `0` for the omitted `REMOVALS -> TOTAL` cell.

### 9. `NA` Placeholders & Evolving Minor-Party Columns
* **How It Was Caught:** Missing rows in August 2026 (`FROM ANOTHER BOARD`, `SOCIAL SERVICES`) and historical minor-party column shifts (`BAR`, `IND`, `NLM`, `WCP`, `CONST`, `POP`, `REF`, `AME`).
* **Challenge:** Certain 2026 rows used `NA` strings instead of `0`, while minor-party columns changed across eras.
* **Resolution:** Treated `NA` tokens as `0` during extraction and mapped all historical and current party codes into a unified schema (`ALL_COLS`) while maintaining **0 sum mismatches across all 322 months**.
### 10. Source-Report County Omissions (`MSR-2000_05.pdf` Worcester & `MSR-2004_11.pdf` Baltimore County)
* **How It Was Caught:** Visual inspection of the 12-month rolling growth decomposition chart showed a sharp single-month V-shaped drop (`-253k DEM`, `-119k REP`, `-48k UNA`) in November 2004 followed by an immediate December 2004 rebound, confirmed by a zero-count scan across all 7,728 county-month rows.
* **Challenge:** In two official SBE reports—**May 2000** (`Worcester County`) and **November 2004** (`Baltimore County`)—the local board did not submit monthly figures before the SBE publication cutoff, leaving all columns recorded as `0` in the official PDF and depressing that month's `STATEWIDE TOTAL`.
* **Resolution:** Kept raw CSV records faithful to the published SBE reports, documented both source omissions, and linearly interpolated `2000-05-01` and `2004-11-01` in analytical time-series visualizations so temporary county reporting lags do not distort rolling growth scales.
