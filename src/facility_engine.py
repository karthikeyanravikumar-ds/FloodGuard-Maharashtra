import math
from pathlib import Path

import geopandas as gpd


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

_CACHED_FACILITIES = None


def load_facilities():
    global _CACHED_FACILITIES
    if _CACHED_FACILITIES is not None:
        return _CACHED_FACILITIES.copy()

    if not FACILITY_FILE.exists():
        raise FileNotFoundError(
            f"Facility file not found:\n{FACILITY_FILE}"
        )

    facilities = gpd.read_file(FACILITY_FILE)

    if facilities.empty:
        raise ValueError(
            "Facility GeoJSON is empty."
        )

    _CACHED_FACILITIES = facilities
    return _CACHED_FACILITIES.copy()


# ============================================================
# HAVERSINE DISTANCE
# ============================================================

def haversine_km(
    lat1,
    lon1,
    lat2,
    lon2
):

    radius = 6371.0

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        +
        math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return (
        2
        * radius
        * math.asin(math.sqrt(a))
    )


# ============================================================
# ADD USER DISTANCE
# ============================================================

def add_user_distance(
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
# CLASSIFY FACILITY ROLE
# ============================================================

def classify_facility_role(row):

    facility_type = str(
        row.get("facility_type", "")
    ).lower()

    shelter_candidate = str(
        row.get("shelter_candidate", "")
    ).upper()

    facility_role = str(
        row.get("facility_role", "")
    ).lower()


    # Official shelter
    if (
        "official shelter" in facility_type
        or shelter_candidate == "YES"
        and "shelter" in facility_role
    ):
        return "OFFICIAL_SHELTER"


    # Potential evacuation facility
    if shelter_candidate == "YES":

        return "POTENTIAL_EVACUATION_FACILITY"


    # Healthcare
    if "health" in facility_type:

        return "HEALTHCARE"


    # Education facilities
    if (
        "school" in facility_type
        or "college" in facility_type
        or "education" in facility_type
    ):

        return "POTENTIAL_EVACUATION_FACILITY"


    # Government facilities
    if "rest house" in facility_type:

        return "POTENTIAL_EVACUATION_FACILITY"


    return "OTHER"


# ============================================================
# ADD ROLE
# ============================================================

def classify_facilities(facilities):

    facilities = facilities.copy()

    facilities["system_facility_role"] = (
        facilities.apply(
            classify_facility_role,
            axis=1
        )
    )

    return facilities


# ============================================================
# FILTER FACILITIES
# ============================================================

def get_facilities(
    role=None
):

    facilities = load_facilities()

    facilities = classify_facilities(
        facilities
    )

    if role is not None:

        facilities = facilities[
            facilities["system_facility_role"]
            == role
        ]

    return facilities


# ============================================================
# RECOMMEND EMERGENCY FACILITIES
# ============================================================

def recommend_emergency_facilities(
    user_lat,
    user_lon,
    top_n=5
):

    facilities = get_facilities()

    facilities = add_user_distance(
        facilities,
        user_lat,
        user_lon
    )


    # --------------------------------------------------------
    # Remove flood-exposed facilities
    # --------------------------------------------------------

    if "flood_exposure" in facilities.columns:

        facilities = facilities[
            facilities["flood_exposure"]
            != "EXPOSED"
        ]


    # --------------------------------------------------------
    # Score
    # --------------------------------------------------------

    facilities["facility_score"] = 0.0


    # Flood
    facilities.loc[
        facilities["flood_exposure"]
        == "NOT_EXPOSED",
        "facility_score"
    ] += 40


    # Road
    facilities.loc[
        facilities["road_accessibility"]
        == "HIGH",
        "facility_score"
    ] += 30

    facilities.loc[
        facilities["road_accessibility"]
        == "MEDIUM",
        "facility_score"
    ] += 15


    # River
    facilities.loc[
        facilities["river_distance_km"]
        >= 2,
        "facility_score"
    ] += 20

    facilities.loc[
        (
            facilities["river_distance_km"]
            >= 1
        )
        &
        (
            facilities["river_distance_km"]
            < 2
        ),
        "facility_score"
    ] += 10


    # Distance penalty
    facilities["facility_score"] -= (
        facilities["user_distance_km"]
        .clip(
            lower=0,
            upper=20
        )
        * 0.5
    )


    facilities["facility_score"] = (
        facilities["facility_score"]
        .clip(
            lower=0,
            upper=100
        )
        .round(2)
    )


    # --------------------------------------------------------
    # Sort
    # --------------------------------------------------------

    facilities = facilities.sort_values(
        by=[
            "facility_score",
            "user_distance_km"
        ],
        ascending=[
            False,
            True
        ]
    )


    return facilities.head(top_n)


# ============================================================
# RECOMMEND EVACUATION FACILITIES ONLY
# ============================================================

def recommend_evacuation_facilities(
    user_lat,
    user_lon,
    top_n=5
):

    facilities = get_facilities(
        role="POTENTIAL_EVACUATION_FACILITY"
    )

    facilities = add_user_distance(
        facilities,
        user_lat,
        user_lon
    )

    if facilities.empty:

        return facilities


    # Flood filtering

    if "flood_exposure" in facilities.columns:

        facilities = facilities[
            facilities["flood_exposure"]
            != "EXPOSED"
        ]


    # Road filtering

    if "road_accessibility" in facilities.columns:

        facilities = facilities[
            facilities["road_accessibility"]
            != "LOW"
        ]


    facilities["facility_score"] = 0.0


    facilities.loc[
        facilities["flood_exposure"]
        == "NOT_EXPOSED",
        "facility_score"
    ] += 40


    facilities.loc[
        facilities["road_accessibility"]
        == "HIGH",
        "facility_score"
    ] += 30


    facilities.loc[
        facilities["road_accessibility"]
        == "MEDIUM",
        "facility_score"
    ] += 15


    facilities.loc[
        facilities["river_distance_km"]
        >= 2,
        "facility_score"
    ] += 20


    facilities["facility_score"] -= (
        facilities["user_distance_km"]
        .clip(
            lower=0,
            upper=20
        )
        * 0.5
    )


    facilities["facility_score"] = (
        facilities["facility_score"]
        .clip(
            lower=0,
            upper=100
        )
        .round(2)
    )


    facilities = facilities.sort_values(
        by=[
            "facility_score",
            "user_distance_km"
        ],
        ascending=[
            False,
            True
        ]
    )


    return facilities.head(top_n)


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 65)
    print("FACILITY ENGINE TEST")
    print("=" * 65)


    facilities = classify_facilities(
        load_facilities()
    )


    print("\nFacility role distribution:")

    print(
        facilities[
            "system_facility_role"
        ]
        .value_counts()
        .to_string()
    )


    print("\nMapped facilities:")

    print(
        facilities[
            [
                "facility_name",
                "facility_type",
                "system_facility_role"
            ]
        ]
        .to_string(index=False)
    )


    # Example test location
    TEST_LAT = 20.0000
    TEST_LON = 79.5000


    print("\nRecommended emergency facilities:")

    results = recommend_emergency_facilities(
        TEST_LAT,
        TEST_LON,
        top_n=5
    )


    if results.empty:

        print(
            "No eligible facilities found."
        )

    else:

        print(
            results[
                [
                    "facility_name",
                    "district",
                    "system_facility_role",
                    "user_distance_km",
                    "flood_exposure",
                    "road_accessibility",
                    "facility_score"
                ]
            ]
            .to_string(index=False)
        )