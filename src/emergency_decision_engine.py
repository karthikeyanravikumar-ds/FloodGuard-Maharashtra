from pathlib import Path
import sys

import geopandas as gpd


# ============================================================
# PROJECT PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

FACILITY_FILE = (
    BASE_DIR
    / "data"
    / "shelters"
    / "potential_evacuation_facilities_3districts_final.geojson"
)

VILLAGE_FILE = (
    BASE_DIR
    / "data"
    / "external"
    / "village_ai_final_fixed.geojson"
)


# ============================================================
# IMPORT PROJECT MODULES
# ============================================================

sys.path.append(
    str(BASE_DIR / "src")
)

from src.flood_route_engine import (
    calculate_lower_risk_route
)


# ============================================================
# LOAD DATA
# ============================================================

def load_facilities():

    return gpd.read_file(
        FACILITY_FILE
    )


def load_villages():

    return gpd.read_file(
        VILLAGE_FILE
    )


# ============================================================
# FIND VILLAGE
# ============================================================

# ============================================================
# VILLAGE NAME ALIASES
# ============================================================

# User-facing / common names that differ from the names used
# in the repaired village GeoJSON.
#
# Wadsa is represented in the project village layer as
# "Municipal Council Desaiganj".
VILLAGE_ALIASES = {
    "wadsa": "Municipal Council Desaiganj",
}


def get_village_context(
    village_name,
    district=None
):

    villages = load_villages()

    requested_village = str(village_name).strip()

    # Resolve common/user-facing village names to the exact
    # village name used by the GIS layer.
    normalized_village = VILLAGE_ALIASES.get(
        requested_village.casefold(),
        requested_village,
    )

    mask = (
        villages["village"]
        .astype(str)
        .str.strip()
        .str.casefold()
        == normalized_village.casefold()
    )

    if district:

        district_mask = (
            villages["district"]
            .astype(str)
            .str.strip()
            .str.lower()
            == district.strip().lower()
        )

        mask = mask & district_mask

    matches = villages[
        mask
    ]

    if matches.empty:

        raise ValueError(
            f"Village not found: "
            f"{village_name}"
        )

    village = matches.iloc[0]

    point = village.geometry.representative_point()

    return {
        # Preserve the user-facing name (e.g. "Wadsa") while the
        # lookup internally uses the GIS name "Municipal Council Desaiganj".
        "village": requested_village,
        "gis_village_name": village["village"],
        "district": village["district"],
        "latitude": point.y,
        "longitude": point.x,
        "vulnerability_score": village[
            "vulnerability_score"
        ],
        "welfare_priority": village[
            "welfare_priority"
        ],
        "flood_exposure_pct": village[
            "flood_exposure_pct"
        ],
        "service_gap_score": village[
            "service_gap_score"
        ],
    }


# ============================================================
# FACILITY TYPE
# ============================================================

def get_facility_category(row):

    facility_type = str(
        row.get(
            "facility_type",
            ""
        )
    ).lower()

    role = str(
        row.get(
            "facility_role",
            ""
        )
    ).lower()

    if "health" in facility_type:

        return "HEALTHCARE"

    if (
        "shelter" in facility_type
        or "shelter" in role
    ):

        return "SHELTER"

    if (
        "school" in facility_type
        or "college" in facility_type
        or "education" in facility_type
    ):

        return "EDUCATION"

    if "rest house" in facility_type:

        return "REST_HOUSE"

    return "OTHER"


# ============================================================
# FIND FACILITY
# ============================================================

def get_facility(
    facility_name
):

    facilities = load_facilities()

    # 1. Exact match
    mask = (
        facilities["facility_name"]
        .astype(str)
        .str.strip()
        .str.lower()
        == facility_name.strip().lower()
    )
    matches = facilities[mask]

    # 2. Normalized punctuation match (ignoring commas/extra spaces)
    if matches.empty:
        req_clean = facility_name.strip().lower().replace(",", " ").replace("  ", " ")
        norm_names = facilities["facility_name"].astype(str).str.lower().str.replace(",", " ").str.replace("  ", " ").str.strip()
        matches = facilities[norm_names == req_clean]

    # 3. Substring match
    if matches.empty:
        matches = facilities[facilities["facility_name"].astype(str).str.lower().str.contains(facility_name.strip().lower(), regex=False)]

    if matches.empty:
        raise ValueError(
            f"Facility not found: {facility_name}"
        )

    facility = matches.iloc[0]

    return {
        "facility_name": facility[
            "facility_name"
        ],
        "facility_type": facility[
            "facility_type"
        ],
        "category": get_facility_category(
            facility
        ),
        "district": facility[
            "district"
        ],
        "latitude": float(
            facility["latitude"]
        ),
        "longitude": float(
            facility["longitude"]
        ),
    }


# ============================================================
# EMERGENCY DECISION
# ============================================================

def generate_emergency_decision(
    village_name,
    district,
    facility_name
):

    # --------------------------------------------------------
    # Village
    # --------------------------------------------------------

    village = get_village_context(
        village_name,
        district
    )

    # --------------------------------------------------------
    # Facility
    # --------------------------------------------------------

    facility = get_facility(
        facility_name
    )

    # --------------------------------------------------------
    # Route
    # --------------------------------------------------------

    route = calculate_lower_risk_route(

        village["latitude"],
        village["longitude"],

        facility["latitude"],
        facility["longitude"]
    )

    if route is None:

        return {
            "status": "NO_ROUTE",
            "village": village,
            "facility": facility,
        }

    # --------------------------------------------------------
    # Emergency guidance
    # --------------------------------------------------------

    if route["route_risk"] == "HIGH":

        guidance = (
            "Route has elevated GIS risk. "
            "Follow official emergency instructions "
            "and avoid flooded or visibly unsafe roads."
        )

    elif route["route_risk"] == "MODERATE":

        guidance = (
            "Route has moderate GIS risk. "
            "Check current local conditions and "
            "follow official emergency instructions."
        )

    else:

        guidance = (
            "No elevated flood or river exposure "
            "was detected on the calculated route "
            "using the current GIS layers. "
            "Follow official emergency instructions."
        )

    # --------------------------------------------------------
    # Final decision object
    # --------------------------------------------------------

    return {

        "status": "ROUTE_AVAILABLE",

        "village": village,

        "facility": facility,

        "route": route,

        "decision": {

            "recommended_action":
                "TRAVEL_TO_RECOMMENDED_FACILITY",

            "route_risk":
                route["route_risk"],

            "guidance":
                guidance,

            "is_official_safety_clearance":
                False,

            "risk_basis": [
                "Flood GIS layer",
                "River proximity",
                "Road network"
            ]
        }
    }


# ============================================================
# DISPLAY
# ============================================================

def print_decision(
    decision
):

    print("\n")
    print("=" * 70)
    print("EMERGENCY DECISION SUPPORT")
    print("=" * 70)

    if decision["status"] != "ROUTE_AVAILABLE":

        print(
            "\nStatus: NO ROUTE AVAILABLE"
        )

        return

    village = decision[
        "village"
    ]

    facility = decision[
        "facility"
    ]

    route = decision[
        "route"
    ]

    final = decision[
        "decision"
    ]

    print("\nVILLAGE")
    print(
        f"Name: {village['village']}"
    )

    print(
        f"District: {village['district']}"
    )

    print(
        f"Vulnerability: "
        f"{village['vulnerability_score']}"
    )

    print(
        f"Welfare Priority: "
        f"{village['welfare_priority']}"
    )

    print(
        f"Flood Exposure: "
        f"{village['flood_exposure_pct']}%"
    )

    print(
        f"Service Gap: "
        f"{village['service_gap_score']}"
    )

    print("\nRECOMMENDED FACILITY")

    print(
        f"Name: "
        f"{facility['facility_name']}"
    )

    print(
        f"Type: "
        f"{facility['facility_type']}"
    )

    print(
        f"Category: "
        f"{facility['category']}"
    )

    print("\nROUTE")

    print(
        f"Distance: "
        f"{route['route_distance_km']} km"
    )

    print(
        f"Estimated Time: "
        f"{route['estimated_time_minutes']} minutes"
    )

    print(
        f"Route Risk: "
        f"{route['route_risk']}"
    )

    print(
        f"Flood Exposure: "
        f"{route['flood_exposure_km']} km"
    )

    print(
        f"River Exposure: "
        f"{route['river_exposure_km']} km"
    )

    print(
        f"Flood High-Risk Segments: "
        f"{route['flood_high_segments']}"
    )

    print(
        f"River High-Risk Segments: "
        f"{route['river_high_segments']}"
    )

    print("\nDECISION")

    print(
        f"Action: "
        f"{final['recommended_action']}"
    )

    print(
        f"Guidance: "
        f"{final['guidance']}"
    )

    print(
        "\nRisk basis:"
    )

    for item in final[
        "risk_basis"
    ]:

        print(
            f"  - {item}"
        )

    print(
        "\nOfficial safety clearance: "
        "NO"
    )

    print("=" * 70)


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    decision = generate_emergency_decision(

        village_name="Chikhalgaon",

        district="Chandrapur",

        facility_name=(
            "Rural Hospital, Sindewahi"
        )
    )

    print_decision(
        decision
    )