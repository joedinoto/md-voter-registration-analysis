#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 09:26:59 2026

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

ALL_COLS = ["DEM", "REP", "UNA", "LIB", "GRN", "NLM", "WCP", "CONST", "REF", "POP", "AME", "UNA_OTH", "OTH", "TOTAL", "DUPS"]

CATEGORY_NORMALIZER = {
    # New Registration Sources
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
    # Removal Reasons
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

# Verified reversed-glyph digit ciphers from Step 12 for MSR-2025_04.pdf and MSR-2026_01.pdf
CID_DIGIT_MAPS = {
    "MSR-2025_04.pdf": {
        "C": ",", "(cid:28)": "0", ">": "1", "(cid:27)": "2", "E": "3",
        "D": "4", "(cid:29)": "5", "B": "6", "@": "7", "?": "8", "A": "9"
    },
    "MSR-2026_01.pdf": {
        "E": ",", "(cid:27)": "0", ">": "1", "(cid:26)": "2", "A": "3",
        "D": "4", "B": "5", "(cid:28)": "6", "C": "7", "?": "8", "@": "9"
    },
}


def clean_int(val):
    s = re.sub(r"[^\d-]", "", str(val or ""))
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
        # Strip leading 'SUMMARY' if it sits on the same line as the party headers (e.g., Jan 2000)
        tokens = [t for t in norm.split() if t != "SUMMARY"]
        if tokens.count("DEM") >= 2 and tokens.count("REP") >= 2 and tokens.count("TOTAL") >= 2 and "DUPS" in tokens:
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

    for line in lines[header_idx + 1 :]:
        up = line.upper()
        if "NEW REGISTRATION BY PARTY" in up:
            break

        num_matches = list(re.finditer(r"-?[\d,]+", line))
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

        # Case B: Left-only row (after Removals table has finished, handles blank DUPS or stray trailing 0)
        elif len(num_matches) in (n_left - 1, n_left, n_left + 1):
            left_label = line[: num_matches[0].start()].strip()
            if left_label:
                nums = [clean_int(m.group(0)) for m in num_matches]
                if len(nums) == n_left - 1:
                    nums.append(0)  # missing DUPS cell
                elif len(nums) == n_left + 1:
                    nums = nums[:n_left]  # stray trailing 0 from empty right table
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


def parse_cid_table_b(filepath, fname):
    """Decode Page 2 of MSR-2025_04.pdf / MSR-2026_01.pdf using the verified reversed-glyph digit cipher."""
    dmap = CID_DIGIT_MAPS[fname]
    num_glyphs = set(dmap.keys())

    with pdfplumber.open(filepath) as pdf:
        lines = (pdf.pages[1].extract_text() or "").splitlines()

    def decode_if_num(raw_s):
        toks = list(reversed(re.findall(r"\(cid:\d+\)|.", raw_s)))
        if toks and all(t in num_glyphs for t in toks):
            return int("".join(dmap[t] for t in toks).replace(",", ""))
        return None

    # Decode all numeric tokens on Page 2 in sequence
    decoded_nums = [decode_if_num(l) for l in lines]
    nums_only = [v for v in decoded_nums if v is not None]

    # Modern 2025/2026 Table B has 17 New Reg rows x 9 cols (DEM, REP, NLM, LIB, UNA, OTH, TOTAL, DUPS -> 8 cols!)
    # Let's check exact row/column structure if needed; return empty if layout differs
    return nums_only


all_files = sorted(glob.glob(os.path.join(DATA_DIR, "MSR-*_*.pdf")))
print(f"Scanning {len(all_files)} monthly PDFs for Statewide Table B (New Registrations & Removals)...\n")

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
        with pdfplumber.open(filepath) as pdf:
            parsed = []
            has_cid = False

            for page in pdf.pages:
                txt = page.extract_text() or ""
                if "(cid:" in txt:
                    has_cid = True
                    break
                up = txt.upper()
                # Check every page that has NEW REGISTRATION + REMOVALS and isn't a county-only subtable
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
    print("\nSample Math Audit discrepancies (Date | Type | Reported Total | Sum of Lines):")
    for m in audit_mismatches[:10]:
        print(f" - {m[0]} | {m[1]}: Reported={m[2]:,} vs Sum={m[3]:,}")
