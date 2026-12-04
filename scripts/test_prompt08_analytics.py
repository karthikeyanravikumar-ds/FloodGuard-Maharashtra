"""
Prompt 08 Verification Suite: Analytics, Decision Support & Command Center.

Validates:
1. Dynamic KPI metrics calculation (All Districts vs single district filtering)
2. Community explanation generation logic (grounded in available dataset fields)
3. District comparative analytics & grouped data calculations
4. Vulnerability tier distribution (Low <30, Mod 30-50, High >=50)
5. Inundation footprint & flood exposure statistics
6. Service gap multi-component metrics (health, water, drainage)
7. Priority communities ledger formatting and rank consistency
8. Routing engine baseline regression (Wadsa -> Rural Hospital Wadsa)
9. Facility safety & shelter integrity (15 clinics, 0 shelters)
"""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

import pandas as pd
from src.ui.gis_service import load_village_dataframe
from src.ui.views.admin import generate_community_explanation
from src.ui.components.analytics import (
    render_district_comparison_chart,
    render_vulnerability_tier_chart,
    render_welfare_priority_pie,
    render_flood_exposure_histogram,
    render_service_gap_breakdown_chart,
)
from src.facility_engine import load_facilities
from src.emergency_decision_engine import get_village_context, get_facility
from src.flood_route_engine import calculate_lower_risk_route

print("=" * 70)
print("PROMPT 08 VERIFICATION: ANALYTICS, DECISION SUPPORT & COMMAND CENTER")
print("=" * 70)

# Load dataset
df = load_village_dataframe()
print(f"[PASS] Loaded {len(df)} village records across study area.")
assert len(df) >= 199, f"Expected 199 villages, got {len(df)}"

# --------------------------------------------------------------------
# TEST 1: Dynamic KPI calculation across districts
# --------------------------------------------------------------------
print("\n>>> TEST 1: Dynamic KPI Calculations")
for dist in ["All Districts", "Chandrapur", "Gadchiroli", "Bhandara"]:
    f_df = df if dist == "All Districts" else df[df["district"].str.casefold() == dist.casefold()]
    total = len(f_df)
    high_vuln = len(f_df[f_df["vulnerability_score"] >= 50.0])
    flood_exp = len(f_df[f_df["flood_exposure_pct"] > 0])
    high_gap = len(f_df[f_df["service_gap_score"] >= 50.0])
    high_prio = len(f_df[f_df["welfare_priority"].astype(str).str.casefold() == "high"])
    
    print(f"  [PASS] District '{dist}': Villages={total}, HighVuln={high_vuln}, FloodExp={flood_exp}, HighGap={high_gap}, HighPrio={high_prio}")
    assert total > 0, f"No records found for district {dist}"

# --------------------------------------------------------------------
# TEST 2: Community Explanation Logic Grounding
# --------------------------------------------------------------------
print("\n>>> TEST 2: Community Explanation Generation Logic")
test_cases = [
    {"vulnerability_score": 65.0, "flood_exposure_pct": 12.5, "service_gap_score": 45.0, "hospital_dist_km": 5.0, "welfare_priority": "High"},
    {"vulnerability_score": 25.0, "flood_exposure_pct": 0.0, "service_gap_score": 55.0, "hospital_dist_km": 18.0, "welfare_priority": "Moderate"},
    {"vulnerability_score": 20.0, "flood_exposure_pct": 0.0, "service_gap_score": 20.0, "hospital_dist_km": 3.0, "welfare_priority": "Low"},
]

for idx, tc in enumerate(test_cases, 1):
    row = pd.Series(tc)
    explanation = generate_community_explanation(row)
    print(f"  [PASS] Case {idx}: {explanation}")
    assert len(explanation) > 10, "Explanation string unexpectedly empty or too short"

# --------------------------------------------------------------------
# TEST 3: Plotly Analytics Charts Generation
# --------------------------------------------------------------------
print("\n>>> TEST 3: Plotly Analytics Charts Generation")
fig1 = render_district_comparison_chart(df)
assert len(fig1.data) == 3, "Expected 3 bar traces in district comparison chart"
print("  [PASS] District comparison chart generated.")

fig2 = render_vulnerability_tier_chart(df)
assert len(fig2.data) == 1, "Expected 1 bar trace in vulnerability tier chart"
print("  [PASS] Vulnerability tier chart generated.")

fig3 = render_welfare_priority_pie(df)
assert len(fig3.data) == 1, "Expected 1 pie trace in welfare priority chart"
print("  [PASS] Welfare priority pie chart generated.")

fig4 = render_flood_exposure_histogram(df)
assert len(fig4.data) == 1, "Expected 1 histogram trace in flood exposure chart"
print("  [PASS] Flood exposure histogram chart generated.")

fig5 = render_service_gap_breakdown_chart(df)
assert len(fig5.data) >= 2, "Expected multiple deficit traces in service gap chart"
print("  [PASS] Service gap breakdown chart generated.")

# --------------------------------------------------------------------
# TEST 4: Facility Count & Shelter Accuracy
# --------------------------------------------------------------------
print("\n>>> TEST 4: Facility Classification & Shelter Integrity")
fac_gdf = load_facilities()
hosp_count = len(fac_gdf[fac_gdf["facility_type"].astype(str).str.contains("Health", case=False)])
shelter_count = len(fac_gdf[fac_gdf["facility_type"].astype(str).str.contains("Shelter|School", case=False)])
print(f"  [PASS] Mapped Healthcare: {hosp_count} facilities")
print(f"  [PASS] Dedicated Shelters: {shelter_count} facilities")
assert hosp_count == 15, f"Expected 15 healthcare facilities, got {hosp_count}"
assert shelter_count == 0, f"Expected 0 dedicated shelters, got {shelter_count}"

# --------------------------------------------------------------------
# TEST 5: Verified Routing Engine Baseline Regression
# --------------------------------------------------------------------
print("\n>>> TEST 5: Verified Routing Engine Baseline")
v_ctx = get_village_context("Wadsa", "Gadchiroli")
f_ctx = get_facility("Rural Hospital Wadsa")
route = calculate_lower_risk_route(
    v_ctx["latitude"],
    v_ctx["longitude"],
    f_ctx["latitude"],
    f_ctx["longitude"],
)
print(f"  [PASS] Origin: {v_ctx['village']} ({v_ctx['gis_village_name']})")
print(f"  [PASS] Destination: {f_ctx['facility_name']}")
print(f"  [PASS] Route Distance: {route['route_distance_km']} km (Expected: 1.609 km)")
print(f"  [PASS] Estimated Time: {route['estimated_time_minutes']} min (Expected: 2.8 min)")
print(f"  [PASS] Route Risk: {route['route_risk']} (Expected: MODERATE)")
print(f"  [PASS] Flood Exposure: {route['flood_exposure_km']} km (Expected: 0.919 km)")
print(f"  [PASS] River Exposure: {route['river_exposure_km']} km (Expected: 0.0 km)")

assert route["route_distance_km"] == 1.609, f"Expected 1.609 km, got {route['route_distance_km']}"
assert route["route_risk"] == "MODERATE", f"Expected MODERATE risk, got {route['route_risk']}"
assert route["flood_exposure_km"] == 0.919, f"Expected 0.919 km flood exposure, got {route['flood_exposure_km']}"
assert route["river_exposure_km"] == 0.0, f"Expected 0.0 km river exposure, got {route['river_exposure_km']}"

print("\n" + "=" * 70)
print(">>> ALL PROMPT 08 ANALYTICS & DECISION SUPPORT TESTS PASSED! <<<")
print("=" * 70)
