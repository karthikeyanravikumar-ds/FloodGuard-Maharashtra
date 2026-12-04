import pandas as pd
import geopandas as gpd
from pathlib import Path
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from shapely.geometry import Point
import time


# ============================================================
# PROJECT
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

SHELTER_DIR = BASE_DIR / "data" / "shelters"
EXTERNAL_DIR = BASE_DIR / "data" / "external"


MASTER_CSV = (
    SHELTER_DIR /
    "potential_evacuation_facilities_3districts_master.csv"
)

ENRICHMENT_CSV = (
    SHELTER_DIR /
    "facilities_coordinate_enrichment.csv"
)

FINAL_CSV = (
    SHELTER_DIR /
    "potential_evacuation_facilities_3districts_final.csv"
)

FINAL_GEOJSON = (
    SHELTER_DIR /
    "potential_evacuation_facilities_3districts_final.geojson"
)

FLOOD_FILE = EXTERNAL_DIR / "flood_area.geojson"

RIVER_FILE = EXTERNAL_DIR / "river_network_in_district.geojson"

ROAD_FILE = EXTERNAL_DIR / "road.geojson"


print("=" * 70)
print("AI-GIS FACILITY PIPELINE")
print("=" * 70)


# ============================================================
# 1. LOAD MASTER CSV
# ============================================================

print("\n[1/7] Loading master facility dataset...")

df = pd.read_csv(MASTER_CSV)

print(f"Total facilities: {len(df)}")


# ============================================================
# 2. CLEAN COORDINATES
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
# 3. GEOCODE MISSING COORDINATES
# ============================================================

print("\n[2/7] Checking coordinates...")

missing_mask = (
    df["latitude"].isna()
    | df["longitude"].isna()
)

missing = df[missing_mask].copy()

print(
    f"Already mapped: "
    f"{len(df) - len(missing)}"
)

print(
    f"Need coordinates: "
    f"{len(missing)}"
)


# ------------------------------------------------------------
# Geocoder
# ------------------------------------------------------------

geolocator = Nominatim(
    user_agent="ai_gis_flood_welfare_student_project"
)

geocode = RateLimiter(
    geolocator.geocode,
    min_delay_seconds=1.1,
    swallow_exceptions=True
)


def build_query(row):

    parts = []

    for column in [
        "facility_name",
        "village_city",
        "taluka",
        "district"
    ]:

        value = row.get(column)

        if pd.notna(value):
            value = str(value).strip()

            if value:
                parts.append(value)

    parts.extend([
        "Maharashtra",
        "India"
    ])

    return ", ".join(parts)


geocoded_count = 0


for index, row in missing.iterrows():

    query = build_query(row)

    print(
        f"\nSearching: {query}"
    )

    location = geocode(query)

    if location:

        missing.loc[index, "latitude"] = (
            location.latitude
        )

        missing.loc[index, "longitude"] = (
            location.longitude
        )

        missing.loc[
            index,
            "verification_status"
        ] = "GEOCODED_PENDING_VERIFICATION"

        missing.loc[
            index,
            "coordinate_source"
        ] = "OpenStreetMap_Nominatim"

        missing.loc[
            index,
            "coordinate_confidence"
        ] = "PENDING"

        geocoded_count += 1

        print(
            f"  FOUND: "
            f"{location.latitude}, "
            f"{location.longitude}"
        )

    else:

        missing.loc[
            index,
            "verification_status"
        ] = "COORDINATE_NOT_FOUND"

        missing.loc[
            index,
            "coordinate_source"
        ] = ""

        print("  NOT FOUND")


# ============================================================
# 4. MERGE COORDINATES
# ============================================================

print("\n[3/7] Merging coordinates...")


# ------------------------------------------------------------
# Make sure metadata columns exist in MASTER DATA
# ------------------------------------------------------------

if "verification_status" not in df.columns:
    df["verification_status"] = ""

if "coordinate_source" not in df.columns:
    df["coordinate_source"] = ""

if "coordinate_confidence" not in df.columns:
    df["coordinate_confidence"] = ""


# ------------------------------------------------------------
# Make sure metadata columns exist in MISSING DATA
# ------------------------------------------------------------

if "verification_status" not in missing.columns:
    missing["verification_status"] = "PENDING"

if "coordinate_source" not in missing.columns:
    missing["coordinate_source"] = ""

if "coordinate_confidence" not in missing.columns:
    missing["coordinate_confidence"] = ""


# ------------------------------------------------------------
# Merge missing-coordinate results back into master dataset
# ------------------------------------------------------------

for index in missing.index:

    df.loc[index, "latitude"] = (
        missing.loc[index, "latitude"]
    )

    df.loc[index, "longitude"] = (
        missing.loc[index, "longitude"]
    )

    df.loc[index, "verification_status"] = (
        missing.loc[index, "verification_status"]
    )

    df.loc[index, "coordinate_source"] = (
        missing.loc[index, "coordinate_source"]
    )

    df.loc[index, "coordinate_confidence"] = (
        missing.loc[index, "coordinate_confidence"]
    )


# ------------------------------------------------------------
# Mark existing coordinates
# ------------------------------------------------------------

existing_mask = ~missing_mask

df.loc[
    existing_mask,
    "coordinate_source"
] = df.loc[
    existing_mask,
    "coordinate_source"
].replace("", "Original_dataset")

df.loc[
    existing_mask,
    "verification_status"
] = df.loc[
    existing_mask,
    "verification_status"
].replace("", "SOURCE_VERIFIED")


# ------------------------------------------------------------
# Summary
# ------------------------------------------------------------

final_coordinate_mask = (
    df["latitude"].notna()
    & df["longitude"].notna()
)

print(
    f"Facilities with coordinates: "
    f"{final_coordinate_mask.sum()}"
)

print(
    f"Facilities still coordinate-pending: "
    f"{len(df) - final_coordinate_mask.sum()}"
)


# ============================================================
# 5. CREATE GEODATAFRAME
# ============================================================

print("\n[4/7] Creating spatial layer...")

valid = df[
    df["latitude"].notna()
    & df["longitude"].notna()
    & df["latitude"].between(-90, 90)
    & df["longitude"].between(-180, 180)
].copy()


geometry = [
    Point(lon, lat)
    for lon, lat in zip(
        valid["longitude"],
        valid["latitude"]
    )
]


facilities = gpd.GeoDataFrame(
    valid,
    geometry=geometry,
    crs="EPSG:4326"
)


print(
    f"Facilities with coordinates: "
    f"{len(facilities)}"
)


# ============================================================
# 6. FLOOD EXPOSURE
# ============================================================

print("\n[5/7] Calculating flood exposure...")

facilities["flood_exposure"] = "NOT_CALCULATED"


if FLOOD_FILE.exists():

    try:

        flood = gpd.read_file(
            FLOOD_FILE
        )

        if not flood.empty:

            flood = flood.to_crs(
                facilities.crs
            )

            facilities["flood_exposure"] = (
                facilities.geometry
                .apply(
                    lambda point:
                    "EXPOSED"
                    if flood.contains(point).any()
                    else "NOT_EXPOSED"
                )
            )

            print(
                "Flood exposure calculated."
            )

        else:

            print(
                "Flood layer is empty."
            )

    except Exception as e:

        print(
            f"Flood calculation skipped: {e}"
        )

else:

    print(
        "Flood layer not found."
    )


# ============================================================
# 7. RIVER DISTANCE
# ============================================================

print("\n[6/7] Calculating river distance...")

facilities[
    "river_distance_km"
] = None


if RIVER_FILE.exists():

    try:

        rivers = gpd.read_file(
            RIVER_FILE
        )

        if not rivers.empty:

            # Project to metric CRS
            facilities_m = facilities.to_crs(
                "EPSG:32644"
            )

            rivers_m = rivers.to_crs(
                "EPSG:32644"
            )

            river_union = rivers_m.geometry.union_all()

            facilities_m[
                "river_distance_km"
            ] = (
                facilities_m.geometry
                .distance(river_union)
                / 1000
            )

            facilities[
                "river_distance_km"
            ] = facilities_m[
                "river_distance_km"
            ].round(3).values

            print(
                "River distance calculated."
            )

        else:

            print(
                "River layer is empty."
            )

    except Exception as e:

        print(
            f"River calculation skipped: {e}"
        )

else:

    print(
        "River layer not found."
    )


# ============================================================
# 8. ROAD ACCESSIBILITY
# ============================================================

print("\n[7/7] Calculating road accessibility...")

facilities[
    "road_accessibility"
] = "NOT_CALCULATED"


if ROAD_FILE.exists():

    try:

        roads = gpd.read_file(
            ROAD_FILE
        )

        if not roads.empty:

            facilities_m = facilities.to_crs(
                "EPSG:32644"
            )

            roads_m = roads.to_crs(
                "EPSG:32644"
            )

            road_union = roads_m.geometry.union_all()

            distance_m = (
                facilities_m.geometry
                .distance(road_union)
            )

            facilities[
                "road_accessibility"
            ] = distance_m.apply(
                lambda x:
                "HIGH"
                if x <= 100
                else (
                    "MEDIUM"
                    if x <= 500
                    else "LOW"
                )
            ).values

            facilities[
                "nearest_road_distance_m"
            ] = distance_m.round(2).values

            print(
                "Road accessibility calculated."
            )

        else:

            print(
                "Road layer is empty."
            )

    except Exception as e:

        print(
            f"Road calculation skipped: {e}"
        )

else:

    print(
        "Road layer not found."
    )


# ============================================================
# 9. SHELTER SUITABILITY
# ============================================================

facilities[
    "shelter_suitability"
] = "REVIEW"


def calculate_suitability(row):

    score = 0

    # Flood
    if row.get("flood_exposure") == "NOT_EXPOSED":
        score += 2

    # Road
    if row.get("road_accessibility") == "HIGH":
        score += 2

    elif row.get("road_accessibility") == "MEDIUM":
        score += 1

    # River
    river_distance = row.get(
        "river_distance_km"
    )

    if pd.notna(river_distance):

        if river_distance >= 2:
            score += 2

        elif river_distance >= 1:
            score += 1

    if score >= 5:
        return "HIGHER_SUITABILITY"

    elif score >= 3:
        return "MODERATE_SUITABILITY"

    return "REVIEW"


facilities[
    "shelter_suitability"
] = facilities.apply(
    calculate_suitability,
    axis=1
)


# ============================================================
# 10. SAVE FINAL CSV
# ============================================================

print("\nSaving final CSV...")

final_df = pd.DataFrame(
    facilities.drop(
        columns="geometry"
    )
)

final_df.to_csv(
    FINAL_CSV,
    index=False,
    encoding="utf-8"
)


# ============================================================
# 11. SAVE FINAL GEOJSON
# ============================================================

print("\nSaving final GeoJSON...")

facilities.to_file(
    FINAL_GEOJSON,
    driver="GeoJSON"
)


# ============================================================
# FINAL REPORT
# ============================================================

print("\n")
print("=" * 70)
print("PIPELINE COMPLETED")
print("=" * 70)

print(
    f"\nOriginal records: "
    f"{len(df)}"
)

print(
    f"Facilities with coordinates: "
    f"{len(facilities)}"
)

print(
    f"Geocoded during this run: "
    f"{geocoded_count}"
)

print(
    f"Still without coordinates: "
    f"{len(df) - len(facilities)}"
)

print(
    f"\nFinal CSV:\n{FINAL_CSV}"
)

print(
    f"\nFinal GeoJSON:\n{FINAL_GEOJSON}"
)

print("\nFlood exposure:")
print(
    facilities[
        "flood_exposure"
    ].value_counts(
        dropna=False
    ).to_string()
)

print("\nRoad accessibility:")
print(
    facilities[
        "road_accessibility"
    ].value_counts(
        dropna=False
    ).to_string()
)

print("\nShelter suitability:")
print(
    facilities[
        "shelter_suitability"
    ].value_counts(
        dropna=False
    ).to_string()
)

print("\n" + "=" * 70)
print("DONE")
print("=" * 70)