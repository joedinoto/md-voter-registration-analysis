#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 16:55:30 2026

@author: linuxlaptop
"""

import itertools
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


def tokenize(s):
    return re.findall(r"\(cid:\d+\)|.", s)


def extract_blocks_dynamic(pdf_path):
    """Group lines dynamically: every block of exactly 18 numeric lines belongs to one county."""
    with pdfplumber.open(pdf_path) as pdf:
        lines = (pdf.pages[0].extract_text() or "").splitlines()

    start_idx = next(i for i, l in enumerate(lines) if l.startswith("31<:<"))
    body = lines[start_idx:]

    # Identify the 11 numeric glyphs from Allegany's 18 value lines (lines[start_idx+1 : start_idx+19])
    num_glyphs = {tok for vl in body[1:19] for tok in tokenize(vl)}

    # Walk through body: collect contiguous runs of lines whose tokens are ALL in num_glyphs
    numeric_groups = []
    curr = []
    for line in body:
        toks = tokenize(line)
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


def solve_digit_cipher(blocks, expected_allegany_total_min, expected_allegany_total_max):
    all_glyphs = sorted({tok for _, vlines in blocks for vl in vlines for tok in tokenize(vl)})
    assert len(all_glyphs) == 11, f"Expected 11 glyphs, found {len(all_glyphs)}: {all_glyphs}"

    g_to_idx = {g: i for i, g in enumerate(all_glyphs)}
    encoded_rows = []
    for _, vlines in blocks:
        cols = [tuple(g_to_idx[t] for t in tokenize(vlines[k])) for k in range(2, 9)]
        encoded_rows.append(cols)

    comma_candidates = [
        gi for gi in range(11)
        if all(gi != col[0] for row in encoded_rows for col in row if len(col) > 0)
        and any(len(col) >= 5 and col[-4] == gi for row in encoded_rows for col in row)
    ]
    assert len(comma_candidates) == 1, f"Ambiguous comma candidates: {comma_candidates}"
    comma_idx = comma_candidates[0]
    digit_indices = [i for i in range(11) if i != comma_idx]

    alg_total_enc = encoded_rows[0][0]
    alg_parts_enc = encoded_rows[0][1:]

    valid_maps = []
    for perm in itertools.permutations("0123456789"):
        lut = [""] * 11
        lut[comma_idx] = ""
        for gi, ch in zip(digit_indices, perm):
            lut[gi] = ch

        alg_tot_str = "".join(lut[x] for x in alg_total_enc)
        if not alg_tot_str or alg_tot_str[0] == "0":
            continue
        alg_tot = int(alg_tot_str)
        if not (expected_allegany_total_min <= alg_tot <= expected_allegany_total_max):
            continue

        alg_sum = sum(int("".join(lut[x] for x in p)) for p in alg_parts_enc)
        if alg_sum != alg_tot:
            continue

        ok = True
        for row_cols in encoded_rows[1:]:
            tot = int("".join(lut[x] for x in row_cols[0]))
            parts_sum = sum(int("".join(lut[x] for x in p)) for p in row_cols[1:])
            if parts_sum != tot:
                ok = False
                break

        if ok:
            glyph_map = {all_glyphs[i]: ("," if i == comma_idx else lut[i]) for i in range(11)}
            valid_maps.append(glyph_map)

    assert len(valid_maps) == 1, f"Expected 1 unique solution, found {len(valid_maps)}"
    return valid_maps[0]


new_rows = []
jobs = [
    ("MSR-2025_04.pdf", 2025, 4, "2025-04-01", 44000, 45000),
    ("MSR-2026_01.pdf", 2026, 1, "2026-01-01", 44500, 45500),
]

for fname, yr, mo, r_date, min_tot, max_tot in jobs:
    print(f"Solving exact glyph cipher for {fname}...")
    fpath = os.path.join(DATA_DIR, fname)
    blocks = extract_blocks_dynamic(fpath)
    gmap = solve_digit_cipher(blocks, min_tot, max_tot)
    print("  Solved glyph map:", {k: v for k, v in sorted(gmap.items(), key=lambda x: x[1])})

    for county_name, vlines in blocks:
        rec = {
            "report_date": r_date,
            "year": yr,
            "month": mo,
            "county": county_name,
            "source_file": fname,
        }
        for field_name, raw_val in zip(FIELD_ORDER, vlines):
            decoded_str = "".join(gmap[t] for t in tokenize(raw_val))
            clean_num = int(decoded_str.replace(",", ""))
            rec[field_name] = clean_num
        new_rows.append(rec)

df_new = pd.DataFrame(new_rows)
for col in df_main.columns:
    if col not in df_new.columns:
        df_new[col] = 0
df_new = df_new[df_main.columns]

df_combined = pd.concat([df_main, df_new], ignore_index=True)
df_combined = df_combined.sort_values(["report_date", "county"]).reset_index(drop=True)
df_combined.to_csv(CSV_PATH, index=False)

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
print(f"Saved cleanly to:               {CSV_PATH}")
