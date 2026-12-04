import pandas as pd
import json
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
    / "potential_evacuation_facilities_3districts.geojson"
)


# ============================================================
# CHECK INPUT FILE
# ============================================================

print("=" * 60)
print("CSV → GEOJSON CONVERTER")
print("=" * 60)

print(f"\nProject folder:")
print(BASE_DIR)

print(f"\nInput file:")
print(INPUT_FILE)

if not INPUT_FILE.exists():
    print("\nERROR: CSV file not found!")
    print("\nFiles currently available in data/shelters:")

    shelters_folder = BASE_DIR / "data" / "shelters"

    for file in shelters_folder.iterdir():
        print(" -", file.name)

    raise FileNotFoundError(
        f"\nCSV not found:\n{INPUT_FILE}"
    )


# ============================================================
# LOAD CSV
# ============================================================

print("\nLoading CSV...")

df = pd.read_csv(INPUT_FILE)

print(f"Total records: {len(df)}")


# ============================================================
# REQUIRED COLUMNS
# ============================================================

required_columns = [
    "facility_id",
    "facility_name",
    "facility_type",
    "district",
    "latitude",
    "longitude"
]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing columns: {missing_columns}"
    )


# ============================================================
# CLEAN COORDINATES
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
# VALID COORDINATES
# ============================================================

valid_df = df[
    df["latitude"].notna()
    & df["longitude"].notna()
    & df["latitude"].between(-90, 90)
    & df["longitude"].between(-180, 180)
].copy()


invalid_count = len(df) - len(valid_df)


print("\nCoordinate validation:")
print(f"Valid coordinates   : {len(valid_df)}")
print(f"Missing/invalid     : {invalid_count}")


# ============================================================
# CREATE GEOJSON FEATURES
# ============================================================

features = []


for _, row in valid_df.iterrows():

    properties = row.to_dict()

    latitude = properties.pop("latitude")
    longitude = properties.pop("longitude")

    # Convert pandas NaN → JSON null
    properties = {
        key: (
            None
            if pd.isna(value)
            else value
        )
        for key, value in properties.items()
    }

    feature = {
        "type": "Feature",

        "geometry": {
            "type": "Point",
            "coordinates": [
                float(longitude),
                float(latitude)
            ]
        },

        "properties": properties
    }

    features.append(feature)


# ============================================================
# CREATE GEOJSON
# ============================================================

geojson = {
    "type": "FeatureCollection",
    "features": features
}


# ============================================================
# SAVE
# ============================================================

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

with open(
    OUTPUT_FILE,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        geojson,
        file,
        indent=2,
        ensure_ascii=False
    )


# ============================================================
# SUMMARY
# ============================================================

print("\n" + "=" * 60)
print("GEOJSON CREATED SUCCESSFULLY")
print("=" * 60)

print(f"\nOutput:")
print(OUTPUT_FILE)

print(f"\nMapped facilities: {len(features)}")
print(f"Unmapped facilities: {invalid_count}")


# ============================================================
# DISTRICT SUMMARY
# ============================================================

print("\nDistrict-wise mapped facilities:")

district_summary = (
    valid_df
    .groupby("district")
    .size()
)

print(district_summary.to_string())


# ============================================================
# FACILITY TYPE SUMMARY
# ============================================================

print("\nFacility type summary:")

facility_summary = (
    valid_df
    .groupby("facility_type")
    .size()
)

print(facility_summary.to_string())


# ============================================================
# VALIDATE GEOJSON
# ============================================================

print("\nValidating GeoJSON...")

with open(
    OUTPUT_FILE,
    "r",
    encoding="utf-8"
) as file:

    check = json.load(file)


assert check["type"] == "FeatureCollection"

assert len(
    check["features"]
) == len(features)

print("GeoJSON validation: PASSED")

print("\nDone.")