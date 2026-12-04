from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point


BASE_DIR = Path(__file__).resolve().parents[1]

ROAD_FILE = BASE_DIR / "data" / "external" / "road.geojson"
FACILITY_FILE = (
    BASE_DIR
    / "data"
    / "shelters"
    / "potential_evacuation_facilities_3districts_final.geojson"
)

PROJECTED_CRS = "EPSG:32644"


def main():

    print("=" * 75)
    print("FACILITY → ROAD NETWORK DIAGNOSTIC")
    print("=" * 75)

    print("\nLoading road layer...")
    roads = gpd.read_file(ROAD_FILE)

    print(f"Road features: {len(roads)}")
    print(f"Road CRS: {roads.crs}")

    print("\nLoading facility layer...")
    facilities = gpd.read_file(FACILITY_FILE)

    print(f"Facilities: {len(facilities)}")
    print(f"Facility CRS: {facilities.crs}")

    # Keep only facilities with valid coordinates
    facilities = facilities[
        facilities.geometry.notna()
        & ~facilities.geometry.is_empty
    ].copy()

    # Convert to common projected CRS
    roads = roads.to_crs(PROJECTED_CRS)
    facilities = facilities.to_crs(PROJECTED_CRS)

    print("\nCalculating nearest road for every facility...")
    print("-" * 75)

    results = []

    for _, facility in facilities.iterrows():

        name = facility.get("facility_name", "Unknown")
        district = facility.get("district", "Unknown")
        facility_type = facility.get("facility_type", "Unknown")

        point = facility.geometry

        # Distance from facility to every road feature
        distances = roads.geometry.distance(point)

        nearest_index = distances.idxmin()
        nearest_distance_m = distances.loc[nearest_index]

        nearest_road = roads.loc[nearest_index]

        nearest_point = nearest_road.geometry.interpolate(
            nearest_road.geometry.project(point)
        )

        nearest_distance_km = nearest_distance_m / 1000

        results.append(
            {
                "facility": name,
                "district": district,
                "type": facility_type,
                "distance_km": nearest_distance_km,
                "facility_x": point.x,
                "facility_y": point.y,
                "road_x": nearest_point.x,
                "road_y": nearest_point.y,
            }
        )

    results.sort(key=lambda x: x["distance_km"])

    print()

    for i, r in enumerate(results, start=1):

        print(
            f"{i:02d}. {r['facility']}"
        )

        print(
            f"    District: {r['district']}"
        )

        print(
            f"    Type: {r['type']}"
        )

        print(
            f"    Facility projected coordinates: "
            f"{r['facility_x']:.2f}, {r['facility_y']:.2f}"
        )

        print(
            f"    Nearest road distance: "
            f"{r['distance_km']:.3f} km"
        )

        print(
            f"    Nearest road projected coordinates: "
            f"{r['road_x']:.2f}, {r['road_y']:.2f}"
        )

        if r["distance_km"] <= 2:
            status = "✓ ROUTABLE"
        else:
            status = "⚠ OUTSIDE 2 KM SNAP LIMIT"

        print(f"    Status: {status}")
        print()

    print("=" * 75)
    print("SUMMARY")
    print("=" * 75)

    routable = [
        r for r in results
        if r["distance_km"] <= 2
    ]

    not_routable = [
        r for r in results
        if r["distance_km"] > 2
    ]

    print(f"Facilities checked: {len(results)}")
    print(f"Within 2 km of road: {len(routable)}")
    print(f"Outside 2 km of road: {len(not_routable)}")

    print("\nDiagnostic complete.")


if __name__ == "__main__":
    main()