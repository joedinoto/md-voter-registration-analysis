# Maryland Voter Registration Data Pipeline (2000–2026)

## Project Overview
This project scrapes, parses, validates, and consolidates **322 monthly Voter Registration Activity Reports** (`2000–2026`) published by the Maryland State Board of Elections (`elections.maryland.gov/voter_registration/stats.html`) into a single, analysis-ready time-series dataset covering all **24 Maryland jurisdictions** plus **Statewide Totals** (`8,050 rows`).

### Directory Structure
```text
MD Election Data/
├── data/                    # 349 raw PDFs (322 monthly MSR-YYYY_MM.pdf + 27 annual summaries)
├── python_scripts/          # Modular scraping, schema inspection, and extraction scripts
└── output_csv/
    └── md_county_monthly_registration.csv  # Final validated dataset (8,050 rows × 35 columns)
```

---

## Key Technical Challenges & Solutions

### 1. Dynamic Link Discovery & Polite Scraping
* **Challenge:** Over 26 years, PDF naming conventions and subfolder paths on the state website varied (`MSR-YYYY_MM.pdf` vs. `YYYY/filename.pdf`), making hardcoded URL guessing fragile.
* **Solution:** Parsed the live DOM of `voter_registration/stats.html` using `BeautifulSoup`, isolated links under `/vrar/` ending in `.pdf`, resolved relative paths with `urllib.parse.urljoin`, prepended missing year prefixes to prevent filename collisions, and added randomized request delays (`random.uniform(1.5, 2.5)` seconds) with resumable file-size checks.

### 2. Multi-Era PDF Layout Drift
* **Challenge:** All 349 PDFs were native vector/text PDFs (0 scanned images), but their structural layouts shifted multiple times across 26 years:
  * **Page Position Drift:** The county-by-county summary table appeared on **Page 1** in 2000, moved to **Page 2** from 2001 through the 2010s (after a statewide summary page), shifted to **Page 14/15** in `MSR-2004_02.pdf` and `MSR-2004_03.pdf`, and returned to **Page 1** in modern 2-page reports.
  * **Bordered vs. Borderless Grids:** Most reports used drawn vector cell borders readable via `pdfplumber.extract_tables()`, whereas nine 2000–2001 reports (`MSR-2000_09` through `MSR-2001_07`) used borderless text spacing that returned empty tables under default grid extraction.
* **Solution:** Built a multi-stage page scanner that searches all pages for anchor keywords (`ALLEGANY` and `WORCESTER`), attempts grid extraction first, and falls back to a regex-based line parser when vector grid lines are absent.

### 3. Jurisdiction & Political Party Schema Evolution
* **Challenge:** Labels and ballot-qualified party columns changed repeatedly between 2000 and 2026:
  * **County Name Variations:** Baltimore County appeared as `BALTIMORE COUNTY`, `BALTIMORE CO.`, and `BALT. CO.`; Baltimore City appeared as `BALTIMORE CITY` and `BALT. CITY`; Prince George's County appeared as `PRINCE GEORGE'S`, `PR. GEORGE'S`, and with curly apostrophes (`’`).
  * **Evolving Party Columns:** Maryland added and retired minor parties across election cycles (`LIB`, `GRN`, `WCP`, `CONST`/`CONS`, `REF`, `POP`, `AME`), while Unaffiliated voters transitioned from `DEC and OTHER` / `DECLINE` to `UNAF` and `UNA`.
* **Solution:** Normalized punctuation and mapped all county aliases to 24 canonical jurisdiction names plus `STATEWIDE TOTAL`. Mapped every historical party header into a unified 13-party schema (`DEM`, `REP`, `UNA`, `LIB`, `GRN`, `WCP`, `CONST`, `REF`, `POP`, `AME`, `UNA_OTH`, `OTH`, `TOTAL`), defaulting non-existent minor parties in a given era to `0`.

### 4. Rotated Pages & Custom CID Glyph Ciphers (`MSR-2025_04` & `MSR-2026_01`)
* **Challenge:** Two recent reports (`MSR-2025_04.pdf` and `MSR-2026_01.pdf`) were exported in rotated landscape orientation using custom subset fonts without a standard Unicode `ToUnicode` map. Text extraction produced raw glyph IDs (`(cid:28)`, `(cid:29)`, etc.) with characters stored in reverse order (`[::-1]`), and tiny 6-pt rotated text degraded standard OCR accuracy.
* **Solution:** Verified that the PDF text layer preserved an exact, lossless 1-to-1 glyph substitution cipher. Using ground-truth verification from Allegany County's row, reconstructed the exact 11-token cipher dictionary (`0–9` and `,`) for both files and decoded all 25 rows (`24 counties + Statewide Total`) mathematically with zero OCR approximation.

### 5. Automated Cross-Row Math Auditing
* **Challenge:** Silent row drops (such as a county name variant failing to match) can distort statewide aggregations without throwing Python exceptions.
* **Solution:** Built an automated reconciliation check comparing the sum of all 24 county rows against the reported `STATEWIDE TOTAL` row for every month. Across all **322 months**, **321 months reconciled to the exact single voter** (`0` discrepancy), isolating a single 200-voter addition discrepancy inside the State Board of Elections' original September 2001 PDF (`Reported: 2,658,035` vs. `County Sum: 2,657,835`).

---

## Final Dataset Schema (`md_county_monthly_registration.csv`)
* **Grain:** 1 row per `report_date` × `county` (`322 months × 25 rows = 8,050 rows`)
* **Columns (`35`):**
  * `report_date`, `year`, `month`, `county`
  * `address_changes`, `name_changes`
  * `party_from_[PARTY]` (`13` columns tracking monthly party affiliation switches)
  * `active_[PARTY]` (`13` columns tracking month-end active registered voters)
  * `conf_mailing`, `inactive`, `source_file`
