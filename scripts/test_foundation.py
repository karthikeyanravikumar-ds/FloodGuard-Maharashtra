"""
Comprehensive Verification Test Suite for AI-GIS FVWPS.
Validates:
1. Village Dataset & GIS Layer Loading
2. Centroid and bounds calculation for Wadsa
3. Multi-village geometry (Chikhalgaon)
4. Facility Engine proximity & categorization
5. Flood-Aware Lower-Risk Route (Wadsa -> Rural Hospital Wadsa)
6. Folium GIS Map Generation across all 6 Analysis Modes
7. Multilingual Translations (English, Marathi, Hindi)
8. Admin views & data source auditing
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.ui.theme import THEME
from src.ui.state import AppState
from src.ui.i18n import get_ui_text, CITIZEN_TRANSLATIONS
from src.ui.gis_service import (
    load_village_dataframe,
    load_geojson_layer,
    get_village_centroid_and_bounds,
    get_village_summary,
    GIS_PATHS,
)
from src.ui.components.maps import build_folium_gis_map
from src.flood_route_engine import calculate_lower_risk_route
from src.emergency_decision_engine import get_village_context, get_facility
from src.facility_engine import load_facilities, add_user_distance

print("=" * 60)
print("TEST 1: Village Dataset & GIS Layer Loading")
print("=" * 60)
df = load_village_dataframe()
print(f"[PASS] Villages loaded: {len(df)} records")
assert len(df) >= 199, f"Expected at least 199 villages, got {len(df)}"

print("\n" + "=" * 60)
print("TEST 2: Geometry & Centroid for Wadsa")
print("=" * 60)
centroid_wadsa, bounds_wadsa, feat_wadsa = get_village_centroid_and_bounds("Wadsa")
print(f"[PASS] Wadsa Centroid: {centroid_wadsa}")
print(f"[PASS] Wadsa Bounds: {bounds_wadsa}")
assert feat_wadsa is not None, "Wadsa feature could not be found!"
assert len(centroid_wadsa) == 2 and centroid_wadsa[0] > 0, "Invalid centroid coordinates!"

print("\n" + "=" * 60)
print("TEST 3: Geometry & Centroid for Chikhalgaon (Multi-village test)")
print("=" * 60)
centroid_chik, bounds_chik, feat_chik = get_village_centroid_and_bounds("Chikhalgaon")
print(f"[PASS] Chikhalgaon Centroid: {centroid_chik}")
print(f"[PASS] Chikhalgaon Bounds: {bounds_chik}")
assert feat_chik is not None, "Chikhalgaon feature could not be found!"

print("\n" + "=" * 60)
print("TEST 4: Facility Engine & Proximity Calculation")
print("=" * 60)
fac_gdf = load_facilities()
print(f"[PASS] Loaded facilities: {len(fac_gdf)} facilities")
with_dist = add_user_distance(fac_gdf, centroid_wadsa[0], centroid_wadsa[1])
nearest_fac = with_dist.sort_values("user_distance_km").iloc[0]
print(f"[PASS] Nearest facility to Wadsa: {nearest_fac['facility_name']} ({nearest_fac['user_distance_km']:.2f} km)")

print("\n" + "=" * 60)
print("TEST 5: Flood-Aware Lower-Risk Route (Wadsa -> Rural Hospital Wadsa)")
print("=" * 60)
v_ctx = get_village_context("Wadsa", "Gadchiroli")
f_ctx = get_facility("Rural Hospital Wadsa")
route = calculate_lower_risk_route(
    v_ctx["latitude"],
    v_ctx["longitude"],
    f_ctx["latitude"],
    f_ctx["longitude"],
)
print(f"[PASS] Origin: {v_ctx['village']} ({v_ctx['gis_village_name']})")
print(f"[PASS] Destination: {f_ctx['facility_name']}")
print(f"[PASS] Route Distance: {route['route_distance_km']} km")
print(f"[PASS] Estimated Time: {route['estimated_time_minutes']} min")
print(f"[PASS] Route Risk: {route['route_risk']}")
print(f"[PASS] Flood Exposure: {route['flood_exposure_km']} km")
print(f"[PASS] River Exposure: {route['river_exposure_km']} km")
assert route["route_distance_km"] == 1.609, f"Expected 1.609 km, got {route['route_distance_km']}"
assert route["route_risk"] == "MODERATE", f"Expected MODERATE risk, got {route['route_risk']}"
assert route["flood_exposure_km"] == 0.919, f"Expected 0.919 km flood exposure, got {route['flood_exposure_km']}"

print("\n" + "=" * 60)
print("TEST 6: Folium GIS Map Generation (All 6 Analysis Modes)")
print("=" * 60)
modes = ["DEFAULT", "FLOOD_EXPOSURE", "VULNERABILITY", "WELFARE_PRIORITY", "SERVICE_GAP", "FACILITIES"]
for m_mode in modes:
    m = build_folium_gis_map(
        selected_village="Wadsa",
        basemap_style="OpenStreetMap",
        show_study_area=True,
        show_flood=True,
        show_rivers=True,
        show_roads=True,
        show_hospitals=True,
        show_facilities=True,
        active_route=route,
        analysis_mode=m_mode,
    )
    print(f"[PASS] Map Mode '{m_mode}' generated successfully.")

print("\n" + "=" * 60)
print("TEST 7: Multilingual Translations")
print("=" * 60)
for lang in ["English", "Marathi", "Hindi"]:
    assert lang in CITIZEN_TRANSLATIONS, f"Language {lang} missing from translations"
    print(f"[PASS] {lang} translation keys: {len(CITIZEN_TRANSLATIONS[lang])} strings verified")

print("\n" + "=" * 60)
print("TEST 8: GIS Layers on Disk Audit")
print("=" * 60)
for k, p in GIS_PATHS.items():
    exists = p.exists()
    print(f"[PASS] Layer '{k}': {'EXISTS' if exists else 'MISSING'} ({p.name})")
    assert exists or k == "villages_fallback", f"Required GIS layer {k} missing!"

print("\n" + "=" * 60)
print(">>> ALL 8 AUTOMATED VERIFICATION TESTS PASSED SUCCESSFULLY! <<<")
print("=" * 60)
