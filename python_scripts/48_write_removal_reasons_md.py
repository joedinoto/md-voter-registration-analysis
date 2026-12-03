#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:22:30 2026

@author: linuxlaptop
"""

import os

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
MD_PATH = os.path.join(BASE_DIR, "REMOVAL_REASONS_ANALYSIS.md")

md_content = """# Maryland Voter-Roll Removal Reasons Analysis (2000–2026)

## Executive Summary
Across **322 monthly reports** from the Maryland State Board of Elections (`January 2000` through `November 2026`), Maryland recorded **5,752,374 cumulative voter-roll removal transactions**. Nearly three-quarters (**73.2%**) of all removal activity stemmed from two administrative processes: **intra-state county-to-county transfers** (`38.0%`) and **NVRA / confirmation mail list maintenance** (`35.2%`).

* **Intra-State Mobility Leads Volume:** `County-to-County Transfers` totaled **2,184,482 removals (`38.0%`)**, reflecting voters relocating across Maryland's 24 jurisdictions rather than leaving the statewide electorate.
* **Biennial Post-Election List Maintenance:** `NVRA / Confirmation Mail` removals (**2,026,516**, or **`35.2%`**) nearly double in odd-numbered post-election years (**100,123/year**) compared to even-numbered election years (**51,780/year**).
* **Distinct Partisan & Generational Profiles:** `Death Notice` removals skew strongly toward major-party registrants (`63.1% DEM`, `27.3% REP`, `8.7% UNA`), whereas `Moved Out of State` records the highest Republican share (**32.6%**) and `Voter Request` cancellations show the highest Unaffiliated share (**37.9%**).

---

## 1. Cumulative Removals by Reason & Party (`Jan 2000 – Nov 2026`)

| Removal Reason | Total Removals | Share of All Removals | DEM (%) | REP (%) | UNA (%) | Minor (%) | DEM − REP Margin |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **County-to-County Transfer** | 2,184,482 | **38.0%** | 56.2% | 22.2% | 19.9% | 1.7% | +34.1 pp |
| **NVRA / Confirmation Mail** | 2,026,516 | **35.2%** | 50.3% | 24.1% | 22.5% | 3.1% | +26.2 pp |
| **Death Notice** | 845,485 | **14.7%** | 63.1% | 27.3% | 8.7% | 0.9% | +35.8 pp |
| **Moved Out of State** | 406,728 | **7.1%** | 46.1% | **32.6%** | 19.8% | 1.5% | +13.4 pp |
| **Other (Board Action, ERIC, Incompetency)** | 135,034 | **2.3%** | 53.7% | 23.3% | 21.1% | 1.9% | +30.4 pp |
| **Duplicate Record** | 84,111 | **1.5%** | 58.9% | 22.2% | 17.1% | 1.8% | +36.7 pp |
| **Criminal Conviction** | 48,906 | **0.9%** | **65.1%** | 16.0% | 17.5% | 1.4% | **+49.1 pp** |
| **Voter Request** | 21,112 | **0.4%** | 38.6% | 21.6% | **37.9%** | 2.0% | +16.9 pp |
| **Total (2000–2026)** | **5,752,374** | **100.0%** | — | — | — | — | — |

---

## 2. Election-Year vs. Post-Election Maintenance Cycles

Comparing average annual removals between **even-numbered election years** (`14` calendar years: `2000, 2002, ..., 2026`) and **odd-numbered post-election years** (`13` calendar years: `2001, 2003, ..., 2025`) highlights federal list-maintenance timing under the National Voter Registration Act (NVRA):

| Cycle Type | County Transfer | NVRA / Conf. Mail | Death Notice | Moved Out of State | Duplicate | Criminal Conv. | Voter Request | Other | Annual Avg. Total |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Even Years (Election Years)** | **90,473** | 51,780 | 30,649 | 14,578 | 2,833 | 1,832 | 775 | 5,329 | **198,249** |
| **Odd Years (Post-Election)** | 70,604 | **100,123** | 32,031 | 15,587 | 3,419 | 1,789 | 790 | 4,648 | **228,992** |

* **Post-Election NVRA Surge (`+93.4%`):** Under federal NVRA rules, voters who fail to respond to address confirmation mailings and do not vote across two consecutive federal general elections are removed following the general election cycle—driving odd-year NVRA removals up to **100,123/year** vs. **51,780/year** in even years.
* **Election-Year Intra-State Mobility (`+28.1%`):** Conversely, `County-to-County Transfers` peak in even-numbered election years (**90,473/year** vs. **70,604/year** in odd years) as voters update their addresses ahead of primary and general election registration deadlines.

---

## 3. Structural & Demographic Takeaways

1. **Generational Partisan Footprint in Death Notices:** `Death Notice` removals (`845,485`) are only **8.7% Unaffiliated** (`63.1% DEM`, `27.3% REP`), contrasting sharply with modern MVA new registrations (`31.5% UNA`) and illustrating how generational turnover gradually shifts Maryland's electorate toward Unaffiliated status.
2. **Higher Out-Migration Share Among Republicans:** `Moved Out of State` (`406,728`) has the highest Republican share (**32.6%**) and narrowest `DEM − REP` margin (**+13.4 pp**) of any removal category—substantially higher than Republicans' share of overall active registrations.
3. **Unaffiliated Voters Lead Voluntary Cancellations:** Among `Voter Request` removals (`21,112`), Unaffiliated registrants account for **37.9%**—nearly matching Democratic requests (`38.6%`).

---

## Data Source & Visualization
* **Source Dataset:** `output_csv/md_statewide_monthly_transactions.csv` (compiled from Maryland State Board of Elections Monthly Statistical Reports, `MSR-2000_01.pdf` through `MSR-2026_11.pdf`).
* **Visualization Output:** `output_png/md_removal_reasons_2000_2026.png` (generated via `python_scripts/47_analyze_removal_reasons.py`).
"""

with open(MD_PATH, "w", encoding="utf-8") as f:
    f.write(md_content.strip() + "\n")

print(f"Saved removal reasons analysis to: {MD_PATH}")
