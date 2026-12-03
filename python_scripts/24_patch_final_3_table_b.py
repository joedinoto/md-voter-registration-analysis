#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 14:31:56 2026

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
OUT_CSV = os.path.join(OUTPUT_DIR, "md_statewide_monthly_transactions.csv")

df_tx = pd.read_csv(OUT_CSV)
df_tx = df_tx[~df_tx["report_date"].isin(["2005-12-01", "2025-04-01", "2026-01-01"])].copy()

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


def fix_2005_12():
    """Parse Page 14 (SUMMARY) of MSR-2005_12.pdf."""
    fpath = os.path.join(DATA_DIR, "MSR-2005_12.pdf")
    with pdfplumber.open(fpath) as pdf:
        txt = pdf.pages[13].extract_text() or ""

    left_cols = ["DEM", "REP", "GRN", "CONST", "LIB", "POP", "UNA", "OTH", "TOTAL", "DUPS"]
    right_cols = ["DEM", "REP", "GRN", "CONST", "LIB", "POP", "UNA", "OTH", "TOTAL"]
    rows = []

    for raw_l in txt.splitlines():
        l = re.sub(r"\s+", " ", raw_l).strip()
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
        r.update({"report_date": "2005-12-01", "year": 2005, "month": 12, "source_file": "MSR-2005_12.pdf"})
    return rows


def fix_cid_page2_auto(fname, yr, mo, r_date, by_mail_truth):
    """Extract and solve Page 2 of MSR-2025_04.pdf and MSR-2026_01.pdf via exact row-sum constraints."""
    new_reg_labels = [
        "ABSENTEE BALLOT (FPCA)", "BY MAIL", "DESIGNATED STATE AGENCIES",
        "ELDERLY / DISABLED / SOC SEC", "ERIC REPORT", "FROM ANOTHER BOARD",
        "PROVISIONAL BALLOT", "IN PERSON", "MOTOR VEHICLE ADMINISTRATION",
        "NVRA BY MAIL", "ONLINE REGISTRATION", "OTHER MEANS",
        "RECRUITING", "SAME DAY REGISTRATION", "SOCIAL SERVICES",
        "VOLUNTEER", "TOTAL"
    ]
    removal_labels = [
        "BOARD ACTION", "CONFIRMATION MAIL", "COUNTY TRANSFER - OUT",
        "CRIMINAL CONVICTION", "DEATH NOTICE", "DUPLICATE",
        "MAIL VERIFICATION (NVRA)", "MENTAL INCOMPETENCY",
        "MOVED OUT OF STATE", "OTHER", "VOTER REQUEST", "TOTAL"
    ]

    right_cols_rev = ["TOTAL", "OTH", "UNA", "WCP", "GRN", "REP", "DEM"]
    left_cols_rev = ["DUPS", "TOTAL", "OTH", "UNA", "WCP", "GRN", "REP", "DEM"]

    with pdfplumber.open(os.path.join(DATA_DIR, fname)) as pdf:
        lines = (pdf.pages[1].extract_text() or "").splitlines()

    def tok_rev(s):
        return list(reversed(re.findall(r"\(cid:\d+\)|.", s)))

    raw_groups = []
    curr = []
    for l in lines[21:]:
        ts = tok_rev(l)
        if ts and "(cid:8)" not in ts and len(ts) <= 7 and not any(ch in l for ch in ("/", "F", "G", "C", "E", "D", "B", "!", "*", ".", "-")):
            curr.append(l)
        else:
            if curr:
                raw_groups.append(curr)
                curr = []
    if curr:
        raw_groups.append(curr)

    if len(raw_groups[0]) == 1:
        raw_groups = raw_groups[1:]

    # raw_groups[0..14] = first 15 rows (11 blocks of 15 + 4 blocks of 8)
    # raw_groups[15]    = Row 15 VOLUNTEER (8 cells)
    # raw_groups[16]    = Row 16 TOTAL (15 cells: 7 Removal + 8 New Reg)
    raw_groups[16] = [c for c in raw_groups[16] if "(" not in c or "(cid:" in c][:8]

    num_groups = raw_groups[:17]
    expected_lens = [15] * 11 + [8] * 4 + [15, 8]
    assert [len(g) for g in num_groups] == expected_lens, f"{fname}: Unexpected group lengths {[len(g) for g in num_groups]}"

    # Normalize all 17 rows into explicit (rem_cells_or_None, new_reg_cells) pairs:
    # - Rows 0..10:  7 Removal cells (grp[:7]) + 8 New Reg cells (grp[7:15])
    # - Rows 11..14: None + 8 New Reg cells (grp[:8])
    # - Row 15 (VOLUNTEER + Removal TOTAL): 8 New Reg cells (grp[:8]) + 7 Removal TOTAL cells (grp[8:15])
    # - Row 16 (New Reg TOTAL): None + 8 New Reg TOTAL cells (grp[:8])
    row_pairs = []
    for r_idx, grp in enumerate(num_groups):
        if r_idx < 11:
            row_pairs.append((grp[:7], grp[7:15]))
        elif r_idx < 15:
            row_pairs.append((None, grp[:8]))
        elif r_idx == 15:
            row_pairs.append((grp[8:15], grp[:8]))
        else:
            row_pairs.append((None, grp[:8]))

    all_glyphs = sorted({t for grp in num_groups for cell in grp for t in tok_rev(cell)})
    assert len(all_glyphs) == 11, f"{fname}: Expected 11 numeric glyphs, found {len(all_glyphs)}: {all_glyphs}"
    g_to_idx = {g: i for i, g in enumerate(all_glyphs)}

    # Build 29 party-sum equations (12 Removal rows + 17 New Reg rows)
    equations = []
    for r_cells, l_cells in row_pairs:
        if r_cells is not None:
            r_enc = [tuple(g_to_idx[t] for t in tok_rev(c)) for c in r_cells]
            equations.append((r_enc[0], r_enc[1:7]))
        l_enc = [tuple(g_to_idx[t] for t in tok_rev(c)) for c in l_cells]
        equations.append((l_enc[1], l_enc[2:8]))

    comma_cands = [
        gi for gi in range(11)
        if all(gi != cell[0] for tot, parts in equations for cell in [tot] + list(parts) if len(cell) > 0)
        and any(len(cell) >= 5 and cell[-4] == gi for tot, parts in equations for cell in [tot] + list(parts))
    ]
    assert len(comma_cands) == 1, f"{fname}: Comma candidates = {comma_cands}"
    comma_idx = comma_cands[0]
    digit_indices = [i for i in range(11) if i != comma_idx]

    fixed_digits = {}
    if by_mail_truth:
        row1_left_cells = row_pairs[1][1]
        by_mail_rev = list(reversed(by_mail_truth))
        for raw_c, truth_s in zip(row1_left_cells, by_mail_rev):
            for gt, ch in zip(tok_rev(raw_c), truth_s):
                if ch != ",":
                    fixed_digits[g_to_idx[gt]] = ch

    unfixed_indices = [i for i in digit_indices if i not in fixed_digits]
    remaining_chars = [c for c in "0123456789" if c not in fixed_digits.values()]

    valid_maps = []
    for perm in itertools.permutations(remaining_chars):
        lut = [""] * 11
        lut[comma_idx] = ""
        for gi, ch in fixed_digits.items():
            lut[gi] = ch
        for gi, ch in zip(unfixed_indices, perm):
            lut[gi] = ch

        ok = True
        for tot_enc, parts_enc in equations:
            tot_s = "".join(lut[x] for x in tot_enc)
            if len(tot_s) > 1 and tot_s[0] == "0":
                ok = False
                break
            tot_v = int(tot_s)
            parts_v = 0
            for p_enc in parts_enc:
                ps = "".join(lut[x] for x in p_enc)
                if len(ps) > 1 and ps[0] == "0":
                    ok = False
                    break
                parts_v += int(ps)
            if not ok or parts_v != tot_v:
                ok = False
                break

        if ok:
            valid_maps.append({all_glyphs[i]: ("," if i == comma_idx else lut[i]) for i in range(11)})

    assert len(valid_maps) == 1, f"{fname}: Found {len(valid_maps)} solutions"
    gmap = valid_maps[0]
    print(f"Verified Page 2 cipher for {fname}:", {k: v for k, v in sorted(gmap.items(), key=lambda x: x[1])})

    rows = []
    rem_idx = 0
    for r_idx, (r_cells, l_cells) in enumerate(row_pairs):
        if r_cells is not None:
            r_lbl = removal_labels[rem_idx]
            rem_idx += 1
            rec_r = {"transaction_type": "REMOVAL", "category_raw": r_lbl, "category_std": normalize_category(r_lbl, "REMOVAL")}
            for c, rc in zip(right_cols_rev, r_cells):
                rec_r[c] = int("".join(gmap[t] for t in tok_rev(rc)).replace(",", ""))
            rows.append(rec_r)

        l_lbl = new_reg_labels[r_idx]
        rec_l = {"transaction_type": "NEW_REGISTRATION", "category_raw": l_lbl, "category_std": normalize_category(l_lbl, "NEW_REGISTRATION")}
        for c, lc in zip(left_cols_rev, l_cells):
            rec_l[c] = int("".join(gmap[t] for t in tok_rev(lc)).replace(",", ""))
        rows.append(rec_l)

    for r in rows:
        r.update({"report_date": r_date, "year": yr, "month": mo, "source_file": fname})
    return rows



patched_rows = (
    fix_2005_12()
    + fix_cid_page2_auto("MSR-2025_04.pdf", 2025, 4, "2025-04-01", [])
    + fix_cid_page2_auto("MSR-2026_01.pdf", 2026, 1, "2026-01-01", ["103", "44", "1", "0", "48", "3", "199", "39"])
)

df_patch = pd.DataFrame(patched_rows)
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

print("\n=== Table B (Statewide Transactions) Final Audit Summary ===")
print(f"Total months in CSV:          {df_final['report_date'].nunique()} / 322")
print(f"Total rows written:           {len(df_final):,}")
print(f"Source/Reason sum mismatches: {len(audit_mismatches)}")
print(f"Saved to:                     {OUT_CSV}")

if audit_mismatches:
    print("\nRemaining discrepancies:")
    for m in audit_mismatches:
        print(f" - {m[0]} | {m[1]}: Reported={m[2]:,} vs Sum={m[3]:,}")
