#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:13:11 2026

@author: linuxlaptop
"""

import os

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
MD_PATH = os.path.join(BASE_DIR, "REGISTRATION_CHANNELS_ANALYSIS.md")

md_content = """# Maryland Voter Registration Channels Analysis (2000–2026)

## Executive Summary
Across **322 monthly reports** from the Maryland State Board of Elections (`January 2000` through `November 2026`), Maryland recorded **6,988,863 cumulative new voter registration transactions**. Over this 26-year period, voter onboarding shifted decisively from paper mail-in applications to **Motor Vehicle Administration (MVA)** transactions, **Online Registration**, and **Same-Day Registration**.

* **MVA Dominance:** The Motor Vehicle Administration accounted for **3,976,532 registrations (`56.9%`)** across all 26 years, serving as Maryland's primary registration engine.
* **Decline of Paper Mail-In Forms:** Mail-in registrations (`By Mail` and `NVRA By Mail`) fell from **46.0%** of all new registrations in the **2000** presidential election year to **3.2%** in **2024**.
* **Digital & Election-Day Expansion:** Following the launch of Maryland's online portal in **2012** and Same-Day Registration in **2016**, digital and in-person election-window channels grew to represent more than one-fifth (**21.0%**) of all presidential-year registrations by **2024**.

---

## 1. Cumulative Registration Volume by Channel (Jan 2000 – Nov 2026)

| Registration Channel | Cumulative Registrations | Share of 26-Year Total | Notes & Scope |
| :--- | ---: | ---: | :--- |
| **MVA (Motor Vehicle Admin.)** | 3,976,532 | **56.9%** | Driver's license & ID transactions; expanded via Automatic Voter Registration (2019). |
| **By Mail (Paper & NVRA)** | 1,128,757 | **16.2%** | Traditional paper applications and NVRA mail-in forms. |
| **Other (Agencies, Drives, In-Person)** | 981,903 | **14.0%** | Designated state agencies, social services, high school drives, in-person board filings, and `OTHER MEANS`. |
| **Online Registration** | 418,733 | **6.0%** | Launched in July 2012; peaked in share during the 2020 cycle. |
| **County-to-County Transfer** | 249,190 | **3.6%** | Inter-county transfers (`FROM ANOTHER BOARD`) recorded in early/mid-2000s reporting eras. |
| **ERIC Report** | 160,599 | **2.3%** | Electronic Registration Information Center cross-state/agency updates (`2024–2026`). |
| **Same-Day Registration** | 73,149 | **1.0%** | Early Voting and Election Day registration introduced in 2016. |
| **Total (2000–2026)** | **6,988,863** | **100.0%** | Reconciled across all 322 monthly SBE reports (`0` sum mismatches). |

---

## 2. Presidential Election Cycle Evolution (`2000` vs. `2024`)

Comparing annual channel shares across the seven presidential election years in the dataset highlights how statutory reforms and technology reshaped voter registration:

| Presidential Year | MVA (%) | Online Reg. (%) | By Mail / NVRA (%) | County Transfer (%) | Same-Day Reg. (%) | ERIC Report (%) | Other / Agencies (%) |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **2000** | 31.5% | 0.0% | **46.0%** | 0.0% | 0.0% | 0.0% | 22.5% |
| **2004** | 23.9% | 0.0% | **40.4%** | 16.5% | 0.0% | 0.0% | 19.2% |
| **2008** | 34.8% | 0.0% | **40.9%** | 3.2% | 0.0% | 0.0% | 21.1% |
| **2012** | **46.0%** | 15.9% | 22.7% | 0.3% | 0.0% | 0.0% | 15.2% |
| **2016** | **53.2%** | 22.1% | 7.9% | 0.1% | 2.2% | 0.0% | 14.5% |
| **2020** | **41.0%** | **26.1%** | 7.0% | 0.0% | 4.6% | 0.0% | 21.2% |
| **2024** | **53.2%** | 12.2% | 3.2% | 0.0% | **8.8%** | **5.2%** | 17.4% |

---

## 3. Structural Takeaways

1. **Structural Replacement of Paper Mail-In Applications:** Between 2000 and 2024, mail-in registration fell by **42.8 percentage points** (`46.0%` to `3.2%`), displaced first by Online Registration after 2012 and later by Automatic Voter Registration at MVA offices after 2019.
2. **Pandemic Substitution Effect in 2020:** When COVID-19 restrictions curtailed in-person MVA visits during 2020, MVA's share temporarily dipped from `53.2%` (2016) to `41.0%` (2020), while Online Registration surged to an all-time high of **26.1%**.
3. **Rapid Adoption of Same-Day Registration:** Since its debut in 2016 (`2.2%`), Same-Day Registration doubled in 2020 (`4.6%`) and nearly doubled again in 2024 (`8.8%`), reflecting concentrated voter registration during Early Voting and Election Day.
4. **ERIC Integration in Recent Cycles:** Electronic Registration Information Center (`ERIC Report`) transactions accounted for **5.2%** of new registration records in 2024 (`160,599` cumulative transactions), reflecting modernized cross-state voter-roll maintenance.

---

## Data Source & Methodology
* **Source Dataset:** `output_csv/md_statewide_monthly_transactions.csv` (compiled from Maryland State Board of Elections Monthly Statistical Reports, `MSR-2000_01.pdf` through `MSR-2026_11.pdf`).
* **Visualization Output:** `output_png/md_registration_channels_2000_2026.png` (generated via `python_scripts/43_analyze_registration_channels.py`).
"""

with open(MD_PATH, "w", encoding="utf-8") as f:
    f.write(md_content.strip() + "\n")

print(f"Saved registration channels analysis to: {MD_PATH}")
