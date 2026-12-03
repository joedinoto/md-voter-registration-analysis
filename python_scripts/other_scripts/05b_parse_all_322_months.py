#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 16:24:14 2026

@author: linuxlaptop
"""

import glob
import os
import re
import pandas as pd
import pdfplumber

# Optional OCR imports for CID-encoded PDFs (MSR-2025_04, MSR-2026_01)
try:
    import pytesseract
    from pdf2image import convert_from_path
    HAS_OCR = True
except ImportError:
    HAS_OCR = False

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")

CANONICAL_COUNTIES = {
    "ALLEGANY": "ALLEGANY",
    "ANNE ARUNDEL": "ANNE ARUNDEL",
    "BALTIMORE CITY": "BALTIMORE CITY",
    "BALT. CITY": "BALTIMORE CITY",
    "BALT CITY": "BALTIMORE CITY",
    "BALTIMORE CO.": "BALTIMORE COUNTY",
    "BALTIMORE CO": "BALTIMORE COUNTY",
    "BALTIMORE COUNTY": "BALTIMORE COUNTY",
    "BALT. CO.": "BALTIMORE COUNTY",
    "BALT. CO": "BALTIMORE COUNTY",
    "BALT CO": "BALTIMORE COUNTY",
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
    "DEC & OTHER": "UNA_OTH",
    "DEC & OTHERS": "UNA_OTH",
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


def map_headers_to_fields(raw_headers):
    """Given a list of uppercase column header strings, return {col_idx: field_name}."""
    dem_indices = [i for i, h in enumerate(raw_headers) if h == "DEM"]
    if len(dem_indices) < 2:
        return {}

    first_dem = dem_indices[0]
    second_dem = dem_indices[1]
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

    return col_mapping


def parse_from_grid_table(page):
    """Method 1: Extract using pdfplumber's grid/line table detector."""
    tables = page.extract_tables()
    if not tables:
        return None

    target_table = None
    for tbl in tables:
        flat_text = " ".join(" ".join(str(c or "") for c in row) for row in tbl).upper()
        if "ALLEGANY" in flat_text and "WORCESTER" in flat_text:
            target_table = tbl
            break

    if not target_table:
        return None

    header_idx = None
    for idx, row in enumerate(target_table):
        cells = [re.sub(r"\s+", " ", str(c or "")).strip().upper() for c in row]
        if cells.count("DEM") >= 2 and cells.count("REP") >= 2:
            header_idx = idx
            break

    if header_idx is None:
        return None

    raw_headers = [re.sub(r"\s+", " ", str(c or "")).strip().upper() for c in target_table[header_idx]]
    col_mapping = map_headers_to_fields(raw_headers)
    if not col_mapping:
        return None

    parsed_rows = []
    seen_counties = set()
    for row in target_table[header_idx + 1:]:
        if not row:
            continue
        county_raw = re.sub(r"\s+", " ", str(row[0] or "")).strip().upper()
        county_std = CANONICAL_COUNTIES.get(county_raw)
        if not county_std or county_std in seen_counties:
            continue

        record = {"county": county_std}
        for col_i, field_name in col_mapping.items():
            if col_i < len(row):
                record[field_name] = clean_int(row[col_i])

        if "inactive" not in record and len(row) >= 2:
            record["conf_mailing"] = clean_int(row[-2])
            record["inactive"] = clean_int(row[-1])

        seen_counties.add(county_std)
        parsed_rows.append(record)

    return parsed_rows if len(parsed_rows) >= 24 else None


def parse_from_text_lines(text):
    """Method 2: Fallback line-by-line parser for borderless or OCR text."""
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.splitlines() if l.strip()]

    # Find the header line containing DEM and REP twice
    header_tokens = None
    header_line_idx = None
    for idx, line in enumerate(lines):
        up = line.upper()
        # Normalize 'DEC & OTHER' and 'DEC AND OTHER' into single token 'DEC_OTH' before splitting
        norm = re.sub(r"DEC\s*(?:&|AND|/)\s*OTHERS?", "DEC_OTH", up)
        tokens = norm.split()
        if tokens.count("DEM") >= 2 and tokens.count("REP") >= 2:
            # Map DEC_OTH back to 'DEC AND OTHER'
            header_tokens = ["DEC AND OTHER" if t == "DEC_OTH" else t for t in tokens]
            header_line_idx = idx
            break

    if not header_tokens:
        return None

    # Prepend COUNTY placeholder if not present at index 0
    if header_tokens[0] != "COUNTY":
        header_tokens = ["COUNTY"] + header_tokens

    col_mapping = map_headers_to_fields(header_tokens)
    if not col_mapping:
        return None

    # Sort county names longest-first so 'BALTIMORE COUNTY' matches before 'BALTIMORE'
    sorted_county_keys = sorted(CANONICAL_COUNTIES.keys(), key=len, reverse=True)

    parsed_rows = []
    seen_counties = set()

    for line in lines[header_line_idx + 1:]:
        up = line.upper()
        matched_key = None
        for key in sorted_county_keys:
            if up.startswith(key + " "):
                matched_key = key
                break

        if not matched_key:
            continue

        county_std = CANONICAL_COUNTIES[matched_key]
        if county_std in seen_counties:
            continue

        remainder = line[len(matched_key):].strip()
        # Extract all numeric tokens (including comma-formatted integers)
        num_tokens = re.findall(r"-?[\d,]+", remainder)
        if len(num_tokens) < 10:
            continue

        # Build a synthetic row aligned with header_tokens: [county_name, val1, val2, ...]
        synthetic_row = [county_std] + num_tokens
        record = {"county": county_std}

        for col_i, field_name in col_mapping.items():
            if col_i < len(synthetic_row):
                record[field_name] = clean_int(synthetic_row[col_i])

        if "inactive" not in record and len(num_tokens) >= 2:
            record["conf_mailing"] = clean_int(num_tokens[-2])
            record["inactive"] = clean_int(num_tokens[-1])

        seen_counties.add(county_std)
        parsed_rows.append(record)

    return parsed_rows if len(parsed_rows) >= 24 else None


def ocr_pdf_page(filepath, page_num=1):
    """Render a PDF page to 300 DPI image and run Tesseract OCR."""
    if not HAS_OCR:
        return ""
    images = convert_from_path(filepath, dpi=300, first_page=page_num, last_page=page_num)
    if not images:
        return ""
    return pytesseract.image_to_string(images[0], config="--psm 6")


# Main execution loop across all 322 monthly PDFs
all_files = sorted(glob.glob(os.path.join(DATA_DIR, "MSR-*_*.pdf")))
print(f"Processing {len(all_files)} monthly PDF reports...\n")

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
            is_cid_garbled = False

            # Search all pages for the county registration table
            for p_idx, page in enumerate(pdf.pages):
                txt = page.extract_text() or ""
                if "(cid:" in txt:
                    is_cid_garbled = True
                    break

                up_txt = txt.upper()
                if "ALLEGANY" in up_txt and "WORCESTER" in up_txt:
                    # Try grid table extraction first, then text-line fallback
                    county_rows = parse_from_grid_table(page)
                    if not county_rows:
                        county_rows = parse_from_text_lines(txt)
                    if county_rows and len(county_rows) >= 24:
                        break
            # Fallback to OCR if the PDF had CID font encoding
            if (not county_rows or len(county_rows) < 24) and is_cid_garbled:
                print(f"  -> Running OCR fallback on {fname}...")
                for p_num in range(1, min(3, len(pdf.pages)) + 1):
                    ocr_txt = ocr_pdf_page(filepath, page_num=p_num)
                    county_rows = parse_from_text_lines(ocr_txt)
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
        print(f"Processed {idx}/{len(all_files)} monthly files...")

# Assemble and standardize DataFrame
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
num_cols = change_cols + party_from_cols + active_cols + ["conf_mailing", "inactive"]
for col in num_cols:
    df_out[col] = df_out[col].astype(int)

out_csv = os.path.join(OUTPUT_DIR, "md_county_monthly_registration.csv")
df_out.to_csv(out_csv, index=False)

# Built-in Math Integrity Audit (24 counties sum vs STATEWIDE TOTAL)
counties_only = df_out[df_out["county"] != "STATEWIDE TOTAL"]
totals_only = df_out[df_out["county"] == "STATEWIDE TOTAL"].set_index("report_date")
county_sums = counties_only.groupby("report_date")["active_TOTAL"].sum()

mismatches = []
for r_date, reported_total in totals_only["active_TOTAL"].items():
    calc_total = county_sums.get(r_date, 0)
    if reported_total != calc_total:
        mismatches.append((r_date, reported_total, calc_total))

print("\n--- Final Extraction & Math Audit Summary ---")
print(f"Total monthly files processed: {len(all_files)}")
print(f"Successfully parsed months:    {df_out['report_date'].nunique()}")
print(f"Failed/flagged files:          {len(failed_files)}")
print(f"Total rows written:            {len(df_out):,}")
print(f"Months with STATEWIDE TOTAL:   {len(totals_only)}")
print(f"County-sum vs Total mismatches:{len(mismatches)}")
print(f"Output saved to:               {out_csv}")

if failed_files:
    print("\nRemaining flagged files:")
    for f, reason in failed_files:
        print(f" - {f}: {reason}")

if mismatches:
    print("\nMath audit discrepancies (Date | Reported Total | Sum of 24 Counties):")
    for m in mismatches[:10]:
        print(f" - {m[0]}: Reported={m[1]:,} vs Sum={m[2]:,}")