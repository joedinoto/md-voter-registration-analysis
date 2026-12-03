#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 09:38:08 2026

@author: linuxlaptop
"""

import glob
import itertools
import os
import re
import pandas as pd
import pdfplumber

BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")
OUT_CSV = os.path.join(OUTPUT_DIR, "md_statewide_monthly_transactions.csv")

PARTY_MAP = {
    "DEM": "DEM",
    "REP": "REP",
    "UNA": "UNA",
    "UNAF": "UNA",
    "DECLINE": "UNA",
    "DEC": "UNA",
    "DEC/OTH": "UNA_OTH",
    "DEC AND OTHER": "UNA_OTH",
    "DEC AND OTHERS": "UNA_OTH",
    "DEC & OTHER": "UNA_OTH",
    "DEC & OTHERS": "UNA_OTH",
    "LIB": "LIB",
    "GRN": "GRN",
    "BAR": "BAR",
    "NLM": "NLM",
    "WCP": "WCP",
    "CONST": "CONST",
    "CONS": "CONST",
    "REF": "REF",
    "POP": "POP",
    "AME": "AME",
    "OTH": "OTH",
    "OTHER": "OTH",
    "OTHERS": "OTH",
    "TOTAL": "TOTAL",
    "DUPS": "DUPS",
}

ALL_COLS = ["DEM", "REP", "UNA", "LIB", "GRN", "BAR", "NLM", "WCP", "CONST", "REF", "POP", "AME", "UNA_OTH", "OTH", "TOTAL", "DUPS"]

CATEGORY_NORMALIZER = {
    "IN PERSON": "IN_PERSON",
    "BY MAIL": "BY_MAIL",
    "NVRA BY MAIL": "NVRA_BY_MAIL",
    "MVA": "MVA",
    "MOTOR VEHICLE ADMINISTRATION": "MVA",
    "ONLINE REGISTRATION": "ONLINE_REGISTRATION",
    "ELECTRONIC": "ONLINE_REGISTRATION",
    "VOLUNTEER": "VOLUNTEER",
    "HIGH SCHOOL": "HIGH_SCHOOL",
    "MANDATED AGENCY": "DESIGNATED_STATE_AGENCIES",
    "DESIGNATED STATE AGENCIES": "DESIGNATED_STATE_AGENCIES",
    "OTHER STATE AGENCY": "OTHER_STATE_AGENCY",
    "SOCIAL SERVICES": "SOCIAL_SERVICES",
    "DISABLED / ELDERLY": "ELDERLY_DISABLED",
    "ELDERLY / DISABLED": "ELDERLY_DISABLED",
    "ELDERLY / DISABLED / SOC SEC": "ELDERLY_DISABLED",
    "RECRUITING": "RECRUITING",
    "ABSENTEE BALLOT (FPCA)": "ABSENTEE_FPCA",
    "FROM ANOTHER BOARD": "FROM_ANOTHER_BOARD",
    "PROVISIONAL BALLOT": "PROVISIONAL_BALLOT",
    "SAME DAY REGISTRATION": "SAME_DAY_REGISTRATION",
    "ERIC REPORT": "ERIC_REPORT",
    "OTHER": "OTHER_MEANS",
    "OTHER MEANS": "OTHER_MEANS",
    "LEFT JURISDICTION": "COUNTY_TRANSFER_OR_MOVED",
    "COUNTY TRANSFER - OUT": "COUNTY_TRANSFER_OUT",
    "COUNTY TRANSFER-OUT": "COUNTY_TRANSFER_OUT",
    "MOVED OUT OF STATE": "MOVED_OUT_OF_STATE",
    "DEATH": "DEATH_NOTICE",
    "DEATH NOTICE": "DEATH_NOTICE",
    "CANCELLED BY VOTER": "VOTER_REQUEST",
    "VOTER REQUEST": "VOTER_REQUEST",
    "MAIL VERIFICATION": "MAIL_VERIFICATION",
    "MAIL VERIFICATION (NVRA)": "MAIL_VERIFICATION",
    "CONFIRMATION MAIL": "CONFIRMATION_MAIL",
    "MENTAL INCOMPETENT": "MENTAL_INCOMPETENCY",
    "MENTAL INCOMPETENCY": "MENTAL_INCOMPETENCY",
    "CRIMINAL CONVICTION": "CRIMINAL_CONVICTION",
    "DUPLICATE": "DUPLICATE",
    "BOARD ACTION": "BOARD_ACTION",
    "ERIC": "ERIC_REMOVAL",
    "TOTAL": "TOTAL",
}


def clean_int(val):
    s = str(val or "").strip().upper()
    if s in ("NA", "N/A", "-"):
        return 0
    s = re.sub(r"[^\d-]", "", s)
    return int(s) if s not in ("", "-") else 0


def normalize_category(raw_label, tx_type):
    up = re.sub(r"\s+", " ", raw_label).strip().upper()
    if up == "OTHER":
        return "OTHER_MEANS" if tx_type == "NEW_REGISTRATION" else "OTHER_REMOVAL"
    if up == "ERIC REPORT":
        return "ERIC_REPORT" if tx_type == "NEW_REGISTRATION" else "ERIC_REMOVAL"
    return CATEGORY_NORMALIZER.get(up, up.replace(" ", "_"))


def parse_summary_text(text):
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.splitlines() if l.strip()]

    header_idx = None
    left_parties = []
    right_parties = []

    for idx, line in enumerate(lines):
        up = line.upper()
        norm = re.sub(r"DEC\s*(?:&|AND|/)\s*OTHERS?", "DEC/OTH", up)
        tokens = [t for t in norm.split() if t != "SUMMARY"]

        if tokens.count("DEM") >= 2 and tokens.count("REP") >= 2 and tokens.count("TOTAL") >= 2 and "DUPS" in tokens:
            # Check if 'DECLINE' wrapped onto the line immediately above (Feb-Jul 2000)
            prev_up = lines[idx - 1].upper() if idx > 0 else ""
            if "DECLINE" in prev_up and "DEC/OTH" not in tokens:
                # Insert DEC/OTH right before each TOTAL
                expanded = []
                for t in tokens:
                    if t == "TOTAL":
                        expanded.append("DEC/OTH")
                    expanded.append(t)
                tokens = expanded

            dups_idx = tokens.index("DUPS")
            left_raw = tokens[: dups_idx + 1]
            right_raw = tokens[dups_idx + 1 :]
            left_parties = [PARTY_MAP.get(t, t) for t in left_raw]
            right_parties = [PARTY_MAP.get(t, t) for t in right_raw]
            header_idx = idx
            break

    if header_idx is None or not left_parties or not right_parties:
        return []

    n_left = len(left_parties)
    n_right = len(right_parties)
    records = []
    removals_finished = False

    # Match numbers OR explicit 'NA' placeholders
    tok_pattern = re.compile(r"-?[\d,]+|\bNA\b", re.IGNORECASE)

    for line in lines[header_idx + 1 :]:
        up = line.upper()
        if "NEW REGISTRATION BY PARTY" in up or up == "AND OTHER AND OTHER":
            continue

        num_matches = list(tok_pattern.finditer(line))
        if not num_matches:
            continue

        # Case A: Both Left (New Reg) and Right (Removal) rows appear on this line
        if not removals_finished and len(num_matches) == n_left + n_right:
            left_nums = [clean_int(m.group(0)) for m in num_matches[:n_left]]
            right_nums = [clean_int(m.group(0)) for m in num_matches[n_left:]]

            left_label = line[: num_matches[0].start()].strip()
            right_label = line[num_matches[n_left - 1].end() : num_matches[n_left].start()].strip()

            if left_label:
                rec_l = {
                    "transaction_type": "NEW_REGISTRATION",
                    "category_raw": left_label,
                    "category_std": normalize_category(left_label, "NEW_REGISTRATION"),
                }
                for p, val in zip(left_parties, left_nums):
                    rec_l[p] = val
                records.append(rec_l)

            if right_label:
                rec_r = {
                    "transaction_type": "REMOVAL",
                    "category_raw": right_label,
                    "category_std": normalize_category(right_label, "REMOVAL"),
                }
                for p, val in zip(right_parties, right_nums):
                    rec_r[p] = val
                records.append(rec_r)
                if rec_r["category_std"] == "TOTAL":
                    removals_finished = True

        # Case B: Left-only row (after Removals table finishes, handles blank DUPS or stray trailing 0)
        elif len(num_matches) in (n_left - 1, n_left, n_left + 1):
            left_label = line[: num_matches[0].start()].strip()
            if left_label:
                nums = [clean_int(m.group(0)) for m in num_matches]
                if len(nums) == n_left - 1:
                    nums.append(0)
                elif len(nums) == n_left + 1:
                    nums = nums[:n_left]
                rec_l = {
                    "transaction_type": "NEW_REGISTRATION",
                    "category_raw": left_label,
                    "category_std": normalize_category(left_label, "NEW_REGISTRATION"),
                }
                for p, val in zip(left_parties, nums):
                    rec_l[p] = val
                records.append(rec_l)

        if (
            any(r["transaction_type"] == "NEW_REGISTRATION" and r["category_std"] == "TOTAL" for r in records)
            and any(r["transaction_type"] == "REMOVAL" and r["category_std"] == "TOTAL" for r in records)
        ):
            break

    return records


def parse_msr_2005_08(filepath):
    """Special handler for MSR-2005_08.pdf where SUMMARY sits across the last two pages."""
    with pdfplumber.open(filepath) as pdf:
        txt_prev = pdf.pages[-2].extract_text() or ""
        txt_last = pdf.pages[-1].extract_text() or ""

    # Last page has the 11 TOTAL numbers for the Removal rows
    last_nums = [clean_int(l) for l in txt_last.splitlines() if re.fullmatch(r"[\d,]+", l.strip())]
    lines_prev = [re.sub(r"\s+", " ", l).strip() for l in txt_prev.splitlines() if l.strip()]

    # Find SUMMARY section near bottom of page -2
    sum_idx = next(i for i, l in enumerate(lines_prev) if "SUMMARY" in l.upper())
    sub_lines = lines_prev[sum_idx:]

    # Re-attach each Removal TOTAL number onto the first 11 data lines after the header
    hdr_idx = next(i for i, l in enumerate(sub_lines) if l.upper().count("DEM") >= 2)
    rebuilt = sub_lines[: hdr_idx + 1]
    rebuilt[hdr_idx] = rebuilt[hdr_idx] + " TOTAL"

    rem_idx = 0
    for l in sub_lines[hdr_idx + 1 :]:
        if rem_idx < len(last_nums) and re.search(r"\d", l):
            rebuilt.append(f"{l} {last_nums[rem_idx]}")
            rem_idx += 1
        else:
            rebuilt.append(l)

    return parse_summary_text("\n".join(rebuilt))


all_files = sorted(glob.glob(os.path.join(DATA_DIR, "MSR-*_*.pdf")))
print(f"Scanning {len(all_files)} monthly PDFs for Statewide Table B...\n")

all_tx_rows = []
flagged_files = []

for idx, filepath in enumerate(all_files, start=1):
    fname = os.path.basename(filepath)
    match = re.search(r"MSR-(\d{4})_(\d{2})", fname)
    if not match:
        continue
    year = int(match.group(1))
    month = int(match.group(2))
    report_date = f"{year:04d}-{month:02d}-01"

    try:
        if fname == "MSR-2005_08.pdf":
            parsed = parse_msr_2005_08(filepath)
            has_cid = False
        else:
            with pdfplumber.open(filepath) as pdf:
                parsed = []
                has_cid = False
                for page in pdf.pages:
                    txt = page.extract_text() or ""
                    if "(cid:" in txt:
                        has_cid = True
                        break
                    up = txt.upper()
                    if "NEW REGISTRATION" in up and "REMOVALS" in up:
                        if "SUMMARY" not in up and ("ALLEGANY" in up or "BALTIMORE CITY NEW REGISTRATION" in up):
                            continue
                        parsed = parse_summary_text(txt)
                        if parsed:
                            break

        if not parsed:
            reason = "CID font encoding (2025_04 / 2026_01)" if has_cid else "Table B summary pattern not matched"
            flagged_files.append((fname, reason))
            continue

        for r in parsed:
            r["report_date"] = report_date
            r["year"] = year
            r["month"] = month
            r["source_file"] = fname
            all_tx_rows.append(r)

    except Exception as e:
        flagged_files.append((fname, str(e)))

    if idx % 50 == 0 or idx == len(all_files):
        print(f"Processed {idx}/{len(all_files)} files...")

df_tx = pd.DataFrame(all_tx_rows)

id_cols = ["report_date", "year", "month", "transaction_type", "category_std", "category_raw"]
for col in id_cols + ALL_COLS + ["source_file"]:
    if col not in df_tx.columns:
        df_tx[col] = 0

df_tx = df_tx[id_cols + ALL_COLS + ["source_file"]].fillna(0)
for col in ALL_COLS:
    df_tx[col] = df_tx[col].astype(int)

df_tx = df_tx.sort_values(["report_date", "transaction_type", "category_std"]).reset_index(drop=True)
df_tx.to_csv(OUT_CSV, index=False)

# Math Audit
audit_mismatches = []
for (r_date, tx_type), grp in df_tx.groupby(["report_date", "transaction_type"]):
    tot_rows = grp[grp["category_std"] == "TOTAL"]
    item_rows = grp[grp["category_std"] != "TOTAL"]
    if len(tot_rows) == 1:
        rep_tot = int(tot_rows["TOTAL"].iloc[0])
        calc_tot = int(item_rows["TOTAL"].sum())
        if rep_tot != calc_tot:
            audit_mismatches.append((r_date, tx_type, rep_tot, calc_tot))
    else:
        audit_mismatches.append((r_date, tx_type, -1, int(item_rows["TOTAL"].sum())))

print("\n=== Table B (Statewide Transactions) Extraction & Audit Summary ===")
print(f"Total monthly files scanned:     {len(all_files)}")
print(f"Successfully parsed months:      {df_tx['report_date'].nunique()}")
print(f"Total transaction rows written:  {len(df_tx):,}")
print(f"Flagged files needing follow-up: {len(flagged_files)}")
print(f"Source/Reason sum mismatches:    {len(audit_mismatches)}")
print(f"Saved to:                        {OUT_CSV}")

if flagged_files:
    print("\nFlagged files:")
    for f, reason in flagged_files:
        print(f" - {f}: {reason}")

if audit_mismatches:
    print("\nMath Audit discrepancies (Date | Type | Reported Total | Sum of Lines):")
    for m in audit_mismatches:
        print(f" - {m[0]} | {m[1]}: Reported={m[2]:,} vs Sum={m[3]:,}")
