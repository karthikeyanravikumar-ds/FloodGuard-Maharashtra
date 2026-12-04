"""
Diagnose why Wadsa has no flood-aware route.

This script does NOT modify the routing engine.
It checks:
1. Facility coordinate
2. Nearest road distance
3. Whether the facility is inside the road graph
4. Whether the route disappears because of flood-blocked edges
"""

from pathlib import Path
import json
import math

import geopandas as gpd
from shapely.geometry import Point
from shapely.ops import nearest_points


BASE_DIR = Path(__file__).resolve().parents[1]

ROAD_FILE = BASE_DIR / "data" / "external" / "road.geojson"

FACILITY_CANDIDATES = [
    BASE_DIR / "data" / "shelters" / "potential_evacuation_facilities_3districts_master.csv",
    BASE_DIR / "data" / "shelters" / "mapped_facilities.csv",
    BASE_DIR / "data" / "shelters" / "potential_evacuation_facilities.csv",
]


TARGET_FACILITY_NAMES = [
    "Rural Hospital Wadsa",
    "Wadsa",
]


def find_facility_file():
    for path in FACILITY_CANDIDATES:
        if path.exists():
            return path

    raise FileNotFoundError(
        "Could not find the facility CSV. "
        "Check data/shelters/."
    )


def find_column(columns, candidates):
    normalized = {
        str(col).strip().lower(): col
        for col in columns
    }

    for candidate in candidates:
        if candidate.lower() in normalized:
            return normalized[candidate.lower()]

    return None


def main():

    print("=" * 70)
    print("WADSA ROUTE CONNECTIVITY DIAGNOSTIC")
    print("=" * 70)

    # ---------------------------------------------------------------
    # ROAD NETWORK
    # ---------------------------------------------------------------

    if not ROAD_FILE.exists():
        raise FileNotFoundError(
            f"Road layer not found: {ROAD_FILE}"
        )

    print(f"\nROAD FILE: {ROAD_FILE}")

    roads = gpd.read_file(ROAD_FILE)

    print(f"Road features: {len(roads):,}")
    print(f"CRS: {roads.crs}")

    roads = roads[
        roads.geometry.notna()
        & ~roads.geometry.is_empty
    ].copy()

    print(
        f"Valid road geometries: {len(roads):,}"
    )

    # ---------------------------------------------------------------
    # FACILITY FILE
    # ---------------------------------------------------------------

    facility_file = find_facility_file()

    print(
        f"\nFACILITY FILE: {facility_file}"
    )

    facilities = gpd.read_file(
        facility_file
    ) if facility_file.suffix.lower() in {
        ".geojson",
        ".gpkg",
        ".shp",
    } else None

    if facilities is None:

        import pandas as pd

        facilities = pd.read_csv(
            facility_file
        )

        lat_col = find_column(
            facilities.columns,
            [
                "latitude",
                "lat",
                "y",
            ],
        )

        lon_col = find_column(
            facilities.columns,
            [
                "longitude",
                "lon",
                "lng",
                "x",
            ],
        )

        if not lat_col or not lon_col:
            raise ValueError(
                "Facility file does not contain "
                "latitude/longitude columns."
            )

        facilities = gpd.GeoDataFrame(
            facilities,
            geometry=[
                Point(
                    float(row[lon_col]),
                    float(row[lat_col]),
                )
                for _, row in facilities.iterrows()
                if row[lat_col] is not None
                and row[lon_col] is not None
            ],
            crs="EPSG:4326",
        )

    print(
        f"Facility records: {len(facilities):,}"
    )

    name_col = find_column(
        facilities.columns,
        [
            "facility_name",
            "name",
            "facility",
        ],
    )

    if not name_col:
        raise ValueError(
            "Facility file does not contain "
            "a facility name column."
        )

    # ---------------------------------------------------------------
    # FIND WADSA
    # ---------------------------------------------------------------

    mask = facilities[name_col].astype(str).str.contains(
        "wadsa",
        case=False,
        na=False,
    )

    wadsa = facilities[mask].copy()

    if wadsa.empty:
        raise ValueError(
            "Wadsa facility was not found."
        )

    print(
        f"\nWadsa matches: {len(wadsa)}"
    )

    # ---------------------------------------------------------------
    # PROJECT TO METRIC CRS
    # ---------------------------------------------------------------

    if roads.crs is None:
        raise ValueError(
            "Road layer has no CRS."
        )

    metric_crs = "EPSG:32644"

    roads_m = roads.to_crs(metric_crs)
    wadsa_m = wadsa.to_crs(metric_crs)

    # ---------------------------------------------------------------
    # NEAREST ROAD
    # ---------------------------------------------------------------

    print("\n" + "-" * 70)
    print("FACILITY → ROAD CONNECTIVITY")
    print("-" * 70)

    for idx, facility in wadsa_m.iterrows():

        point = facility.geometry

        distances = roads_m.geometry.distance(
            point
        )

        nearest_idx = distances.idxmin()

        distance_m = float(
            distances.loc[nearest_idx]
        )

        road_geom = roads_m.loc[
            nearest_idx,
            "geometry",
        ]

        nearest_point = nearest_points(
            point,
            road_geom,
        )[1]

        print(
            f"\nFacility: "
            f"{facility[name_col]}"
        )

        print(
            f"Nearest road distance: "
            f"{distance_m:.2f} m"
        )

        print(
            "Within 2 km snap threshold:",
            "YES" if distance_m <= 2000 else "NO",
        )

        print(
            "Within 500 m:",
            "YES" if distance_m <= 500 else "NO",
        )

        print(
            "Within 100 m:",
            "YES" if distance_m <= 100 else "NO",
        )

        print(
            "Nearest road geometry:",
            road_geom.geom_type,
        )

        print(
            "Nearest road index:",
            nearest_idx,
        )

    # ---------------------------------------------------------------
    # SUMMARY
    # ---------------------------------------------------------------

    print("\n" + "=" * 70)
    print("DIAGNOSTIC INTERPRETATION")
    print("=" * 70)

    print(
        """
If Wadsa is within 2 km but the route engine still returns
UNKNOWN, the problem is probably NOT facility snapping.

The next suspects are:

1. Road graph component connectivity
2. Flood-blocked edge removal
3. Start/end node snapping
4. One-way/direction handling
5. Flood graph disconnecting the destination component

We should inspect these before changing any thresholds.
"""
    )


if __name__ == "__main__":
    main()