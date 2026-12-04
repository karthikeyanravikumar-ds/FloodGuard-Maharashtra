import pandas as pd
from pathlib import Path


# ============================================================
# PROJECT ROOT
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]


# ============================================================
# FILE PATHS
# ============================================================

INPUT_FILE = (
    BASE_DIR
    / "data"
    / "shelters"
    / "potential_evacuation_facilities_3districts_master.csv"
)

OUTPUT_FILE = (
    BASE_DIR
    / "data"
    / "shelters"
    / "facilities_coordinate_enrichment.csv"
)


# ============================================================
# LOAD MASTER DATASET
# ============================================================

print("=" * 65)
print("FACILITY COORDINATE ENRICHMENT")
print("=" * 65)

print("\nLoading master CSV...")

df = pd.read_csv(INPUT_FILE)

print(f"Total facilities: {len(df)}")


# ============================================================
# CONVERT COORDINATES
# ============================================================

df["latitude"] = pd.to_numeric(
    df["latitude"],
    errors="coerce"
)

df["longitude"] = pd.to_numeric(
    df["longitude"],
    errors="coerce"
)


# ============================================================
# IDENTIFY MISSING COORDINATES
# ============================================================

missing = df[
    df["latitude"].isna()
    | df["longitude"].isna()
].copy()


print(
    f"\nFacilities already mapped: "
    f"{len(df) - len(missing)}"
)

print(
    f"Facilities requiring coordinates: "
    f"{len(missing)}"
)


# ============================================================
# CREATE SEARCH QUERY
# ============================================================

def create_search_query(row):

    parts = []

    if pd.notna(row.get("facility_name")):
        parts.append(str(row["facility_name"]))

    if pd.notna(row.get("village_city")):
        parts.append(str(row["village_city"]))

    if pd.notna(row.get("taluka")):
        parts.append(str(row["taluka"]))

    if pd.notna(row.get("district")):
        parts.append(str(row["district"]))

    parts.append("Maharashtra")
    parts.append("India")

    return ", ".join(parts)


missing["geocoding_query"] = missing.apply(
    create_search_query,
    axis=1
)


# ============================================================
# ADD VERIFICATION FIELDS
# ============================================================

missing["geocoded_latitude"] = None
missing["geocoded_longitude"] = None
missing["geocoding_status"] = "PENDING"
missing["coordinate_source"] = ""
missing["coordinate_confidence"] = ""


# ============================================================
# SELECT USEFUL COLUMNS
# ============================================================

output_columns = [
    "facility_id",
    "facility_name",
    "facility_type",
    "district",
    "taluka",
    "village_city",
    "geocoding_query",
    "geocoded_latitude",
    "geocoded_longitude",
    "geocoding_status",
    "coordinate_source",
    "coordinate_confidence"
]

missing = missing[output_columns]


# ============================================================
# SAVE
# ============================================================

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

missing.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8"
)


# ============================================================
# SUMMARY
# ============================================================

print("\n" + "=" * 65)
print("ENRICHMENT FILE CREATED")
print("=" * 65)

print(f"\nOutput:")
print(OUTPUT_FILE)

print(f"\nRecords requiring coordinates: {len(missing)}")

print("\nFacility types:")

print(
    missing["facility_type"]
    .value_counts()
    .to_string()
)

print("\nDistricts:")

print(
    missing["district"]
    .value_counts()
    .to_string()
)

print("\nDone.")