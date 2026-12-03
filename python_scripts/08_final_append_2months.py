#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 17:08:59 2026

@author: linuxlaptop
"""

import os
import re
import pandas as pd
import pdfplumber

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")
CSV_PATH = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")

df_main = pd.read_csv(CSV_PATH)
df_main = df_main[~df_main["report_date"].isin(["2025-04-01", "2026-01-01"])].copy()

CANONICAL_ORDER = [
    "ALLEGANY", "ANNE ARUNDEL", "BALTIMORE CITY", "BALTIMORE COUNTY",
    "CALVERT", "CAROLINE", "CARROLL", "CECIL", "CHARLES", "DORCHESTER",
    "FREDERICK", "GARRETT", "HARFORD", "HOWARD", "KENT", "MONTGOMERY",
    "PRINCE GEORGE'S", "QUEEN ANNE'S", "ST. MARY'S", "SOMERSET",
    "TALBOT", "WASHINGTON", "WICOMICO", "WORCESTER", "STATEWIDE TOTAL"
]

# Exact field order of the 18 lines inside each county block
FIELD_ORDER = [
    "inactive",
    "conf_mailing",
    "active_TOTAL",
    "active_OTH",
    "active_UNA",
    "active_WCP",
    "active_GRN",
    "active_REP",
    "active_DEM",
    "party_from_TOTAL",
    "party_from_OTH",
    "party_from_UNA",
    "party_from_WCP",
    "party_from_GRN",
    "party_from_REP",
    "party_from_DEM",
    "name_changes",
    "address_changes",
]

# Human-verified Allegany rows (left-to-right table order -> reversed to match FIELD_ORDER)
ALLEGANY_GROUND_TRUTH = {
    "MSR-2025_04.pdf": list(reversed([
        "118", "77", "19", "11", "0", "1", "21", "9", "61",
        "10,814", "23,713", "56", "54", "9,125", "772", "44,534", "43", "2,862"
    ])),
    "MSR-2026_01.pdf": list(reversed([
        "180", "89", "33", "26", "0", "0", "15", "6", "80",
        "10768", "23744", "62", "76", "9470", "755", "44,875", "34", "2529"
    ])),
}


def tokenize_reversed(s):
    """Split raw PDF glyph string into tokens and reverse order (glyphs are stored backwards)."""
    return list(reversed(re.findall(r"\(cid:\d+\)|.", s)))


def extract_blocks_dynamic(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        lines = (pdf.pages[0].extract_text() or "").splitlines()

    start_idx = next(i for i, l in enumerate(lines) if l.startswith("31<:<"))
    body = lines[start_idx:]

    num_glyphs = {tok for vl in body[1:19] for tok in tokenize_reversed(vl)}

    numeric_groups = []
    curr = []
    for line in body:
        toks = tokenize_reversed(line)
        if toks and all(t in num_glyphs for t in toks):
            curr.append(line)
        else:
            if curr:
                numeric_groups.append(curr)
                curr = []
    if curr:
        numeric_groups.append(curr)

    assert len(numeric_groups) == 25, f"Expected 25 county groups, found {len(numeric_groups)}"
    for i, grp in enumerate(numeric_groups):
        assert len(grp) == 18, f"Group {i} ({CANONICAL_ORDER[i]}) has {len(grp)} lines instead of 18"

    return list(zip(CANONICAL_ORDER, numeric_groups))


def build_exact_cipher_from_allegany(allegany_glyph_lines, truth_strings):
    gmap = {}
    for g_line, truth_str in zip(allegany_glyph_lines, truth_strings):
        g_toks = tokenize_reversed(g_line)
        assert len(g_toks) == len(truth_str), f"Length mismatch: {g_line} vs {truth_str}"
        for gt, ch in zip(g_toks, truth_str):
            if gt in gmap:
                assert gmap[gt] == ch, f"Conflicting map for {gt}: {gmap[gt]} vs {ch}"
            gmap[gt] = ch
    return gmap


new_rows = []
jobs = [
    ("MSR-2025_04.pdf", 2025, 4, "2025-04-01"),
    ("MSR-2026_01.pdf", 2026, 1, "2026-01-01"),
]

for fname, yr, mo, r_date in jobs:
    print(f"Decoding {fname} using verified Allegany cipher...")
    fpath = os.path.join(DATA_DIR, fname)
    blocks = extract_blocks_dynamic(fpath)
    gmap = build_exact_cipher_from_allegany(blocks[0][1], ALLEGANY_GROUND_TRUTH[fname])
    print("  Verified cipher map:", {k: v for k, v in sorted(gmap.items(), key=lambda x: x[1])})

    for county_name, vlines in blocks:
        rec = {
            "report_date": r_date,
            "year": yr,
            "month": mo,
            "county": county_name,
            "source_file": fname,
        }
        for field_name, raw_val in zip(FIELD_ORDER, vlines):
            decoded_str = "".join(gmap[t] for t in tokenize_reversed(raw_val))
            rec[field_name] = int(decoded_str.replace(",", ""))
        new_rows.append(rec)

df_new = pd.DataFrame(new_rows)
for col in df_main.columns:
    if col not in df_new.columns:
        df_new[col] = 0
df_new = df_new[df_main.columns]

# Combine all 322 months, sort cleanly, and write final CSV
df_combined = pd.concat([df_main, df_new], ignore_index=True)
df_combined = df_combined.sort_values(["report_date", "county"]).reset_index(drop=True)
df_combined.to_csv(CSV_PATH, index=False)

# Final Math Audit across ALL 322 months
counties_only = df_combined[df_combined["county"] != "STATEWIDE TOTAL"]
totals_only = df_combined[df_combined["county"] == "STATEWIDE TOTAL"].set_index("report_date")
county_sums = counties_only.groupby("report_date")["active_TOTAL"].sum()

mismatches = []
for r_date, rep_tot in totals_only["active_TOTAL"].items():
    calc_tot = county_sums.get(r_date, 0)
    if rep_tot != calc_tot:
        mismatches.append((r_date, rep_tot, calc_tot))

print("\n=== FINAL COMPLETE DATASET SUMMARY ===")
print(f"Total months in CSV:            {df_combined['report_date'].nunique()} / 322")
print(f"Total rows in CSV:              {len(df_combined):,} (322 months x 25 rows)")
print(f"County-sum vs Total mismatches: {len(mismatches)}")
for m in mismatches:
    print(f"  - {m[0]}: Reported={m[1]:,} vs Sum={m[2]:,}")
print(f"Saved cleanly to:               {CSV_PATH}")
