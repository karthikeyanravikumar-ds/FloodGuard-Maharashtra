from pathlib import Path

import geopandas as gpd
import pandas as pd


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

AI_FILE = (
    BASE_DIR
    / "data"
    / "external"
    / "village_ai_final.geojson"
)

VILLAGE_FILE = (
    BASE_DIR
    / "data"
    / "external"
    / "villages.geojson"
)

OUTPUT_FILE = (
    BASE_DIR
    / "data"
    / "external"
    / "village_ai_final_fixed.geojson"
)


# ============================================================
# HELPERS
# ============================================================

def normalize(value):

    if pd.isna(value):
        return ""

    return (
        str(value)
        .strip()
        .lower()
        .replace("'", "")
        .replace(".", "")
        .replace("-", " ")
        .replace("_", " ")
    )


# ============================================================
# MAIN
# ============================================================

print("=" * 70)
print("REPAIR VILLAGE GEOMETRY")
print("=" * 70)


# ------------------------------------------------------------
# LOAD AI DATASET
# ------------------------------------------------------------

print("\nLoading AI village dataset...")

ai = gpd.read_file(
    AI_FILE
)

print(
    f"AI records: {len(ai)}"
)

print(
    f"AI geometry null: "
    f"{ai.geometry.isna().sum()}"
)


# ------------------------------------------------------------
# LOAD SPATIAL VILLAGE DATASET
# ------------------------------------------------------------

print("\nLoading spatial village dataset...")

villages = gpd.read_file(
    VILLAGE_FILE
)

print(
    f"Spatial village records: "
    f"{len(villages)}"
)

print(
    f"Spatial CRS: "
    f"{villages.crs}"
)


# ------------------------------------------------------------
# NORMALIZE MATCHING FIELDS
# ------------------------------------------------------------

ai["_village_key"] = (
    ai["village"]
    .apply(normalize)
)

ai["_district_key"] = (
    ai["district"]
    .apply(normalize)
)

villages["_village_key"] = (
    villages["village"]
    .apply(normalize)
)

villages["_district_key"] = (
    villages["district"]
    .apply(normalize)
)


# ------------------------------------------------------------
# CREATE GEOMETRY LOOKUP
# ------------------------------------------------------------

print("\nMatching villages...")


lookup = villages[
    [
        "_village_key",
        "_district_key",
        "geometry"
    ]
].copy()


lookup = lookup.drop_duplicates(
    subset=[
        "_village_key",
        "_district_key"
    ]
)


# ------------------------------------------------------------
# REMOVE EMPTY GEOMETRY FROM AI DATASET
# ------------------------------------------------------------

# We intentionally remove the null geometry column
# because the AI dataset has no usable geometry.

ai_attributes = ai.drop(
    columns=["geometry"],
    errors="ignore"
)


# ------------------------------------------------------------
# MERGE ATTRIBUTES + SPATIAL GEOMETRY
# ------------------------------------------------------------

merged = ai_attributes.merge(
    lookup,
    on=[
        "_village_key",
        "_district_key"
    ],
    how="left"
)


# ------------------------------------------------------------
# CONVERT TO GEODATAFRAME
# ------------------------------------------------------------

merged = gpd.GeoDataFrame(
    merged,
    geometry="geometry",
    crs=villages.crs
)


# ------------------------------------------------------------
# MATCHING STATISTICS
# ------------------------------------------------------------

matched = (
    merged.geometry.notna()
).sum()

unmatched = (
    merged.geometry.isna()
).sum()


print("\nMatching result:")
print(
    f"Matched: {matched}"
)

print(
    f"Unmatched: {unmatched}"
)


# ------------------------------------------------------------
# SHOW UNMATCHED VILLAGES
# ------------------------------------------------------------

if unmatched > 0:

    print("\nUnmatched villages:")

    print(
        merged.loc[
            merged.geometry.isna(),
            [
                "village",
                "district"
            ]
        ]
        .to_string(
            index=False
        )
    )


# ------------------------------------------------------------
# CONVERT TO WGS84
# ------------------------------------------------------------

merged = merged.to_crs(
    "EPSG:4326"
)


# ------------------------------------------------------------
# REMOVE HELPER COLUMNS
# ------------------------------------------------------------

merged = merged.drop(
    columns=[
        "_village_key",
        "_district_key"
    ],
    errors="ignore"
)


# ------------------------------------------------------------
# SAVE
# ------------------------------------------------------------

merged.to_file(
    OUTPUT_FILE,
    driver="GeoJSON"
)


# ------------------------------------------------------------
# FINAL VALIDATION
# ------------------------------------------------------------

print("\nSaved repaired dataset:")
print(
    OUTPUT_FILE
)

print("\nFinal geometry:")

print(
    merged.geometry.geom_type
    .value_counts(
        dropna=False
    )
    .to_dict()
)

print(
    f"\nFinal records: "
    f"{len(merged)}"
)

print(
    f"Final null geometries: "
    f"{merged.geometry.isna().sum()}"
)

print("\nDONE")