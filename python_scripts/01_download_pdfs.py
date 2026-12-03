#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 15:47:12 2026

@author: linuxlaptop
"""

import os
import random
import time
import urllib.parse
import requests
from bs4 import BeautifulSoup


# 1. Define directory paths
BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
DATA_DIR = os.path.join(BASE_DIR, "data")
SCRIPTS_DIR = os.path.join(BASE_DIR, "python_scripts")
OUTPUT_DIR = os.path.join(BASE_DIR, "output_csv")

# Ensure all project directories exist
for folder in [DATA_DIR, SCRIPTS_DIR, OUTPUT_DIR]:
    os.makedirs(folder, exist_ok=True)

# 2. Fetch the Voter Registration Statistics webpage
URL = "https://elections.maryland.gov/voter_registration/stats.html"
headers = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

print(f"Fetching links from {URL}...")
response = requests.get(URL, headers=headers, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

# 3. Filter for Voter Registration Activity Report PDFs
# Activity reports live under '/pdf/vrar/' or contain 'MSR'/'YSR' in their path
pdf_links = []
for a_tag in soup.find_all("a", href=True):
    href = a_tag["href"]
    full_url = urllib.parse.urljoin(URL, href)
    
    if full_url.lower().endswith(".pdf") and "/vrar/" in full_url.lower():
        if full_url not in pdf_links:
            pdf_links.append(full_url)

print(f"Found {len(pdf_links)} Voter Registration Activity Report PDFs.")

# 4. Download each PDF with polite rate limiting
downloaded = 0
skipped = 0
failed = []

for idx, pdf_url in enumerate(pdf_links, start=1):
    # Extract year from URL path if available (e.g., .../vrar/2026/MSR-2026_05.pdf)
    parts = pdf_url.split("/")
    filename = parts[-1]
    
    # Prefix filename with year if the filename itself doesn't already include a 4-digit year
    year_folder = parts[-2] if len(parts) >= 2 and parts[-2].isdigit() else ""
    if year_folder and year_folder not in filename:
        save_name = f"{year_folder}_{filename}"
    else:
        save_name = filename
        
    save_path = os.path.join(DATA_DIR, save_name)
    
    # Skip if already downloaded
    if os.path.exists(save_path) and os.path.getsize(save_path) > 0:
        skipped += 1
        continue
        
    try:
        print(f"[{idx}/{len(pdf_links)}] Downloading {save_name}...")
        pdf_resp = requests.get(pdf_url, headers=headers, timeout=30)
        pdf_resp.raise_for_status()
        
        with open(save_path, "wb") as f:
            f.write(pdf_resp.content)
            
        downloaded += 1
        time.sleep(random.uniform(1.5, 2.5)) # Polite pause between requests
        
    except Exception as e:
        print(f"  -> Failed to download {pdf_url}: {e}")
        failed.append(pdf_url)

print("\n--- Download Summary ---")
print(f"Newly downloaded: {downloaded}")
print(f"Already existed:  {skipped}")
print(f"Failed:           {len(failed)}")
if failed:
    print("Failed URLs:")
    for url in failed:
        print(f" - {url}")
