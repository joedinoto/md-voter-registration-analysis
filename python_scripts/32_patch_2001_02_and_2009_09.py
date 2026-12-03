#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:10:29 2026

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
df_tx = df_tx[~df_tx["report_date"].isin(["2001-02-01", "2009-09-01"])].copy()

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


def normalize_category(raw_label, tx_type):
    up = re.sub(r"\s+", " ", raw_label).strip().upper()
    if up == "OTHER":
        return "OTHER_MEANS" if tx_type == "NEW_REGISTRATION" else "OTHER_REMOVAL"
    if up == "ERIC REPORT":
        return "ERIC_REPORT" if tx_type == "NEW_REGISTRATION" else "ERIC_REMOVAL"
    return CATEGORY_NORMALIZER.get(up, up.replace(" ", "_"))


def fix_2009_09():
    """Fix double-printed line ('NNVVRRAA BBYY MMAAIILL ...') on final page of MSR-2009_09.pdf."""
    fpath = os.path.join(DATA_DIR, "MSR-2009_09.pdf")
    with pdfplumber.open(fpath) as pdf:
        txt = pdf.pages[-1].extract_text() or ""

    left_cols = ["DEM", "REP", "GRN", "CONST", "IND", "LIB", "UNA", "OTH", "TOTAL", "DUPS"]
    right_cols = ["DEM", "REP", "GRN", "CONST", "IND", "LIB", "UNA", "OTH", "TOTAL"]
    rows = []

    for raw_l in txt.splitlines():
        l = re.sub(r"\s+", " ", raw_l).strip()
        if l.startswith("NNVVRRAA"):
            # Collapse every doubled character pair (e.g., 'NNVVRRAA' -> 'NVRA', '222222' -> '222')
            l = "".join(l[i] for i in range(0, len(l), 2))
        m_iter = list(re.finditer(r"-?[\d,]+", l))
        nums = [int(m.group(0).replace(",", "")) for m in m_iter]
        if len(nums) == 19:
            left_label = l[: m_iter[0].start()].strip()
            right_label = l[m_iter[9].end() : m_iter[10].start()].strip()

            rec_l = {"transaction_type": "NEW_REGISTRATION", "category_raw": left_label, "category_std": normalize_category(left_label, "NEW_REGISTRATION")}
            for c, v in zip(left_cols, nums[:10]):
                rec_l[c] = v
            rows.append(rec_l)

            rec_r = {"transaction_type": "REMOVAL", "category_raw": right_label, "category_std": normalize_category(right_label, "REMOVAL")}
            for c, v in zip(right_cols, nums[10:]):
                rec_r[c] = v
            rows.append(rec_r)
        elif len(nums) == 10:
            left_label = l[: m_iter[0].start()].strip()
            rec_l = {"transaction_type": "NEW_REGISTRATION", "category_raw": left_label, "category_std": normalize_category(left_label, "NEW_REGISTRATION")}
            for c, v in zip(left_cols, nums):
                rec_l[c] = v
            rows.append(rec_l)

    for r in rows:
        r.update({"report_date": "2009-09-01", "year": 2009, "month": 9, "source_file": "MSR-2009_09.pdf"})
    return rows


def fix_2001_02():
    """Sum all 24 county transaction tables in MSR-2001_02.pdf (whose SUMMARY footer had no data lines)."""
    fpath = os.path.join(DATA_DIR, "MSR-2001_02.pdf")
    with pdfplumber.open(fpath) as pdf:
        all_lines = []
        for p in pdf.pages[1:]:
            all_lines.extend((p.extract_text() or "").splitlines())

    left_cols = ["DEM", "REP", "LIB", "GRN", "CONST", "REF", "UNA_OTH", "TOTAL", "DUPS"]
    right_cols = ["DEM", "REP", "LIB", "GRN", "CONST", "REF", "UNA_OTH", "TOTAL"]

    agg = {}  # (tx_type, category_std, category_raw) -> {col: sum}

    for raw_l in all_lines:
        l = re.sub(r"\s+", " ", raw_l).strip()
        m_iter = list(re.finditer(r"-?[\d,]+", l))
        nums = [int(m.group(0).replace(",", "")) for m in m_iter]
        if len(nums) == 17:
            left_label = l[: m_iter[0].start()].strip()
            right_label = l[m_iter[8].end() : m_iter[9].start()].strip()
            if left_label:
                k_l = ("NEW_REGISTRATION", normalize_category(left_label, "NEW_REGISTRATION"), left_label)
                agg.setdefault(k_l, {c: 0 for c in ALL_COLS})
                for c, v in zip(left_cols, nums[:9]):
                    agg[k_l][c] += v
            if right_label:
                k_r = ("REMOVAL", normalize_category(right_label, "REMOVAL"), right_label)
                agg.setdefault(k_r, {c: 0 for c in ALL_COLS})
                for c, v in zip(right_cols, nums[9:]):
                    agg[k_r][c] += v
        elif len(nums) == 9:
            left_label = l[: m_iter[0].start()].strip()
            if left_label:
                k_l = ("NEW_REGISTRATION", normalize_category(left_label, "NEW_REGISTRATION"), left_label)
                agg.setdefault(k_l, {c: 0 for c in ALL_COLS})
                for c, v in zip(left_cols, nums):
                    agg[k_l][c] += v

    rows = []
    for (tx_type, cat_std, cat_raw), vals in agg.items():
        r = {
            "report_date": "2001-02-01",
            "year": 2001,
            "month": 2,
            "transaction_type": tx_type,
            "category_std": cat_std,
            "category_raw": cat_raw,
            "source_file": "MSR-2001_02.pdf",
        }
        r.update(vals)
        rows.append(r)
    return rows


df_patch = pd.DataFrame(fix_2009_09() + fix_2001_02())
for col in df_tx.columns:
    if col not in df_patch.columns:
        df_patch[col] = 0
df_patch = df_patch[df_tx.columns].fillna(0)
for col in ALL_COLS:
    df_patch[col] = df_patch[col].astype(int)

df_final = pd.concat([df_tx, df_patch], ignore_index=True)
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

print("=== Statewide Transactions (Table B) Full 322-Month Final Audit ===")
print(f"Total months in CSV:                  {df_final['report_date'].nunique()} / 322")
print(f"Total rows written:                   {len(df_final):,}")
print(f"Source/Reason sum mismatches:         {len(audit_mismatches)}")
print(f"Months with New Reg TOTAL < 2,500:    {len(still_low)}")
print(f"Saved to:                             {OUT_CSV}")
