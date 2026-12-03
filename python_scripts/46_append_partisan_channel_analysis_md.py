#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 16:15:58 2026

@author: linuxlaptop
"""

import os

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
MD_PATH = os.path.join(BASE_DIR, "REGISTRATION_CHANNELS_ANALYSIS.md")

appendix_md = """
---

## 4. Partisan Composition Across Registration Channels (`DEM`, `REP`, `UNA`)

Breaking down new registration transactions by party reveals distinct partisan profiles across onboarding methods. Comparing both the **full 26-year window (`2000–2026`)** and the **modern multi-channel era (`2016–2026`)** highlights how automatic, digital, and election-window channels attract different segments of the electorate.

### A. Full 26-Year Window (`Jan 2000 – Nov 2026`)

| Registration Channel | Total Regs | DEM (%) | REP (%) | UNA (%) | Minor (%) | DEM − REP Margin |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **MVA (Motor Vehicle Admin.)** | 3,976,532 | 47.7% | 20.8% | **29.1%** | 2.3% | +27.0 pp |
| **By Mail (Paper & NVRA)** | 1,128,757 | 53.7% | 23.1% | 20.6% | 2.5% | +30.5 pp |
| **Other (Agencies, Drives, In-Person)** | 981,903 | **58.1%** | 17.8% | 21.0% | 3.1% | **+40.3 pp** |
| **Online Registration** | 418,733 | 52.9% | 20.3% | 24.6% | 2.2% | +32.7 pp |
| **County-to-County Transfer** | 249,190 | 53.4% | **27.1%** | 15.4% | 4.1% | +26.3 pp |
| **ERIC Report** | 160,599 | 56.0% | 18.2% | 23.6% | 2.2% | +37.8 pp |
| **Same-Day Registration** | 73,149 | 51.4% | 26.1% | 21.0% | 1.6% | +25.3 pp |

### B. Modern Multi-Channel Era (`Jan 2016 – Nov 2026`)

| Registration Channel | Total Regs | DEM (%) | REP (%) | UNA (%) | Minor (%) | DEM − REP Margin |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **MVA (Motor Vehicle Admin.)** | 2,058,662 | 47.9% | 18.4% | **31.5%** | 2.3% | +29.5 pp |
| **Other (Agencies, Drives, In-Person)** | 372,322 | **57.8%** | 14.8% | 24.3% | 3.1% | **+43.1 pp** |
| **Online Registration** | 325,082 | 53.6% | 19.9% | 24.3% | 2.2% | +33.6 pp |
| **ERIC Report** | 160,599 | 56.0% | 18.2% | 23.6% | 2.2% | +37.8 pp |
| **By Mail (Paper & NVRA)** | 146,440 | 57.4% | 20.8% | 19.7% | 2.1% | +36.6 pp |
| **Same-Day Registration** | 73,149 | 51.4% | **26.1%** | 21.0% | 1.6% | +25.3 pp |
| **County-to-County Transfer** | 1,090 | 54.6% | 27.2% | 13.9% | 4.2% | +27.3 pp |

### C. Key Partisan Channel Insights

1. **MVA Drives Unaffiliated Registration Growth:** In the modern era (`2016–2026`), **31.5%** of all MVA registrations were Unaffiliated—more than 7 percentage points higher than Online Registration (`24.3%`) and 10.5 percentage points higher than Same-Day Registration (`21.0%`). Because MVA represents over half of all new registrations, it is the primary engine behind Maryland's expanding Unaffiliated bloc.
2. **Same-Day Registration Attracts the Highest Republican Share:** Among active modern channels, **Same-Day Registration** has the highest Republican share (**26.1%**) and the narrowest major-party registration margin (**+25.3 pp**), outpacing MVA's modern Republican share (`18.4%`) by **7.7 percentage points**.
3. **Online Registration Mirrors Overall Electorate Growth:** Online registrants (`53.6% DEM`, `19.9% REP`, `24.3% UNA`) sit squarely between MVA's high-Unaffiliated profile and By Mail's higher-Democratic profile (`57.4% DEM`).
4. **Agencies and ERIC Skew Most Strongly Democratic:** Social-service/agency channels (`+43.1 pp` DEM margin) and `ERIC Report` updates (`+37.8 pp` DEM margin) record the widest Democratic registration advantages.

* **Partisan Channel Visualization:** `output_png/md_partisan_mix_by_channel.png` (generated via `python_scripts/45_analyze_partisan_mix_by_channel.py`).
"""

with open(MD_PATH, "r", encoding="utf-8") as f:
    existing_md = f.read()

if "4. Partisan Composition Across Registration Channels" not in existing_md:
    with open(MD_PATH, "w", encoding="utf-8") as f:
        f.write(existing_md.rstrip() + "\n" + appendix_md.strip() + "\n")
    print(f"Successfully appended Section 4 to: {MD_PATH}")
else:
    print("Section 4 already exists in REGISTRATION_CHANNELS_ANALYSIS.md.")
