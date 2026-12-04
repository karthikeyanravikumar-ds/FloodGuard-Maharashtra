"""
AI-GIS Flood Vulnerability & Public Welfare Prioritization System
Multi-Facility Emergency Routing & Decision Support Engine

Evaluates candidate emergency healthcare facilities and evacuation centers,
computes geometrically verified flood-aware routes, and provides transparent
multi-criteria ranking and plain-language explanations.

Key Features:
- Comprehensive facility routing audit (tracks both routable & unroutable facilities).
- Transparent multi-criteria route quality scoring:
    * Distance (km)
    * Geometrically verified Flood Exposure (km * 10.0)
    * Geometrically verified River Proximity (km * 5.0)
    * Discrete Hazard Tier Penalty (LOW: 0, MODERATE: 20, HIGH: 50)
    * Road Snapping Distance Penalty ((start_snap + dest_snap) * 2.0)
- Explains why each facility is or is not routable.
- Supports both Soft Penalty (risk-penalized) and Hard Avoid (flood-free) modes.
- Generates structured diagnostics in JSON and CSV for automated verification.
"""

import sys
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple, Union

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import geopandas as gpd
import pandas as pd

from src.flood_route_engine import (
    FloodRouteEngine,
    get_shared_routing_graph,
    MAX_SNAP_DISTANCE_KM,
    DEFAULT_AVOIDANCE_MODE,
)

# ============================================================
# PROJECT PATHS
# ============================================================

FACILITY_FILE = (
    BASE_DIR
    / "data"
    / "shelters"
    / "potential_evacuation_facilities_3districts_final.geojson"
)

OUTPUT_DIR = BASE_DIR / "data" / "routes"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MULTI_ROUTE_OUTPUT = OUTPUT_DIR / "multi_route_results.json"
DIAGNOSTIC_JSON_OUTPUT = OUTPUT_DIR / "routing_accuracy_diagnostics.json"
DIAGNOSTIC_CSV_OUTPUT = OUTPUT_DIR / "routing_accuracy_diagnostics.csv"

DEFAULT_MAX_FACILITIES = 15


# ============================================================
# LOAD FACILITIES
# ============================================================

def load_facilities() -> gpd.GeoDataFrame:
    """Loads potential emergency facilities GeoJSON dataset."""
    if not FACILITY_FILE.exists():
        raise FileNotFoundError(f"Facility file not found: {FACILITY_FILE}")

    gdf = gpd.read_file(FACILITY_FILE)
    return gdf


# ============================================================
# CANDIDATE FACILITY FILTERING
# ============================================================

def get_candidate_facilities(
    max_facilities: int = DEFAULT_MAX_FACILITIES,
    facility_type: Optional[str] = None,
) -> gpd.GeoDataFrame:
    """
    Returns candidate emergency facilities with validated coordinates.
    """
    gdf = load_facilities()
    if gdf.empty:
        return gdf

    if "latitude" in gdf.columns:
        gdf["latitude"] = pd.to_numeric(gdf["latitude"], errors="coerce")
    if "longitude" in gdf.columns:
        gdf["longitude"] = pd.to_numeric(gdf["longitude"], errors="coerce")

    gdf = gdf.dropna(subset=["latitude", "longitude"]).copy()

    if facility_type:
        facility_type_lower = facility_type.lower()
        mask = (
            gdf["facility_type"]
            .astype(str)
            .str.lower()
            .str.contains(facility_type_lower, na=False)
        )
        gdf = gdf[mask].copy()

    gdf = gdf[gdf.geometry.notna()].copy()
    return gdf.head(max_facilities)


# ============================================================
# TRANSPARENT ROUTE SCORING FORMULA
# ============================================================

def calculate_route_quality(route: Optional[Dict[str, Any]]) -> Optional[float]:
    """
    Multi-Criteria Route Scoring Formula:
    
    Route Score = 
        Distance (km)
        + (Flood Exposure (km) * 10.0)
        + (River Exposure (km) * 5.0)
        + Risk Penalty (LOW: 0, MODERATE: 20, HIGH: 50, UNKNOWN: 30)
        + Road Snapping Connection Penalty ((start_km + dest_km) * 2.0)
        
    Lower Score = Safer, Higher Quality Recommended Lower-Risk Route.
    """
    if not route:
        return None

    risk = str(route.get("route_risk", "UNKNOWN")).upper()
    distance = float(route.get("route_distance_km", 9999) or 9999)
    flood_exposure = float(route.get("flood_exposure_km", 0) or 0)
    river_exposure = float(route.get("river_exposure_km", 0) or 0)
    start_snap = float(route.get("start_connection_km", 0) or 0)
    dest_snap = float(route.get("destination_connection_km", 0) or 0)

    risk_penalty = {
        "LOW": 0.0,
        "MODERATE": 20.0,
        "HIGH": 50.0,
        "UNKNOWN": 30.0,
    }.get(risk, 30.0)

    snap_penalty = (start_snap + dest_snap) * 2.0

    score = (
        distance
        + (flood_exposure * 10.0)
        + (river_exposure * 5.0)
        + risk_penalty
        + snap_penalty
    )

    return round(score, 3)


# ============================================================
# ROUTE EXPLANATION
# ============================================================

def explain_route(route: Optional[Dict[str, Any]]) -> str:
    """Generates plain-language decision-support rationale for a route candidate."""
    if not route:
        return "No route available."

    risk = str(route.get("route_risk", "UNKNOWN")).upper()
    flood = float(route.get("flood_exposure_km", 0) or 0)
    river = float(route.get("river_exposure_km", 0) or 0)
    dist = float(route.get("route_distance_km", 0) or 0)

    reasons = []

    if risk == "LOW":
        reasons.append("Optimal lower-risk corridor with zero mapped flood zone inundation.")
    elif risk == "MODERATE":
        reasons.append("Route intersects moderate river-adjacent buffer zones or minor caution zones.")
    elif risk == "HIGH":
        reasons.append(f"Caution: Route traverses {flood:.2f} km of direct mapped flood inundation.")

    if flood == 0.0:
        reasons.append("Zero direct flood exposure.")
    else:
        reasons.append(f"{flood:.2f} km within active flood inundation.")

    if river == 0.0:
        reasons.append("Safe distance from major river corridors.")
    else:
        reasons.append(f"{river:.2f} km within 250m river proximity hazard buffer.")

    return " ".join(reasons)


# ============================================================
# MULTI-FACILITY ROUTE CALCULATION
# ============================================================

def calculate_multiple_routes(
    user_lat: float,
    user_lon: float,
    facilities: Optional[gpd.GeoDataFrame] = None,
    max_facilities: int = DEFAULT_MAX_FACILITIES,
    avoidance_mode: str = DEFAULT_AVOIDANCE_MODE,
) -> Dict[str, Any]:
    """
    Evaluates routes to all candidate facilities, tracking both routable
    and unroutable destinations with exact reasons and diagnostic metrics.
    """
    if facilities is None:
        facilities = get_candidate_facilities(max_facilities=max_facilities)

    if facilities is None or len(facilities) == 0:
        return {
            "status": "NO_FACILITIES",
            "origin": {"latitude": user_lat, "longitude": user_lon},
            "routes": [],
            "unroutable": [],
            "recommended": None,
        }

    route_engine = FloodRouteEngine(avoidance_mode=avoidance_mode)
    results = []
    unroutable_facilities = []
    diagnostic_records = []

    for index, row in facilities.iterrows():
        fac_id = str(row.get("facility_id", f"FAC_{index}"))
        fac_name = str(row.get("facility_name", "Unknown Facility"))
        fac_type = str(row.get("facility_type", "Healthcare"))
        district = str(row.get("district", "Maharashtra"))
        dest_lat = row.get("latitude")
        dest_lon = row.get("longitude")

        if pd.isna(dest_lat) or pd.isna(dest_lon):
            unroutable_facilities.append({
                "facility_id": fac_id,
                "facility_name": fac_name,
                "reason": "Missing geographic coordinates",
            })
            continue

        dest_lat = float(dest_lat)
        dest_lon = float(dest_lon)

        route = None
        error_msg = None

        try:
            route = route_engine.calculate_route(
                user_lat=user_lat,
                user_lon=user_lon,
                destination_lat=dest_lat,
                destination_lon=dest_lon,
            )
        except ValueError as val_err:
            error_msg = str(val_err)
        except Exception as gen_err:
            error_msg = str(gen_err)

        if route is None:
            reason_str = error_msg or (
                "Destination is too far from the available road network (> 2.0 km)"
                if avoidance_mode == "SOFT_PENALTY"
                else "No route available without crossing mapped flood zones"
            )
            unroutable_facilities.append({
                "facility_id": fac_id,
                "facility_name": fac_name,
                "facility_type": fac_type,
                "district": district,
                "latitude": dest_lat,
                "longitude": dest_lon,
                "reason": reason_str,
            })
            diagnostic_records.append({
                "facility_id": fac_id,
                "facility_name": fac_name,
                "district": district,
                "latitude": dest_lat,
                "longitude": dest_lon,
                "routable": False,
                "route_distance_km": None,
                "flood_exposure_km": None,
                "river_exposure_km": None,
                "route_risk": "UNROUTABLE",
                "comparison_score": None,
                "status_reason": reason_str,
            })
            continue

        comparison_score = calculate_route_quality(route)
        explanation = explain_route(route)

        result_item = {
            "facility_id": fac_id,
            "facility_name": fac_name,
            "facility_type": fac_type,
            "district": district,
            "latitude": dest_lat,
            "longitude": dest_lon,
            "route_distance_km": route.get("route_distance_km"),
            "distance_km": route.get("route_distance_km"),
            "estimated_time_minutes": route.get("estimated_time_minutes"),
            "travel_time_minutes": route.get("estimated_time_minutes"),
            "route_risk": route.get("route_risk", "UNKNOWN"),
            "risk_level": route.get("route_risk", "UNKNOWN"),
            "risk_adjusted_cost": route.get("risk_adjusted_cost"),
            "flood_exposure_km": route.get("flood_exposure_km", 0.0),
            "river_exposure_km": route.get("river_exposure_km", 0.0),
            "flood_high_segments": route.get("flood_high_segments", 0),
            "flood_moderate_segments": route.get("flood_moderate_segments", 0),
            "river_high_segments": route.get("river_high_segments", 0),
            "river_moderate_segments": route.get("river_moderate_segments", 0),
            "start_connection_km": route.get("start_connection_km"),
            "destination_connection_km": route.get("destination_connection_km"),
            "comparison_score": comparison_score,
            "risk_score": comparison_score,
            "explanation": explanation,
            "route_coordinates": route.get("route_coordinates", []),
            "route_geometry": route.get("route_geojson"),
            "route_geojson": route.get("route_geojson"),
            "avoidance_mode": avoidance_mode,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        results.append(result_item)
        diagnostic_records.append({
            "facility_id": fac_id,
            "facility_name": fac_name,
            "district": district,
            "latitude": dest_lat,
            "longitude": dest_lon,
            "routable": True,
            "route_distance_km": route.get("route_distance_km"),
            "flood_exposure_km": route.get("flood_exposure_km", 0.0),
            "river_exposure_km": route.get("river_exposure_km", 0.0),
            "route_risk": route.get("route_risk"),
            "comparison_score": comparison_score,
            "status_reason": "Route successfully evaluated",
        })

    # Sort routable results by multi-criteria score (ascending: lower score is best)
    results.sort(key=lambda x: x["comparison_score"] if x["comparison_score"] is not None else 999999)

    recommended = None
    if results:
        for rank, res_item in enumerate(results, start=1):
            res_item["rank"] = rank
        recommended = results[0]

    output = {
        "status": "SUCCESS" if results else "NO_ROUTE_AVAILABLE",
        "origin": {
            "latitude": float(user_lat),
            "longitude": float(user_lon),
        },
        "avoidance_mode": avoidance_mode,
        "candidate_count": len(facilities),
        "routes_found": len(results),
        "unroutable_count": len(unroutable_facilities),
        "recommended": recommended,
        "alternatives": results[1:],
        "routes": results,
        "unroutable": unroutable_facilities,
        "diagnostic_summary": diagnostic_records,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "decision_support_only": True,
        "safety_note": (
            "Route recommendations are based on GIS baseline models. "
            "They are for decision support only and not an official safety clearance."
        ),
    }

    return output


# ============================================================
# PUBLIC DECISION-SUPPORT API
# ============================================================

def find_safe_routes(
    origin_lat: float,
    origin_lon: float,
    destination_type: Optional[str] = None,
    max_facilities: int = DEFAULT_MAX_FACILITIES,
    facilities: Optional[gpd.GeoDataFrame] = None,
    avoidance_mode: str = DEFAULT_AVOIDANCE_MODE,
) -> Dict[str, Any]:
    """Public wrapper for multi-facility lower-risk routing."""
    if facilities is None and destination_type:
        facilities = get_candidate_facilities(
            max_facilities=max_facilities,
            facility_type=destination_type,
        )

    return calculate_multiple_routes(
        user_lat=origin_lat,
        user_lon=origin_lon,
        facilities=facilities,
        max_facilities=max_facilities,
        avoidance_mode=avoidance_mode,
    )


# ============================================================
# DIAGNOSTIC EXPORT HELPERS
# ============================================================

def export_routing_diagnostics_report(
    origin_lat: float,
    origin_lon: float,
    output_json_path: Path = DIAGNOSTIC_JSON_OUTPUT,
    output_csv_path: Path = DIAGNOSTIC_CSV_OUTPUT,
) -> Dict[str, Any]:
    """
    Runs multi-facility audit and exports complete diagnostic JSON & CSV reports.
    """
    res = calculate_multiple_routes(user_lat=origin_lat, user_lon=origin_lon, max_facilities=15)
    
    # Write JSON
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)

    # Write CSV of facility diagnostics
    df_diag = pd.DataFrame(res.get("diagnostic_summary", []))
    df_diag.to_csv(output_csv_path, index=False)

    print(f"Diagnostics JSON saved to: {output_json_path}")
    print(f"Diagnostics CSV saved to: {output_csv_path}")

    return res


def save_multi_route_results(result: Dict[str, Any]) -> None:
    """Saves multi-route result to JSON."""
    with open(MULTI_ROUTE_OUTPUT, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=2)
    print(f"\nMulti-route results saved to: {MULTI_ROUTE_OUTPUT}")