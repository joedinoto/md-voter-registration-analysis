#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 16:17:30 2026

@author: linuxlaptop
"""

import glob
import os
import re
import pandas as pd
import pdfplumber

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")

# Canonical list of Maryland's 24 jurisdictions + TOTAL
CANONICAL_COUNTIES = {
    "ALLEGANY": "ALLEGANY",
    "ANNE ARUNDEL": "ANNE ARUNDEL",
    "BALTIMORE CITY": "BALTIMORE CITY",
    "BALTIMORE CO.": "BALTIMORE COUNTY",
    "BALTIMORE COUNTY": "BALTIMORE COUNTY",
    "CALVERT": "CALVERT",
    "CAROLINE": "CAROLINE",
    "CARROLL": "CARROLL",
    "CECIL": "CECIL",
    "CHARLES": "CHARLES",
    "DORCHESTER": "DORCHESTER",
    "FREDERICK": "FREDERICK",
    "GARRETT": "GARRETT",
    "HARFORD": "HARFORD",
    "HOWARD": "HOWARD",
    "KENT": "KENT",
    "MONTGOMERY": "MONTGOMERY",
    "PRINCE GEORGE'S": "PRINCE GEORGE'S",
    "PRINCE GEORGES": "PRINCE GEORGE'S",
    "QUEEN ANNE'S": "QUEEN ANNE'S",
    "QUEEN ANNES": "QUEEN ANNE'S",
    "ST. MARY'S": "ST. MARY'S",
    "ST MARY'S": "ST. MARY'S",
    "ST MARYS": "ST. MARY'S",
    "SOMERSET": "SOMERSET",
    "TALBOT": "TALBOT",
    "WASHINGTON": "WASHINGTON",
    "WICOMICO": "WICOMICO",
    "WORCESTER": "WORCESTER",
    "TOTAL": "STATEWIDE TOTAL",
    "STATEWIDE TOTAL": "STATEWIDE TOTAL",
}

# Normalize historical party abbreviations to standard codes
PARTY_MAP = {
    "DEM": "DEM",
    "REP": "REP",
    "LIB": "LIB",
    "GRN": "GRN",
    "WCP": "WCP",
    "CONST": "CONST",
    "CONS": "CONST",
    "REF": "REF",
    "POP": "POP",
    "AME": "AME",
    "UNA": "UNA",
    "UNAF": "UNA",
    "DECLINE": "UNA",
    "DEC": "UNA",
    "DEC AND OTHER": "UNA_OTH",
    "DEC AND OTHERS": "UNA_OTH",
    "DEC/OTH": "UNA_OTH",
    "OTH": "OTH",
    "OTHER": "OTH",
    "OTHERS": "OTH",
    "TOTAL": "TOTAL",
}

ALL_PARTIES = ["DEM", "REP", "UNA", "LIB", "GRN", "WCP", "CONST", "REF", "POP", "AME", "UNA_OTH", "OTH", "TOTAL"]


def clean_int(val):
    if val is None:
        return 0
    s = re.sub(r"[^\d-]", "", str(val))
    return int(s) if s not in ("", "-") else 0


def parse_county_page(page):
    """Extract the county-level registration table from a pdfplumber page."""
    tables = page.extract_tables()
    if not tables:
        return None

    # Find the table containing ALLEGANY and WORCESTER
    target_table = None
    for tbl in tables:
        flat_text = " ".join(" ".join(str(c or "") for c in row) for row in tbl).upper()
        if "ALLEGANY" in flat_text and "WORCESTER" in flat_text:
            target_table = tbl
            break

    if not target_table:
        return None

    # Locate the party sub-header row (contains DEM and REP twice: once for Party From, once for Active)
    header_idx = None
    for idx, row in enumerate(target_table):
        cells = [re.sub(r"\s+", " ", str(c or "")).strip().upper() for c in row]
        if cells.count("DEM") >= 2 and cells.count("REP") >= 2:
            header_idx = idx
            break

    if header_idx is None:
        return None

    raw_headers = [re.sub(r"\s+", " ", str(c or "")).strip().upper() for c in target_table[header_idx]]

    # Find indices of the two DEM columns to split 'party_from' vs 'active' sections
    dem_indices = [i for i, h in enumerate(raw_headers) if h == "DEM"]
    first_dem = dem_indices[0]
    second_dem = dem_indices[1]

    # Map column index -> standardized field name
    col_mapping = {}
    for col_i, h in enumerate(raw_headers):
        if col_i < first_dem:
            if "ADDR" in h:
                col_mapping[col_i] = "address_changes"
            elif "NAME" in h:
                col_mapping[col_i] = "name_changes"
        elif first_dem <= col_i < second_dem:
            p_code = PARTY_MAP.get(h)
            if p_code:
                col_mapping[col_i] = f"party_from_{p_code}"
        else:
            p_code = PARTY_MAP.get(h)
            if p_code and f"active_{p_code}" not in col_mapping.values():
                col_mapping[col_i] = f"active_{p_code}"
            elif "CONF" in h or "MAIL" in h:
                col_mapping[col_i] = "conf_mailing"
            elif "INACT" in h:
                col_mapping[col_i] = "inactive"

    # Check if CONF MAILING / INACTIVE headers were on a separate header row above or below
    for adj_idx in range(max(0, header_idx - 2), min(len(target_table), header_idx + 2)):
        if adj_idx == header_idx:
            continue
        adj_row = [re.sub(r"\s+", " ", str(c or "")).strip().upper() for c in target_table[adj_idx]]
        for col_i, h in enumerate(adj_row):
            if col_i > second_dem and col_i not in col_mapping:
                if "CONF" in h or "MAIL" in h:
                    col_mapping[col_i] = "conf_mailing"
                elif "INACT" in h:
                    col_mapping[col_i] = "inactive"

    # Extract county rows
    parsed_rows = []
    for row in target_table[header_idx + 1:]:
        if not row:
            continue
        county_raw = re.sub(r"\s+", " ", str(row[0] or "")).strip().upper()
        county_std = CANONICAL_COUNTIES.get(county_raw)
        if not county_std:
            continue

        record = {"county": county_std}
        for col_i, field_name in col_mapping.items():
            if col_i < len(row):
                record[field_name] = clean_int(row[col_i])

        # Fallback: if conf_mailing or inactive weren't matched by header text, grab the last 2 numeric columns
        if "inactive" not in record and len(row) >= 2:
            record["conf_mailing"] = clean_int(row[-2])
            record["inactive"] = clean_int(row[-1])

        parsed_rows.append(record)

    return parsed_rows


# Process all monthly files (filenames matching MSR-YYYY_MM.pdf)
all_files = sorted(glob.glob(os.path.join(DATA_DIR, "MSR-*_*.pdf")))
print(f"Found {len(all_files)} monthly PDF reports to parse...\n")

all_records = []
failed_files = []

for idx, filepath in enumerate(all_files, start=1):
    fname = os.path.basename(filepath)
    match = re.search(r"MSR-(\d{4})_(\d{2})", fname)
    if not match:
        failed_files.append((fname, "Filename date pattern not matched"))
        continue

    year = int(match.group(1))
    month = int(match.group(2))
    report_date = f"{year:04d}-{month:02d}-01"

    try:
        with pdfplumber.open(filepath) as pdf:
            county_rows = None
            # Check pages 1 to 3 (county table is always on page 1 or 2)
            for p_idx in range(min(3, len(pdf.pages))):
                county_rows = parse_county_page(pdf.pages[p_idx])
                if county_rows and len(county_rows) >= 24:
                    break

            if not county_rows or len(county_rows) < 24:
                failed_files.append((fname, f"Extracted only {len(county_rows) if county_rows else 0} rows"))
                continue

            for r in county_rows:
                r["year"] = year
                r["month"] = month
                r["report_date"] = report_date
                r["source_file"] = fname
                all_records.append(r)

    except Exception as e:
        failed_files.append((fname, str(e)))

    if idx % 50 == 0 or idx == len(all_files):
        print(f"Parsed {idx}/{len(all_files)} monthly files...")

# Build clean DataFrame with consistent column ordering
df_out = pd.DataFrame(all_records)

id_cols = ["report_date", "year", "month", "county"]
change_cols = ["address_changes", "name_changes"]
party_from_cols = [f"party_from_{p}" for p in ALL_PARTIES]
active_cols = [f"active_{p}" for p in ALL_PARTIES]
activity_cols = ["conf_mailing", "inactive", "source_file"]

ordered_cols = id_cols + change_cols + party_from_cols + active_cols + activity_cols
for col in ordered_cols:
    if col not in df_out.columns:
        df_out[col] = 0

df_out = df_out[ordered_cols].fillna(0)

# Cast numeric columns to integer
num_cols = change_cols + party_from_cols + active_cols + ["conf_mailing", "inactive"]
for col in num_cols:
    df_out[col] = df_out[col].astype(int)

out_csv = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")
df_out.to_csv(out_csv, index=False)

# Audit Summary
print("\n--- Extraction & Audit Summary ---")
print(f"Total monthly files processed: {len(all_files)}")
print(f"Successfully parsed months:    {df_out['report_date'].nunique()}")
print(f"Failed/flagged files:          {len(failed_files)}")
print(f"Total rows written:            {len(df_out):,}")
print(f"Output saved to:               {out_csv}")

if failed_files:
    print("\nFlagged files needing inspection:")
    for f, reason in failed_files:
        print(f" - {f}: {reason}")
