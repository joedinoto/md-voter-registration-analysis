#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Dec  3 15:50:30 2026

@author: linuxlaptop
"""
import io
import os
import zipfile
import geopandas as gpd
import matplotlib.pyplot as plt

ZIP_PATH = "/home/linuxlaptop/Documents/Python Experiments/Shapefile/cb_2025_us_all_500k.zip"
BASE_DIR = "/home/linuxlaptop/Documents/Python Experiments/MD Election Data"
OUT_SHAPE_DIR = os.path.join(BASE_DIR, "shapefiles")
PNG_DIR = os.path.join(BASE_DIR, "output_png")

os.makedirs(OUT_SHAPE_DIR, exist_ok=True)
os.makedirs(PNG_DIR, exist_ok=True)

# 1. Inspect contents of cb_2025_us_all_500k.zip
with zipfile.ZipFile(ZIP_PATH, "r") as zf:
    all_members = zf.namelist()
    print("Files found inside cb_2025_us_all_500k.zip:")
    for m in all_members:
        print(" -", m)

    # Check for nested county zip (e.g., cb_2025_us_county_500k.zip) or GeoPackage (.gpkg)
    nested_county_zips = [m for m in all_members if m.lower().endswith(".zip") and "county" in m.lower()]
    gpkg_files = [m for m in all_members if m.lower().endswith(".gpkg")]
    shp_files = [m for m in all_members if m.lower().endswith(".shp")]

    if nested_county_zips:
        target_zip = nested_county_zips[0]
        print(f"\nReading nested county archive: {target_zip}")
        inner_bytes = io.BytesIO(zf.read(target_zip))
        gdf_us = gpd.read_file(inner_bytes)
    elif gpkg_files:
        target_gpkg = gpkg_files[0]
        print(f"\nReading GeoPackage: {target_gpkg}")
        inner_bytes = io.BytesIO(zf.read(target_gpkg))
        layers = gpd.list_layers(inner_bytes)
        print("GeoPackage layers:\n", layers)
        county_layer = next(
            (l for l in layers["name"] if "county" in str(l).lower()),
            layers["name"].iloc[0]
        )
        inner_bytes.seek(0)
        gdf_us = gpd.read_file(inner_bytes, layer=county_layer)
    elif shp_files:
        target_shp = next((s for s in shp_files if "county" in s.lower()), shp_files[0])
        gdf_us = gpd.read_file(f"zip://{ZIP_PATH}!{target_shp}")
    else:
        raise RuntimeError(f"Could not find a county spatial file inside {ZIP_PATH}: {all_members}")

# 2. Filter to Maryland (STATEFP == '24')
print("\nColumns in county dataset:", list(gdf_us.columns))
state_col = next(c for c in gdf_us.columns if c.upper() in ("STATEFP", "STATEFP20", "STATE"))
gdf_md = gdf_us[gdf_us[state_col].astype(str).str.zfill(2) == "24"].copy()

# 3. Standardize county names to match md_county_monthly_registration.csv ('BALTIMORE CITY' vs 'BALTIMORE COUNTY')
def standardize_md_county(row):
    name = str(row.get("NAME", "")).strip().upper()
    namelsad = str(row.get("NAMELSAD", "")).strip().upper()
    if name == "BALTIMORE":
        return "BALTIMORE CITY" if "CITY" in namelsad else "BALTIMORE COUNTY"
    return name

gdf_md["county"] = gdf_md.apply(standardize_md_county, axis=1)
gdf_md = gdf_md.sort_values("county").reset_index(drop=True)

# 4. Reproject to NAD83 / Maryland State Plane Meters (EPSG:26985)
gdf_md_proj = gdf_md.to_crs(epsg=26985)

# 5. Export both GeoParquet and ESRI Shapefile into /shapefiles/
out_parquet = os.path.join(OUT_SHAPE_DIR, "md_counties_2025.parquet")
out_shp = os.path.join(OUT_SHAPE_DIR, "md_counties_2025.shp")

gdf_md_proj.to_parquet(out_parquet, index=False)
gdf_md_proj.to_file(out_shp, index=False)

print(f"\nExtracted {len(gdf_md_proj)} Maryland jurisdictions:")
print(gdf_md_proj[["GEOID", "county", "NAMELSAD"]].to_string(index=False))
print(f"\nSaved GeoParquet to: {out_parquet}")
print(f"Saved Shapefile to:  {out_shp}")

# 6. Render verification outline map of Maryland's 24 jurisdictions
fig, ax = plt.subplots(figsize=(13, 7.5), dpi=180)
gdf_md_proj.plot(ax=ax, color="#eaf2f8", edgecolor="#2c3e50", linewidth=0.9)

for _, row in gdf_md_proj.iterrows():
    pt = row.geometry.representative_point()
    lbl = row["county"].replace(" COUNTY", "")
    ax.annotate(
        lbl,
        xy=(pt.x, pt.y),
        ha="center",
        va="center",
        fontsize=6.5,
        fontweight="bold",
        color="#1a252f",
    )

ax.set_title("Maryland 24 Jurisdictions (2025 Census Cartographic Boundary — EPSG:26985)", fontsize=12.5, fontweight="bold")
ax.set_axis_off()
plt.tight_layout()

out_png = os.path.join(PNG_DIR, "md_counties_outline_check.png")
plt.savefig(out_png)
plt.show()
print(f"Saved outline verification map to: {out_png}")
