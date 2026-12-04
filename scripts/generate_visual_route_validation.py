"""
AI-GIS Visual Route Validation Map Generator
Generates high-contrast visual validation maps displaying:
- Blue: Road Network
- Red: Flood Inundation Zones
- Cyan/Blue: River Drainage Network
- Green / Orange / Red: Calculated Emergency Route (Following exact road geometry)
- Markers: Origin & Destination
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import folium
import geopandas as gpd
from src.flood_route_engine import (
    calculate_lower_risk_route,
    get_shared_routing_graph,
    prepare_layers,
    ROAD_FILE,
    FLOOD_FILE,
    RIVER_FILE,
)

OUTPUT_MAPS_DIR = BASE_DIR / "data" / "routes" / "visual_validation"
OUTPUT_MAPS_DIR.mkdir(parents=True, exist_ok=True)

ORIGIN_LAT = 20.378027305616623  # Chikhalgaon, Chandrapur
ORIGIN_LON = 79.63520294845235

TEST_CASES = [
    ("Sindewahi", 20.290560, 79.660000, "Rural Hospital, Sindewahi"),
    ("Nagbhid", 20.584347, 79.663189, "Rural Hospital, Nagbhid"),
    ("Wadsa", 20.614400, 79.963500, "Rural Hospital Wadsa"),
]


def generate_validation_map(case_key, dest_lat, dest_lon, dest_name):
    print(f"Generating visual validation map for {dest_name}...")
    
    # Calculate route
    route_res = calculate_lower_risk_route(ORIGIN_LAT, ORIGIN_LON, dest_lat, dest_lon)
    if not route_res:
        print(f"  No route found for {dest_name}")
        return

    # Center map on midpoint
    mid_lat = (ORIGIN_LAT + dest_lat) / 2.0
    mid_lon = (ORIGIN_LON + dest_lon) / 2.0
    m = folium.Map(
        location=[mid_lat, mid_lon],
        zoom_start=11,
        tiles="CartoDB positron",
        control_scale=True,
    )

    # 1. Flood Zone Layer (Red)
    flood_gdf = gpd.read_file(FLOOD_FILE).to_crs("EPSG:4326")
    folium.GeoJson(
        flood_gdf,
        name="Flood Inundation Zones (NRSC)",
        style_function=lambda x: {
            "fillColor": "#ef4444",
            "color": "#b91c1c",
            "weight": 1.5,
            "fillOpacity": 0.45,
        },
    ).add_to(m)

    # 2. River Layer (Cyan/Dark Blue)
    river_gdf = gpd.read_file(RIVER_FILE).to_crs("EPSG:4326")
    folium.GeoJson(
        river_gdf,
        name="River Drainage Network",
        style_function=lambda x: {
            "color": "#0284c7",
            "weight": 2.5,
            "opacity": 0.8,
        },
    ).add_to(m)

    # 3. Calculated Route (Green if LOW, Amber if MODERATE, Red if HIGH)
    risk_color = "#16a34a" if route_res["route_risk"] == "LOW" else ("#d97706" if route_res["route_risk"] == "MODERATE" else "#dc2626")
    
    folium.GeoJson(
        route_res["route_geojson"],
        name=f"Calculated Route ({route_res['route_risk']} Risk)",
        style_function=lambda x: {
            "color": risk_color,
            "weight": 5.0,
            "opacity": 0.95,
        },
    ).add_to(m)

    # 4. Origin Marker
    folium.Marker(
        location=[ORIGIN_LAT, ORIGIN_LON],
        popup=f"Origin: Chikhalgaon ({ORIGIN_LAT:.4f}, {ORIGIN_LON:.4f})",
        icon=folium.Icon(color="blue", icon="home", prefix="fa"),
    ).add_to(m)

    # 5. Destination Marker
    folium.Marker(
        location=[dest_lat, dest_lon],
        popup=f"Destination: {dest_name}<br>Dist: {route_res['route_distance_km']} km<br>Risk: {route_res['route_risk']}",
        icon=folium.Icon(color="red", icon="plus-square", prefix="fa"),
    ).add_to(m)

    folium.LayerControl().add_to(m)

    out_file = OUTPUT_MAPS_DIR / f"route_validation_{case_key.lower()}.html"
    m.save(str(out_file))
    print(f"  Saved validation map: {out_file}")


if __name__ == "__main__":
    for key, lat, lon, name in TEST_CASES:
        generate_validation_map(key, lat, lon, name)
    print("\nVisual validation maps generated successfully.")
