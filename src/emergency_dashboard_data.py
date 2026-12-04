"""
Emergency Dashboard Data Layer
--------------------------------

Converts the AI-GIS emergency pipeline output into
a clean dashboard-ready structure.

The Streamlit interface should consume this layer
instead of directly accessing the individual engines.

OpenWeather is optional at this stage.
If unavailable, the dashboard continues using GIS data.
"""

from src.emergency_pipeline import run_emergency_pipeline
from src.multi_route_engine import calculate_multiple_routes


# =============================================================
# BUILD DASHBOARD DATA
# =============================================================

def build_emergency_dashboard_data(
    village_name,
    district,
    facility_name,
    official_alert=False,
    road_blocked=False,
    weather_data=None,
):
    """
    Build a dashboard-ready emergency response object.
    """

    # ---------------------------------------------------------
    # Run existing emergency pipeline
    # ---------------------------------------------------------

    result = run_emergency_pipeline(
        village_name=village_name,
        district=district,
        facility_name=facility_name,
        official_alert=official_alert,
        road_blocked=road_blocked,
    )

    village = result.get("village", {})
    facility = result.get("facility", {})
    route = result.get("route", {})
    alert = result.get("alert", {})
    guidance = result.get("guidance", {})

    # ---------------------------------------------------------
    # Normalize village information
    # ---------------------------------------------------------

    location = {
        "village": (
            village.get("village")
            or village.get("name")
        ),
        "district": village.get("district"),
    }

    vulnerability = {
        "score": village.get(
            "vulnerability_score"
        ),
        "welfare_priority": village.get(
            "welfare_priority"
        ),
        "flood_exposure_pct": village.get(
            "flood_exposure_pct"
        ),
        "service_gap_score": village.get(
            "service_gap_score"
        ),
    }

    # ---------------------------------------------------------
    # Facility
    # ---------------------------------------------------------

    facility_data = {
        "name": (
            facility.get("facility_name")
            or facility.get("name")
        ),
        "type": (
            facility.get("facility_type")
            or facility.get("type")
        ),
        "category": facility.get(
            "category"
        ),
        "status": facility.get(
            "status"
        ),
    }

    # Preserve facility coordinates if already returned
    # by the emergency pipeline.
    if facility.get("latitude") is not None:
        facility_data["latitude"] = float(
            facility["latitude"]
        )

    if facility.get("longitude") is not None:
        facility_data["longitude"] = float(
            facility["longitude"]
        )

    # ---------------------------------------------------------
    # Route
    # ---------------------------------------------------------

    route_data = {
        "distance_km": (
            route.get("route_distance_km")
            or route.get("distance_km")
        ),
        "estimated_time_minutes": route.get(
            "estimated_time_minutes"
        ),
        "risk": route.get(
            "route_risk"
        ),
        "flood_exposure_km": route.get(
            "flood_exposure_km"
        ),
        "river_exposure_km": route.get(
            "river_exposure_km"
        ),
        "flood_high_risk_segments": route.get(
            "flood_high_risk_segments",
            0
        ),
        "river_high_risk_segments": route.get(
            "river_high_risk_segments",
            0
        ),
    }

    # ---------------------------------------------------------
    # IMPORTANT:
    # Preserve the GeoJSON belonging to THIS route.
    #
    # Do not load:
    # data/routes/recommended_route.geojson
    #
    # That file may contain geometry from an older route.
    # ---------------------------------------------------------

    if route.get("route_geojson"):
        route_data["route_geojson"] = (
            route["route_geojson"]
        )

    # ---------------------------------------------------------
    # Alert
    # ---------------------------------------------------------

    alert_data = {
        "level": alert.get(
            "alert_level"
        ),
        "priority": alert.get(
            "alert_priority"
        ),
        "reasons": alert.get(
            "reasons",
            []
        ),
        "official_alert_received": alert.get(
            "official_alert_received",
            False
        ),
        "road_blocked": alert.get(
            "road_blocked",
            False
        ),
    }

    # ---------------------------------------------------------
    # Weather
    # ---------------------------------------------------------

    if weather_data is None:

        weather = {
            "status": "UNAVAILABLE",
            "source": "OpenWeather",
            "rainfall_1h_mm": None,
            "rainfall_3h_mm": None,
            "temperature_c": None,
            "humidity_pct": None,
            "condition": None,
            "retrieved_at": None,
        }

    else:

        weather = {
            "status": weather_data.get(
                "status",
                "UNKNOWN"
            ),
            "source": weather_data.get(
                "source",
                "OpenWeather"
            ),
            "rainfall_1h_mm": (
                weather_data
                .get("rainfall", {})
                .get("last_1h_mm")
            ),
            "rainfall_3h_mm": (
                weather_data
                .get("rainfall", {})
                .get("last_3h_mm")
            ),
            "temperature_c": (
                weather_data
                .get("weather", {})
                .get("temperature_c")
            ),
            "humidity_pct": (
                weather_data
                .get("weather", {})
                .get("humidity_pct")
            ),
            "condition": (
                weather_data
                .get("weather", {})
                .get("description")
            ),
            "retrieved_at": weather_data.get(
                "retrieved_at"
            ),
        }

    # ---------------------------------------------------------
    # Citizen guidance
    # ---------------------------------------------------------

    citizen_guidance = guidance.get(
        "guidance",
        []
    )

    # ---------------------------------------------------------
    # Final dashboard object
    # ---------------------------------------------------------

    dashboard_data = {
        "status": "SUCCESS",

        "location": location,

        "vulnerability": vulnerability,

        "alert": alert_data,

        "facility": facility_data,

        "route": route_data,

        "weather": weather,

        "guidance": citizen_guidance,

        "safety": {
            "official_safety_clearance": False,
            "decision_support_only": True,
        },

        "data_sources": {
            "village_data": "Project GIS dataset",
            "flood_data": "Project flood GIS layer",
            "river_data": "Project river network",
            "road_data": "Project road network",
            "facility_data": "Project facility dataset",
            "weather_data": "OpenWeather",
        },
    }

    return dashboard_data


# =============================================================
# FIND NEAREST MAPPED HEALTHCARE FACILITY
# =============================================================

def _find_nearest_mapped_healthcare_facility(
    village_name,
    district
):
    """
    Find the nearest mapped healthcare facility.

    Used only when the dashboard does not explicitly
    provide a facility name.
    """

    import json
    import math
    from pathlib import Path

    try:

        from src.emergency_decision_engine import (
            get_village_context
        )

        village = get_village_context(
            village_name,
            district
        )

        if not village:
            return None

        village_lat = (
            village.get("latitude")
            or village.get("lat")
        )

        village_lon = (
            village.get("longitude")
            or village.get("lon")
        )

        if (
            village_lat is None
            or village_lon is None
        ):
            return None

        village_lat = float(
            village_lat
        )

        village_lon = float(
            village_lon
        )

        base_dir = Path(
            __file__
        ).resolve().parent.parent

        geojson_path = (
            base_dir
            / "data"
            / "shelters"
            / "potential_evacuation_facilities_3districts_final.geojson"
        )

        if not geojson_path.exists():
            return None

        with open(
            geojson_path,
            "r",
            encoding="utf-8"
        ) as f:

            geojson = json.load(f)

        def haversine_km(
            lat1,
            lon1,
            lat2,
            lon2
        ):

            r = 6371.0

            p1 = math.radians(lat1)
            p2 = math.radians(lat2)

            dp = math.radians(
                lat2 - lat1
            )

            dl = math.radians(
                lon2 - lon1
            )

            a = (
                math.sin(dp / 2) ** 2
                +
                math.cos(p1)
                * math.cos(p2)
                * math.sin(dl / 2) ** 2
            )

            return (
                2
                * r
                * math.atan2(
                    math.sqrt(a),
                    math.sqrt(1 - a)
                )
            )

        candidates = []

        for feature in geojson.get(
            "features",
            []
        ):

            properties = (
                feature.get(
                    "properties",
                    {}
                )
                or {}
            )

            geometry = (
                feature.get(
                    "geometry",
                    {}
                )
                or {}
            )

            facility_type = str(
                properties.get(
                    "facility_type",
                    ""
                )
            ).lower()

            # Current final mapped layer contains
            # healthcare facilities.
            if "health" not in facility_type:
                continue

            coordinates = geometry.get(
                "coordinates",
                []
            )

            if not (
                isinstance(
                    coordinates,
                    list
                )
                and len(coordinates) >= 2
            ):
                continue

            try:

                facility_lon = float(
                    coordinates[0]
                )

                facility_lat = float(
                    coordinates[1]
                )

            except (
                TypeError,
                ValueError
            ):

                continue

            distance = haversine_km(
                village_lat,
                village_lon,
                facility_lat,
                facility_lon
            )

            candidates.append(
                {
                    "facility_name": (
                        properties.get(
                            "facility_name",
                            "Emergency Healthcare Facility"
                        )
                    ),

                    "facility_type": (
                        properties.get(
                            "facility_type",
                            "Healthcare"
                        )
                    ),

                    "status": properties.get(
                        "status"
                    ),

                    "latitude": facility_lat,

                    "longitude": facility_lon,

                    "distance_km": distance,
                }
            )

        if not candidates:
            return None

        return min(
            candidates,
            key=lambda item:
                item["distance_km"]
        )

    except Exception:

        return None


# =============================================================
# PUBLIC STREAMLIT WRAPPER
# =============================================================

def get_emergency_dashboard_data(
    village_name,
    district,
    weather_data=None,
    facility_name=None,
    official_alert=False,
    road_blocked=False,
):
    """
    Streamlit-compatible public wrapper.

    If facility_name is omitted, automatically select the
    nearest mapped healthcare facility.

    If facility_name IS provided, that facility is preserved.

    Multi-facility routing is added as an additional
    decision-support layer.
    """

    # ---------------------------------------------------------
    # Determine whether facility was explicitly supplied
    # ---------------------------------------------------------

    explicit_facility = bool(
        facility_name
    )

    # ---------------------------------------------------------
    # Auto-select facility only when necessary
    # ---------------------------------------------------------

    if not facility_name:

        nearest = (
            _find_nearest_mapped_healthcare_facility(
                village_name,
                district
            )
        )

        if nearest:

            facility_name = (
                nearest["facility_name"]
            )

        else:

            return {
                "status": "ERROR",

                "error": (
                    "No mapped healthcare facility "
                    "was found for the selected village."
                ),
            }

    # ---------------------------------------------------------
    # Run the single-route emergency pipeline
    # ---------------------------------------------------------

    dashboard = build_emergency_dashboard_data(

        village_name=village_name,

        district=district,

        facility_name=facility_name,

        official_alert=official_alert,

        road_blocked=road_blocked,

        weather_data=weather_data,
    )

    if dashboard.get(
        "status"
    ) == "ERROR":

        return dashboard

    # ---------------------------------------------------------
    # Add village coordinates
    # ---------------------------------------------------------

    try:

        from src.emergency_decision_engine import (
            get_village_context
        )

        village = get_village_context(
            village_name,
            district
        )

        if village:

            dashboard[
                "location"
            ]["latitude"] = (
                village.get(
                    "latitude"
                )
                or village.get(
                    "lat"
                )
            )

            dashboard[
                "location"
            ]["longitude"] = (
                village.get(
                    "longitude"
                )
                or village.get(
                    "lon"
                )
            )

    except Exception:

        pass

    # ---------------------------------------------------------
    # Facility coordinates
    #
    # IMPORTANT:
    # If the user explicitly selected a facility,
    # NEVER replace it with the nearest facility.
    # ---------------------------------------------------------

    if not explicit_facility:

        nearest = (
            _find_nearest_mapped_healthcare_facility(
                village_name,
                district
            )
        )

        if nearest:

            dashboard[
                "facility"
            ]["latitude"] = (
                nearest["latitude"]
            )

            dashboard[
                "facility"
            ]["longitude"] = (
                nearest["longitude"]
            )

            dashboard[
                "facility"
            ]["distance_from_village_km"] = (
                nearest["distance_km"]
            )

    # ---------------------------------------------------------
    # IMPORTANT ROUTE-GEOMETRY FIX
    #
    # Do NOT load:
    #
    # data/routes/recommended_route.geojson
    #
    # That is a shared legacy file and may contain geometry
    # from a previous route.
    #
    # Keep the GeoJSON generated by the CURRENT route engine.
    # ---------------------------------------------------------

    current_route = dashboard.get(
        "route",
        {}
    )

    current_route_geojson = (
        current_route.get(
            "route_geojson"
        )
    )

    if current_route_geojson:

        dashboard[
            "route"
        ]["route_geojson"] = (
            current_route_geojson
        )

    # ---------------------------------------------------------
    # Add multi-facility flood-aware route analysis
    # ---------------------------------------------------------

    village_lat = (
        dashboard[
            "location"
        ].get(
            "latitude"
        )
    )

    village_lon = (
        dashboard[
            "location"
        ].get(
            "longitude"
        )
    )

    if (
        village_lat is not None
        and village_lon is not None
    ):

        dashboard = add_multi_route_options(

            dashboard_data=dashboard,

            village_lat=float(
                village_lat
            ),

            village_lon=float(
                village_lon
            ),

            max_facilities=15,
        )

    else:

        dashboard[
            "multi_route"
        ] = {

            "status": "ERROR",

            "candidate_count": 0,

            "routes_found": 0,

            "recommended": None,

            "alternatives": [],

            "routes": [],

            "error": (
                "Village coordinates are unavailable."
            ),
        }

    return dashboard


# =============================================================
# MULTI-FACILITY ROUTE OPTIONS
# =============================================================

def add_multi_route_options(
    dashboard_data,
    village_lat,
    village_lon,
    max_facilities=15,
):
    """
    Add multi-facility flood-aware route options
    to the existing emergency dashboard data.

    The existing single-route emergency pipeline
    is preserved.

    Multi-route analysis is an additional
    decision-support layer.
    """

    try:

        multi_route = (
            calculate_multiple_routes(
                user_lat=village_lat,
                user_lon=village_lon,
                max_facilities=max_facilities,
            )
        )

    except Exception as error:

        dashboard_data[
            "multi_route"
        ] = {

            "status": "ERROR",

            "candidate_count": 0,

            "routes_found": 0,

            "recommended": None,

            "alternatives": [],

            "routes": [],

            "error": str(error),
        }

        return dashboard_data

    dashboard_data[
        "multi_route"
    ] = multi_route

    return dashboard_data


# =============================================================
# PRINT DASHBOARD DATA
# =============================================================

def print_dashboard_data(data):

    location = data[
        "location"
    ]

    vulnerability = data[
        "vulnerability"
    ]

    alert = data[
        "alert"
    ]

    facility = data[
        "facility"
    ]

    route = data[
        "route"
    ]

    weather = data[
        "weather"
    ]

    print()

    print(
        "=" * 70
    )

    print(
        "EMERGENCY DASHBOARD DATA"
    )

    print(
        "=" * 70
    )

    print()

    print(
        "LOCATION"
    )

    print(
        f"{location['village']}, "
        f"{location['district']}"
    )

    print()

    print(
        "VULNERABILITY"
    )

    print(
        f"Score: "
        f"{vulnerability['score']}"
    )

    print(
        f"Welfare Priority: "
        f"{vulnerability['welfare_priority']}"
    )

    print(
        f"Flood Exposure: "
        f"{vulnerability['flood_exposure_pct']}%"
    )

    print(
        f"Service Gap: "
        f"{vulnerability['service_gap_score']}"
    )

    print()

    print(
        "ALERT"
    )

    print(
        f"Level: "
        f"{alert['level']}"
    )

    for reason in alert[
        "reasons"
    ]:

        print(
            f"- {reason}"
        )

    print()

    print(
        "FACILITY"
    )

    print(
        f"Name: "
        f"{facility['name']}"
    )

    print(
        f"Type: "
        f"{facility['type']}"
    )

    print(
        f"Category: "
        f"{facility['category']}"
    )

    print()

    print(
        "ROUTE"
    )

    print(
        f"Distance: "
        f"{route['distance_km']} km"
    )

    print(
        f"Time: "
        f"{route['estimated_time_minutes']} minutes"
    )

    print(
        f"Risk: "
        f"{route['risk']}"
    )

    print()

    print(
        "WEATHER"
    )

    print(
        f"Status: "
        f"{weather['status']}"
    )

    print(
        f"Rainfall 1h: "
        f"{weather['rainfall_1h_mm']}"
    )

    print(
        f"Rainfall 3h: "
        f"{weather['rainfall_3h_mm']}"
    )

    print()

    print(
        "SAFETY"
    )

    print(
        "Official safety clearance: NO"
    )

    print(
        "=" * 70
    )


# =============================================================
# GET VILLAGE COORDINATES
# =============================================================

def get_village_coordinates(
    village_name,
    district
):
    """
    Get a representative WGS84 point
    for the selected village.
    """

    from pathlib import Path
    import geopandas as gpd

    base_dir = (
        Path(__file__)
        .resolve()
        .parents[1]
    )

    village_file = (
        base_dir
        / "data"
        / "external"
        / "village_ai_final_fixed.geojson"
    )

    villages = gpd.read_file(
        village_file
    )

    # Support the same Wadsa alias used by
    # emergency_decision_engine.py.
    aliases = {
        "wadsa":
            "Municipal Council Desaiganj",
    }

    requested_village = (
        str(village_name)
        .strip()
    )

    normalized_village = (
        aliases.get(
            requested_village.casefold(),
            requested_village
        )
    )

    match = villages[
        villages[
            "village"
        ]
        .astype(str)
        .str.strip()
        .str.casefold()
        ==
        normalized_village.casefold()
    ]

    if "district" in villages.columns:

        match = match[
            match[
                "district"
            ]
            .astype(str)
            .str.strip()
            .str.casefold()
            ==
            str(district)
            .strip()
            .casefold()
        ]

    if match.empty:

        return None, None

    geometry = (
        match.iloc[0]
        .geometry
    )

    if (
        geometry is None
        or geometry.is_empty
    ):

        return None, None

    point = (
        geometry
        .representative_point()
    )

    if (
        villages.crs is not None
        and villages.crs.to_epsg()
        != 4326
    ):

        point_gdf = (
            gpd.GeoSeries(
                [point],
                crs=villages.crs,
            )
            .to_crs(
                "EPSG:4326"
            )
        )

        point = point_gdf.iloc[0]

    return (
        float(point.y),
        float(point.x)
    )


# =============================================================
# TEST
# =============================================================

if __name__ == "__main__":

    dashboard = (
        build_emergency_dashboard_data(
            village_name="Chikhalgaon",
            district="Chandrapur",
            facility_name=(
                "Rural Hospital, Sindewahi"
            ),
            official_alert=False,
            road_blocked=False,
        )
    )

    print_dashboard_data(
        dashboard
    )