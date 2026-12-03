#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 16:52:54 2026

@author: linuxlaptop
"""

import os, pytesseract
from PIL import ImageOps
from pdf2image import convert_from_path

pytesseract.pytesseract.tesseract_cmd = "/usr/bin/tesseract"
DATA_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data/data"

for fname in ["MSR-2025_04.pdf", "MSR-2026_01.pdf"]:
    print("=" * 80)
    print(f"450-DPI OCR OUTPUT: {fname}")
    print("=" * 80)
    imgs = convert_from_path(os.path.join(DATA_DIR, fname), dpi=450, first_page=1, last_page=2)
    for p_idx, img in enumerate(imgs, start=1):
        rot = img.rotate(-90, expand=True)  # 90 degrees clockwise
        gray = ImageOps.autocontrast(ImageOps.grayscale(rot))
        txt = pytesseract.image_to_string(gray, config="--psm 6")
        print(f"--- Page {p_idx} ---")
        for line in txt.splitlines():
            if line.strip():
                print(line)
