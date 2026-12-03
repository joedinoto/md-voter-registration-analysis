#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:05:21 2026

@author: linuxlaptop
"""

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
    "IND": "IND",
    "BAR": "BAR",
    "NLM": "NLM",
    "WCP": "WCP",
    "CONST": "CONST",
    "CONS": "CONST",
    "CON": "CONST",
    "REF": "REF",
    "POP": "POP",
    "AME": "AME",
    "OTH": "OTH",
    "OTHER": "OTH",
    "OTHERS": "OTH",
    "TOTAL": "TOTAL",
    "DUPS": "DUPS",
}

ALL_COLS = ["DEM", "REP", "UNA", "LIB", "GRN", "IND", "BAR", "NLM", "WCP", "CONST", "REF", "POP", "AME", "UNA_OTH", "OTH", "TOTAL", "DUPS"]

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


def parse_summary_section(lines):
    """Parse from a slice of lines starting at the Statewide SUMMARY section."""
    header_idx = None
    left_parties = []
    right_parties = []

    for idx, line in enumerate(lines):
        up = line.upper()
        norm = re.sub(r"DEC\s*(?:&|AND|/)\s*OTHERS?", "DEC/OTH", up)
        tokens = [t for t in norm.split() if t != "SUMMARY"]

        if tokens.count("DEM") >= 2 and tokens.count("REP") >= 2 and tokens.count("TOTAL") >= 2 and "DUPS" in tokens:
            prev_up = lines[idx - 1].upper() if idx > 0 else ""
            if "DECLINE" in prev_up and "DEC/OTH" not in tokens:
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
    tok_pattern = re.compile(r"-?[\d,]+|\bNA\b", re.IGNORECASE)

    for line in lines[header_idx + 1 :]:
        up = line.upper()
        if "NEW REGISTRATION BY PARTY" in up or up == "AND OTHER AND OTHER":
            continue

        num_matches = list(tok_pattern.finditer(line))
        if not num_matches:
            continue

        if not removals_finished and len(num_matches) in (n_left + n_right, n_left + n_right - 1):
            all_nums = [clean_int(m.group(0)) for m in num_matches]
            if len(all_nums) == n_left + n_right - 1:
                all_nums.append(0)

            left_nums = all_nums[:n_left]
            right_nums = all_nums[n_left:]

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


def extract_statewide_summary_from_pdf(filepath):
    """Search from the end of the PDF for the Statewide SUMMARY table (handling page splits and 2005 overflow pages)."""
    with pdfplumber.open(filepath) as pdf:
        page_texts = [p.extract_text() or "" for p in pdf.pages]

    # Check if the final page is a 2005-style rightmost TOTAL spillover page (only numbers + TOTAL headers)
    last_lines = [re.sub(r"\s+", " ", l).strip() for l in page_texts[-1].splitlines() if l.strip()]
    is_spillover = (
        len(page_texts) >= 2
        and all(re.fullmatch(r"[\d,]+|TOTAL|MARYLAND STATE BOARD OF ELECTIONS|SUMMARY OF VOTER REGISTRATION ACTIVITY REPORT|.*2005", l, re.I) for l in last_lines)
    )

    if is_spillover:
        # Combine last two pages' SUMMARY section (same logic as MSR-2005_08.pdf)
        rem_totals = [int(l.replace(",", "")) for l in last_lines if re.fullmatch(r"[\d,]+", l)]
        prev_lines = [re.sub(r"\s+", " ", l).strip() for l in page_texts[-2].splitlines() if l.strip()]
        # Find the last 'SUMMARY' heading on page -2 (skipping report title)
        sum_candidates = [i for i, l in enumerate(prev_lines) if l.upper().startswith("SUMMARY") and "ACTIVITY REPORT" not in l.upper()]
        sub = prev_lines[sum_candidates[-1]:]
        hdr_i = next(i for i, l in enumerate(sub) if l.upper().count("DEM") >= 2)
        rebuilt = sub[: hdr_i + 1]
        rebuilt[hdr_i] = rebuilt[hdr_i] + " TOTAL"
        rem_ptr = 0
        for l in sub[hdr_i + 1 :]:
            m_iter = list(re.finditer(r"-?[\d,]+", l))
            # Only attach overflow removal total to rows that have both left and right columns (>= 16 numbers)
            if rem_ptr < len(rem_totals) and len(m_iter) >= 16:
                rebuilt.append(f"{l} {rem_totals[rem_ptr]}")
                rem_ptr += 1
            else:
                rebuilt.append(l)
        return parse_summary_section(rebuilt)

    # Otherwise, scan backwards across pages for a 'SUMMARY' table heading (not the report title)
    for idx in range(len(page_texts) - 1, -1, -1):
        lines = [re.sub(r"\s+", " ", l).strip() for l in page_texts[idx].splitlines() if l.strip()]
        sum_indices = [
            i for i, l in enumerate(lines)
            if (l.upper() == "SUMMARY" or l.upper().startswith("SUMMARY "))
            and "ACTIVITY REPORT" not in l.upper()
        ]
        if sum_indices:
            slice_lines = lines[sum_indices[-1]:]
            # If the SUMMARY header sat near the bottom of page idx and wrapped onto idx + 1, append next page's lines
            if idx + 1 < len(page_texts):
                next_lines = [re.sub(r"\s+", " ", l).strip() for l in page_texts[idx + 1].splitlines() if l.strip()]
                slice_lines.extend(next_lines)
            parsed = parse_summary_section(slice_lines)
            if parsed:
                return parsed

    return []


df_tx = pd.read_csv(OUT_CSV)
for col in ALL_COLS:
    if col not in df_tx.columns:
        df_tx[col] = 0

tot_new = df_tx[(df_tx["category_std"] == "TOTAL") & (df_tx["transaction_type"] == "NEW_REGISTRATION")]
affected_dates = sorted(tot_new[tot_new["TOTAL"] < 2500]["report_date"].unique())

print(f"Found {len(affected_dates)} county-contaminated months to re-extract from Statewide SUMMARY...\n")

repaired_rows = []
failed_dates = []

for r_date in affected_dates:
    yr, mo, _ = r_date.split("-")
    fname = f"MSR-{yr}_{mo}.pdf"
    fpath = os.path.join(DATA_DIR, fname)

    parsed = extract_statewide_summary_from_pdf(fpath)
    if not parsed:
        failed_dates.append(r_date)
        continue

    for r in parsed:
        r["report_date"] = r_date
        r["year"] = int(yr)
        r["month"] = int(mo)
        r["source_file"] = fname
        repaired_rows.append(r)

print(f"Successfully re-extracted: {len(affected_dates) - len(failed_dates)} / {len(affected_dates)} months")
if failed_dates:
    print("Failed dates:", failed_dates)

# Replace affected dates in df_tx
df_clean = df_tx[~df_tx["report_date"].isin([d for d in affected_dates if d not in failed_dates])].copy()
df_rep = pd.DataFrame(repaired_rows)
for col in df_clean.columns:
    if col not in df_rep.columns:
        df_rep[col] = 0
df_rep = df_rep[df_clean.columns].fillna(0)
for col in ALL_COLS:
    df_rep[col] = df_rep[col].astype(int)

df_final = pd.concat([df_clean, df_rep], ignore_index=True)
df_final = df_final.sort_values(["report_date", "transaction_type", "category_std"]).reset_index(drop=True)
df_final.to_csv(OUT_CSV, index=False)

# Full 322-month Math + Sanity Audit
audit_mismatches = []
for (r_date, tx_type), grp in df_final.groupby(["report_date", "transaction_type"]):
    tot_rows = grp[grp["category_std"] == "TOTAL"]
    item_rows = grp[grp["category_std"] != "TOTAL"]
    if len(tot_rows) == 1:
        rep_tot = int(tot_rows["TOTAL"].iloc[0])
        calc_tot = int(item_rows["TOTAL"].sum())
        if rep_tot != calc_tot:
            audit_mismatches.append((r_date, tx_type, rep_tot, calc_tot))
    else:
        audit_mismatches.append((r_date, tx_type, -1, int(item_rows["TOTAL"].sum())))

still_low = df_final[
    (df_final["category_std"] == "TOTAL")
    & (df_final["transaction_type"] == "NEW_REGISTRATION")
    & (df_final["TOTAL"] < 2500)
]

print("\n=== Statewide Transactions (Table B) Full 322-Month Repair & Audit ===")
print(f"Total months in CSV:                  {df_final['report_date'].nunique()} / 322")
print(f"Total rows written:                   {len(df_final):,}")
print(f"Source/Reason sum mismatches:         {len(audit_mismatches)}")
print(f"Months with New Reg TOTAL < 2,500:    {len(still_low)}")
print(f"Saved to:                             {OUT_CSV}")

if audit_mismatches:
    print("\nMath Audit discrepancies:")
    for m in audit_mismatches:
        print(f" - {m[0]} | {m[1]}: Reported={m[2]:,} vs Sum={m[3]:,}")

if not still_low.empty:
    print("\nRemaining low-total months:")
    print(still_low[["report_date", "DEM", "REP", "UNA", "TOTAL"]].to_string(index=False))
