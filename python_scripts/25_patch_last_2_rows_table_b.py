#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 14:55:43 2026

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

df_tx = pd.read_csv(OUT_CSV)
df_tx = df_tx[~df_tx["report_date"].isin(["2005-08-01", "2026-11-01"])].copy()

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


def normalize_category(raw_label, tx_type):
    up = re.sub(r"\s+", " ", raw_label).strip().upper()
    if up == "OTHER":
        return "OTHER_MEANS" if tx_type == "NEW_REGISTRATION" else "OTHER_REMOVAL"
    if up == "ERIC REPORT":
        return "ERIC_REPORT" if tx_type == "NEW_REGISTRATION" else "ERIC_REMOVAL"
    return CATEGORY_NORMALIZER.get(up, up.replace(" ", "_"))


def fix_2005_08():
    fpath = os.path.join(DATA_DIR, "MSR-2005_08.pdf")
    with pdfplumber.open(fpath) as pdf:
        sum_idx = next(
            i for i in range(len(pdf.pages) - 1, -1, -1)
            if "SUMMARY" in (pdf.pages[i].extract_text() or "").upper()
            and "NEW REGISTRATION" in (pdf.pages[i].extract_text() or "").upper()
        )
        txt_sum = pdf.pages[sum_idx].extract_text() or ""
        txt_next = pdf.pages[sum_idx + 1].extract_text() or ""

    # Last page holds the 11 Removal TOTAL values: [72, 4715, 206, 2411, 938, 84, 0, 2185, 180, 42, 10833]
    rem_totals = [int(l.strip().replace(",", "")) for l in txt_next.splitlines() if re.fullmatch(r"[\d,]+", l.strip())]
    lines = [re.sub(r"\s+", " ", l).strip() for l in txt_sum.splitlines() if l.strip()]
    start = next(i for i, l in enumerate(lines) if "SUMMARY" in l.upper())
    sub = lines[start:]
    hdr_i = next(i for i, l in enumerate(sub) if l.upper().count("DEM") >= 2)

    left_cols = ["DEM", "REP", "GRN", "CONST", "LIB", "POP", "UNA", "OTH", "TOTAL", "DUPS"]
    right_cols = ["DEM", "REP", "GRN", "CONST", "LIB", "POP", "UNA", "OTH", "TOTAL"]

    rows = []
    rem_ptr = 0
    for l in sub[hdr_i + 1 :]:
        m_iter = list(re.finditer(r"-?[\d,]+", l))
        nums = [int(m.group(0).replace(",", "")) for m in m_iter]
        if not nums:
            continue
        left_label = l[: m_iter[0].start()].strip()

        if len(nums) == 18 and rem_ptr < len(rem_totals):
            right_label = l[m_iter[9].end() : m_iter[10].start()].strip()
            r_nums = nums[10:] + [rem_totals[rem_ptr]]
            rem_ptr += 1

            rec_l = {"transaction_type": "NEW_REGISTRATION", "category_raw": left_label, "category_std": normalize_category(left_label, "NEW_REGISTRATION")}
            for c, v in zip(left_cols, nums[:10]):
                rec_l[c] = v
            rows.append(rec_l)

            rec_r = {"transaction_type": "REMOVAL", "category_raw": right_label, "category_std": normalize_category(right_label, "REMOVAL")}
            for c, v in zip(right_cols, r_nums):
                rec_r[c] = v
            rows.append(rec_r)
        elif len(nums) == 10:
            rec_l = {"transaction_type": "NEW_REGISTRATION", "category_raw": left_label, "category_std": normalize_category(left_label, "NEW_REGISTRATION")}
            for c, v in zip(left_cols, nums):
                rec_l[c] = v
            rows.append(rec_l)

    for r in rows:
        r.update({"report_date": "2005-08-01", "year": 2005, "month": 8, "source_file": "MSR-2005_08.pdf"})
    return rows


def fix_2026_11():
    fpath = os.path.join(DATA_DIR, "MSR-2026_11.pdf")
    with pdfplumber.open(fpath) as pdf:
        txt = pdf.pages[1].extract_text() or ""

    left_cols = ["DEM", "REP", "GRN", "WCP", "UNA", "OTH", "TOTAL", "DUPS"]
    right_cols = ["DEM", "REP", "GRN", "WCP", "UNA", "OTH", "TOTAL"]
    rows = []

    for raw_l in txt.splitlines():
        l = re.sub(r"\s+", " ", raw_l).strip()
        if not l or l == "0":
            continue
        if l.startswith("ABSENTEE BALLOT (FPCA)"):
            l = l.replace("12 7 0 0 7 26 6", "12 7 0 0 7 0 26 6")

        m_iter = list(re.finditer(r"-?[\d,]+", l))
        nums = [int(m.group(0).replace(",", "")) for m in m_iter]
        if len(nums) == 15:
            left_label = l[: m_iter[0].start()].strip()
            right_label = l[m_iter[7].end() : m_iter[8].start()].strip()

            rec_l = {"transaction_type": "NEW_REGISTRATION", "category_raw": left_label, "category_std": normalize_category(left_label, "NEW_REGISTRATION")}
            for c, v in zip(left_cols, nums[:8]):
                rec_l[c] = v
            rows.append(rec_l)

            rec_r = {"transaction_type": "REMOVAL", "category_raw": right_label, "category_std": normalize_category(right_label, "REMOVAL")}
            for c, v in zip(right_cols, nums[8:]):
                rec_r[c] = v
            rows.append(rec_r)
        elif len(nums) == 8:
            left_label = l[: m_iter[0].start()].strip()
            rec_l = {"transaction_type": "NEW_REGISTRATION", "category_raw": left_label, "category_std": normalize_category(left_label, "NEW_REGISTRATION")}
            for c, v in zip(left_cols, nums):
                rec_l[c] = v
            rows.append(rec_l)

    for r in rows:
        r.update({"report_date": "2026-11-01", "year": 2026, "month": 11, "source_file": "MSR-2026_11.pdf"})
    return rows


df_patch = pd.DataFrame(fix_2005_08() + fix_2026_11())
for col in df_tx.columns:
    if col not in df_patch.columns:
        df_patch[col] = 0
df_patch = df_patch[df_tx.columns].fillna(0)
for col in ALL_COLS:
    df_patch[col] = df_patch[col].astype(int)

df_final = pd.concat([df_tx, df_patch], ignore_index=True)
df_final = df_final.sort_values(["report_date", "transaction_type", "category_std"]).reset_index(drop=True)
df_final.to_csv(OUT_CSV, index=False)

# Full 322-month Math Audit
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

print("=== Table B (Statewide Transactions) Full 322-Month Audit Summary ===")
print(f"Total months in CSV:          {df_final['report_date'].nunique()} / 322")
print(f"Total rows written:           {len(df_final):,}")
print(f"Source/Reason sum mismatches: {len(audit_mismatches)}")
print(f"Saved to:                     {OUT_CSV}")

if audit_mismatches:
    print("\nRemaining discrepancies:")
    for m in audit_mismatches:
        print(f" - {m[0]} | {m[1]}: Reported={m[2]:,} vs Sum={m[3]:,}")
