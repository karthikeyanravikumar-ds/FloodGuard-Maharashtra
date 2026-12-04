import math
from pathlib import Path

import geopandas as gpd
import pandas as pd


# ============================================================
# PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

FACILITY_FILE = (
    BASE_DIR
    / "data"
    / "shelters"
    / "potential_evacuation_facilities_3districts_final.geojson"
)


# ============================================================
# LOAD FACILITIES
# ============================================================

def load_facilities():

    if not FACILITY_FILE.exists():
        raise FileNotFoundError(
            f"Facility GeoJSON not found:\n{FACILITY_FILE}"
        )

    facilities = gpd.read_file(FACILITY_FILE)

    if facilities.empty:
        raise ValueError(
            "Facility GeoJSON contains no records."
        )

    return facilities


# ============================================================
# HAVERSINE DISTANCE
# ============================================================

def haversine_km(
    lat1,
    lon1,
    lat2,
    lon2
):

    earth_radius = 6371.0

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        +
        math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    return (
        2
        * earth_radius
        * math.asin(math.sqrt(a))
    )


# ============================================================
# DISTANCE FROM USER
# ============================================================

def calculate_distances(
    facilities,
    user_lat,
    user_lon
):

    facilities = facilities.copy()

    facilities["user_distance_km"] = facilities.apply(
        lambda row: haversine_km(
            user_lat,
            user_lon,
            row.geometry.y,
            row.geometry.x
        ),
        axis=1
    )

    return facilities


# ============================================================
# FILTER UNSUITABLE FACILITIES
# ============================================================

def filter_available_facilities(
    facilities
):

    result = facilities.copy()

    # Remove facilities that intersect the
    # currently available flood layer.

    if "flood_exposure" in result.columns:

        result = result[
            result["flood_exposure"]
            != "EXPOSED"
        ]

    # Remove facilities with poor road accessibility.

    if "road_accessibility" in result.columns:

        result = result[
            result["road_accessibility"]
            != "LOW"
        ]

    return result


# ============================================================
# SCORE FACILITIES
# ============================================================

def score_facilities(
    facilities
):

    facilities = facilities.copy()

    facilities["suitability_score"] = 0.0

    # --------------------------------------------------------
    # Flood safety
    # --------------------------------------------------------

    facilities.loc[
        facilities["flood_exposure"] == "NOT_EXPOSED",
        "suitability_score"
    ] += 40


    # --------------------------------------------------------
    # Road accessibility
    # --------------------------------------------------------

    facilities.loc[
        facilities["road_accessibility"] == "HIGH",
        "suitability_score"
    ] += 30

    facilities.loc[
        facilities["road_accessibility"] == "MEDIUM",
        "suitability_score"
    ] += 15


    # --------------------------------------------------------
    # River distance
    # --------------------------------------------------------

    facilities.loc[
        facilities["river_distance_km"] >= 2,
        "suitability_score"
    ] += 20

    facilities.loc[
        (
            facilities["river_distance_km"] >= 1
        )
        &
        (
            facilities["river_distance_km"] < 2
        ),
        "suitability_score"
    ] += 10


    # --------------------------------------------------------
    # Distance penalty
    # --------------------------------------------------------

    facilities["distance_penalty"] = (
        facilities["user_distance_km"]
        .clip(lower=0, upper=20)
        * 0.5
    )

    facilities["suitability_score"] -= (
        facilities["distance_penalty"]
    )


    facilities["suitability_score"] = (
        facilities["suitability_score"]
        .clip(lower=0, upper=100)
        .round(2)
    )

    return facilities


# ============================================================
# RECOMMEND FACILITIES
# ============================================================

def recommend_facilities(
    user_lat,
    user_lon,
    top_n=5
):

    facilities = load_facilities()

    # Calculate distance
    facilities = calculate_distances(
        facilities,
        user_lat,
        user_lon
    )

    # Remove unsuitable facilities
    available = filter_available_facilities(
        facilities
    )

    if available.empty:
        return available

    # Score
    available = score_facilities(
        available
    )

    # Sort
    available = available.sort_values(
        by=[
            "suitability_score",
            "user_distance_km"
        ],
        ascending=[
            False,
            True
        ]
    )

    return available.head(top_n)


# ============================================================
# SIMPLE TEST
# ============================================================

if __name__ == "__main__":

    # Example location.
    # Replace with actual citizen location
    # when integrating Streamlit.

    TEST_LAT = 20.0000
    TEST_LON = 79.5000

    print("=" * 65)
    print("EVACUATION FACILITY RECOMMENDATION TEST")
    print("=" * 65)

    results = recommend_facilities(
        TEST_LAT,
        TEST_LON,
        top_n=5
    )

    if results.empty:

        print(
            "\nNo suitable facilities available."
        )

    else:

        columns = [
            "facility_name",
            "district",
            "facility_type",
            "user_distance_km",
            "flood_exposure",
            "river_distance_km",
            "road_accessibility",
            "shelter_suitability",
            "suitability_score"
        ]

        print(
            results[columns]
            .to_string(index=False)
        )