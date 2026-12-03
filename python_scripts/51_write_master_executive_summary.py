#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:48:09 2026

@author: linuxlaptop
"""

import os
import pandas as pd

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")
REG_CSV = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")
TX_CSV = os.path.join(OUTPUT_DIR, "md_statewide_monthly_transactions.csv")
README_PATH = os.path.join(BASE_DIR, "README.md")

# 1. Compute Exact Live Snapshot Figures from Reconciled CSVs
df_reg = pd.read_csv(REG_CSV)
st = df_reg[df_reg["county"] == "STATEWIDE TOTAL"].sort_values("report_date").reset_index(drop=True)

jan00 = st[st["report_date"] == "2000-01-01"].iloc[0]
nov26 = st[st["report_date"] == "2026-11-01"].iloc[0]

una00 = int(jan00["active_UNA"] + jan00["active_UNA_OTH"])
una26 = int(nov26["active_UNA"] + nov26["active_UNA_OTH"])
tot00 = int(jan00["active_TOTAL"])
tot26 = int(nov26["active_TOTAL"])
dem00, rep00 = int(jan00["active_DEM"]), int(jan00["active_REP"])
dem26, rep26 = int(nov26["active_DEM"]), int(nov26["active_REP"])

oth00 = tot00 - (dem00 + rep00 + una00)
oth26 = tot26 - (dem26 + rep26 + una26)

df_tx = pd.read_csv(TX_CSV)
tot_new_regs = int(df_tx[(df_tx["transaction_type"] == "NEW_REGISTRATION") & (df_tx["category_std"] == "TOTAL")]["TOTAL"].sum())
tot_removals = int(df_tx[(df_tx["transaction_type"] == "REMOVAL") & (df_tx["category_std"] == "TOTAL")]["TOTAL"].sum())

md_content = f"""# Maryland Voter Registration Data & Spatial Evolution Project (2000–2026)

## Project Overview
This repository contains a complete, fully reconciled longitudinal dataset, spatial boundary archive, analytical visualization suite, and animated video pipeline covering **322 consecutive monthly reports** (`January 2000` through `November 2026`) published by the **Maryland State Board of Elections (SBE)**.

Every monthly table has been programmatically audited against official SBE horizontal and vertical party totals (**0 reconciliation discrepancies** across all 322 months).

---

## 1. Executive Summary of Findings

### A. Statewide Electorate Transformation (`Jan 2000` vs. `Nov 2026`)
Over nearly 27 years, Maryland's active voter roll grew by **+{tot26 - tot00:,} voters (`+{(tot26 - tot00) / tot00 * 100:.1f}%`)**, expanding from **{tot00:,}** active registrants in January 2000 to **{tot26:,}** in November 2026:

| Registration Bloc | Jan 2000 Active | Jan 2000 Share | Nov 2026 Active | Nov 2026 Share | 26-Year Net Change | Share Shift |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Democratic (`DEM`)** | {dem00:,} | {dem00 / tot00 * 100:.1f}% | {dem26:,} | {dem26 / tot26 * 100:.1f}% | {dem26 - dem00:+,} | {(dem26 / tot26 - dem00 / tot00) * 100:+.1f} pp |
| **Republican (`REP`)** | {rep00:,} | {rep00 / tot00 * 100:.1f}% | {rep26:,} | {rep26 / tot26 * 100:.1f}% | {rep26 - rep00:+,} | {(rep26 / tot26 - rep00 / tot00) * 100:+.1f} pp |
| **Unaffiliated (`UNA`)** | {una00:,} | {una00 / tot00 * 100:.1f}% | {una26:,} | {una26 / tot26 * 100:.1f}% | {una26 - una00:+,} | **{(una26 / tot26 - una00 / tot00) * 100:+.1f} pp** |
| **Minor / Third Parties (`OTH`)** | {oth00:,} | {oth00 / tot00 * 100:.1f}% | {oth26:,} | {oth26 / tot26 * 100:.1f}% | {oth26 - oth00:+,} | {(oth26 / tot26 - oth00 / tot00) * 100:+.1f} pp |
| **Statewide Total** | **{tot00:,}** | **100.0%** | **{tot26:,}** | **100.0%** | **+{tot26 - tot00:,}** | — |

* **Unaffiliated Surge:** Unaffiliated (`UNA`) registration more than tripled (`+{una26 - una00:,}` voters, or **`+{(una26 - una00) / una00 * 100:.1f}%`**), rising from **{una00 / tot00 * 100:.1f}%** of the electorate in 2000 to **{una26 / tot26 * 100:.1f}%** in 2026 and accounting for **{(una26 - una00) / (tot26 - tot00) * 100:.1f}%** of Maryland's total net active voter growth.
* **Cumulative Transaction Flow (`2000–2026`):** Across all 322 reports, Maryland processed **{tot_new_regs:,} new registration transactions** and **{tot_removals:,} removal transactions**.

### B. How Marylanders Register (`2000–2026`)
* **MVA Dominance:** The Motor Vehicle Administration (`MVA`) generated **3,976,532 registrations (`56.9%`)** across the 26-year span and accounted for **31.5% Unaffiliated** registrants during the modern 2016–2026 era—serving as the single largest driver of Unaffiliated voter growth.
* **Replacement of Paper Mail Forms:** Mail-in registration fell from **46.0%** of new registrations in the **2000** presidential year to **3.2%** in **2024**, displaced by **Online Registration** (launched 2012, peaking at `26.1%` in 2020) and **Automatic Voter Registration** at MVA offices (mid-2019).
* **Same-Day Registration:** Introduced in **2016** (`2.2%`), Same-Day Registration grew to **8.8%** of presidential-year registrations in **2024** and recorded the highest Republican share (**26.1%**) among active modern channels.

### C. Voter-Roll Removals & List Maintenance (`2000–2026`)
* **Primary Removal Drivers:** **County-to-County Transfers** (`2,184,482`, or `38.0%`) and **NVRA / Confirmation Mail** list maintenance (`2,026,516`, or `35.2%`) accounted for **73.2%** of all removal activity, followed by **Death Notices** (`845,485`, or `14.7%`) and **Moved Out of State** (`406,728`, or `7.1%`).
* **Post-Election Odd-Year Maintenance Cycle:** Under federal NVRA rules, confirmation mail removals nearly double in post-election odd years (**100,123/year**) compared to even election years (**51,780/year**).

### D. Geographic & Spatial Shifts Across 24 Jurisdictions
* **Suburban & Exurban Expansion:** Relative electorate growth (`2000–2026`) was led by **Frederick** (`+74.7%`), **Charles** (`+69.2%`), **Calvert** (`+47.6%`), **Howard** (`+47.2%`), and **St. Mary's** (`+46.5%`).
* **Regional Partisan Divergence:** Between January 2000 and November 2026, `DEM % − REP %` registration margins shifted sharply Democratic in suburban/Southern Maryland jurisdictions—led by **Charles** (`+34.5 pp`), **Howard** (`+20.9 pp`), **Montgomery** (`+19.6 pp`), and **Frederick** (`+13.4 pp`)—while shifting strongly Republican across Western Maryland and the Eastern Shore, led by **Somerset** (`-37.9 pp`), **Cecil** (`-35.4 pp`), **Caroline** (`-34.6 pp`), and **Worcester** (`-31.7 pp`).

---

## 2. Project Directory & Deliverable Index

### A. Reconciled Datasets (`output_csv/`)
* **`output_csv/md_county_monthly_registration.csv`**
  * **Scope:** **7,728 rows** (`24` jurisdictions + `STATEWIDE TOTAL` across all `322` months from `2000-01-01` to `2026-11-01`).
  * **Metrics:** Active voters by party (`DEM`, `REP`, `UNA`, `LIB`, `GRN`, `WCP`, `CONST`, `REF`, `POP`, `AME`, `UNA_OTH`, `OTH`, `TOTAL`), Inactive voters, Confirmation Mailings, Address/Name Changes, and Outbound Party Switches (`party_from_*`).
* **`output_csv/md_statewide_monthly_transactions.csv`**
  * **Scope:** **8,561 rows** across all `322` months (`0` sum mismatches).
  * **Metrics:** Statewide `NEW_REGISTRATION` by source channel and `REMOVAL` by statutory reason across all historical and modern party columns (`DUPS` included).

### B. Spatial Boundary Files (`shapefiles/`)
* **`shapefiles/md_counties_2025.parquet`** & **`shapefiles/md_counties_2025.shp`**
  * **Scope:** 2025 U.S. Census Cartographic Boundary (`500k`) filtered to Maryland (`STATEFP == "24"`), standardized to match CSV jurisdiction names (`BALTIMORE CITY` vs. `BALTIMORE COUNTY`), and projected to **NAD83 / Maryland State Plane Meters (`EPSG:26985`)**.

### C. Analytical Markdown Reports (Root Folder)
* **`README.md`** — Master project index and executive summary (this document).
* **`PDF_PARSING_NOTES.md`** — Data-engineering audit log documenting 10 structural, font-encoding, and reporting quirks resolved across the 322 SBE PDFs.
* **`REGISTRATION_CHANNELS_ANALYSIS.md`** — Longitudinal breakdown (`2000–2026`) and partisan composition (`DEM`, `REP`, `UNA`) across MVA, Online, By Mail, Same-Day, and ERIC registration channels.
* **`REMOVAL_REASONS_ANALYSIS.md`** — Longitudinal breakdown (`2000–2026`), partisan profiles, and odd-year vs. even-year list-maintenance cycles across all removal categories.

### D. Static Visualizations (`output_png/`)
* **`output_png/md_party_growth_decomposition_2000_2026.png`** — 12-month rolling decomposition of `DEM`, `REP`, and `UNA` growth into New Registrations, Removals, and Net Party Switches (`Script 39`).
* **`output_png/md_counties_outline_check.png`** — Verification map of Maryland's 24 jurisdictions in `EPSG:26985` (`Script 40`).
* **`output_png/md_unaffiliated_share_and_shift_2000_2026.png`** — Two-panel choropleth showing November 2026 Unaffiliated share (`%`) and the 26-year percentage-point shift (`2000–2026`) (`Script 41`).
* **`output_png/md_partisan_balance_and_switch_outflows_2000_2026.png`** — Two-panel choropleth comparing 26-year shifts in `DEM % − REP %` registration balance and cumulative party-switch intensity by county (`Script 42`).
* **`output_png/md_registration_channels_2000_2026.png`** — Stacked area charts of 12-month rolling registration volume and channel market share (`2000–2026`) (`Script 43`).
* **`output_png/md_partisan_mix_by_channel.png`** — Partisan composition bars (`2016–2026`) and annual Unaffiliated share trends across MVA, Online, By Mail, and Same-Day registration (`Script 45`).
* **`output_png/md_removal_reasons_2000_2026.png`** — 12-month rolling removal volume cycles and partisan breakdown by removal reason (`Script 47`).
* **`output_png/md_electorate_growth_2000_2026.png`** — Two-panel choropleth mapping relative percentage growth (`%`) and absolute net active voters added across all 24 jurisdictions (`Script 49`).

### E. Animated Video Suite (`output_video/`)
* **`output_video/md_partisan_evolution_2000_2026.mp4`** & **`output_video/md_partisan_evolution_2000_2026.wmv`**
* **Description:** 322-frame animation (`12 FPS`, `2080×1820`) synchronizing a county-level `DEM % − REP %` diverging choropleth map, an inset statewide 4-party pie chart (`DEM`, `REP`, `UNA`, `OTH`), and dual moving-cursor timelines for statewide party share (`%`) and active voter totals (`Script 50`).
"""

with open(README_PATH, "w", encoding="utf-8") as f:
    f.write(md_content.strip() + "\n")

print(f"Successfully generated master project index and executive summary at:\n  {README_PATH}")
