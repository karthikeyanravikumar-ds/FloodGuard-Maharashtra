"""
GIS Data Service Layer for AI-GIS FVWPS.

Provides cached, high-performance geospatial data loading, spatial queries,
village geometry extraction, bounding box calculations, and layer management.
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
import geopandas as gpd
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"
GIS_DIR = DATA_DIR / "external"
SHELTER_DIR = DATA_DIR / "shelters"

DATA_FILE = OUTPUT_DIR / "village_ai_final.csv"

GIS_PATHS = {
    "study_area": GIS_DIR / "study_area_3districts.geojson",
    "villages": GIS_DIR / "village_ai_final_fixed.geojson",
    "villages_fallback": GIS_DIR / "village_ai_final.geojson",
    "flood": GIS_DIR / "village_flooded_area_district.geojson",
    "flood_raw": GIS_DIR / "flood_area.geojson",
    "rivers": GIS_DIR / "river_network_in_district.geojson",
    "roads": GIS_DIR / "road.geojson",
    "hospitals": GIS_DIR / "hospitals_3districts.geojson",
    "facilities": SHELTER_DIR / "potential_evacuation_facilities_3districts_final.geojson",
    "landslides": GIS_DIR / "landslides_maharashtra.geojson",
    "admin_offices": GIS_DIR / "admin_institutions_3districts.geojson",
}

# Alias resolution mapping for village names
VILLAGE_ALIASES = {
    "wadsa": "Municipal Council Desaiganj",
}


@st.cache_data(show_spinner=False)
def load_village_dataframe() -> pd.DataFrame:
    """Loads and standardizes the village AI/ML welfare prioritization tabular dataset."""
    if DATA_FILE.exists():
        df = pd.read_csv(DATA_FILE, low_memory=False)
    elif GIS_PATHS["villages"].exists():
        gdf = gpd.read_file(GIS_PATHS["villages"])
        df = pd.DataFrame(gdf.drop(columns=["geometry"], errors="ignore"))
    elif GIS_PATHS["villages_fallback"].exists():
        gdf = gpd.read_file(GIS_PATHS["villages_fallback"])
        df = pd.DataFrame(gdf.drop(columns=["geometry"], errors="ignore"))
    else:
        return pd.DataFrame()
    numeric_cols = [
        "vulnerability_score",
        "welfare_priority_score",
        "flood_exposure_pct",
        "hospital_dist_km",
        "underserved_score",
        "service_gap_score",
        "total_popu",
        "total_hous",
        "priority_rank",
        "flood_score_contribution",
        "population_score_contribution",
        "service_gap_score_contribution",
        "river_vulnerability_score_contribution",
        "healthcare_gap_score",
        "water_gap_score",
        "drainage_gap_score",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


@st.cache_data(show_spinner=False)
def load_geojson_layer(layer_key: str) -> Optional[Dict[str, Any]]:
    """Cached GeoJSON layer loader."""
    path = GIS_PATHS.get(layer_key)
    if not path or not path.exists():
        if layer_key == "villages" and GIS_PATHS["villages_fallback"].exists():
            path = GIS_PATHS["villages_fallback"]
        else:
            return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def get_village_centroid_and_bounds(
    village_name: str,
    district: Optional[str] = None,
) -> Tuple[List[float], Optional[List[List[float]]], Optional[Dict[str, Any]]]:
    """
    Finds the centroid coordinates [lat, lon], bounding box, and GeoJSON feature
    for a given village name with district and alias support.
    """
    villages_geojson = load_geojson_layer("villages")
    if not villages_geojson:
        return [20.10, 79.30], None, None

    req_name = str(village_name).strip().casefold()
    target_name = VILLAGE_ALIASES.get(req_name, req_name).casefold()
    req_district = str(district).strip().casefold() if district and district != "All Districts" else None

    matched_feature = None
    for feat in villages_geojson.get("features", []):
        props = feat.get("properties", {}) or {}
        p_name = str(props.get("village", props.get("name", ""))).strip().casefold()
        subdist = str(props.get("subdistric", "")).strip().casefold()
        p_dist = str(props.get("district", "")).strip().casefold()

        if req_district and p_dist and p_dist != req_district:
            continue

        if (
            p_name == target_name
            or p_name == req_name
            or (req_name in p_name)
            or (req_name in subdist)
        ):
            matched_feature = feat
            break

    # If not matched with district constraint, fallback to name-only match
    if not matched_feature and req_district:
        for feat in villages_geojson.get("features", []):
            props = feat.get("properties", {}) or {}
            p_name = str(props.get("village", props.get("name", ""))).strip().casefold()
            subdist = str(props.get("subdistric", "")).strip().casefold()
            
            if (
                p_name == target_name
                or p_name == req_name
                or (req_name in p_name)
                or (req_name in subdist)
            ):
                matched_feature = feat
                break

    if not matched_feature:
        return [20.10, 79.30], None, None

    # Compute centroid and bbox from coordinates
    geom = matched_feature.get("geometry", {})
    raw_coords = geom.get("coordinates", [])
    all_points = []

    def walk_coords(c):
        if isinstance(c, (list, tuple)):
            if len(c) == 2 and isinstance(c[0], (int, float)) and isinstance(c[1], (int, float)):
                all_points.append((float(c[0]), float(c[1])))
            else:
                for sub in c:
                    walk_coords(sub)

    walk_coords(raw_coords)

    if not all_points:
        return [20.10, 79.30], None, matched_feature

    lons = [p[0] for p in all_points]
    lats = [p[1] for p in all_points]
    
    avg_lat = sum(lats) / len(lats)
    avg_lon = sum(lons) / len(lons)

    # Validate coordinate range for study area (Maharashtra: ~18-22 lat, ~77-82 lon)
    if not (15.0 <= avg_lat <= 25.0 and 70.0 <= avg_lon <= 85.0):
        # Swap if inverted
        if 15.0 <= avg_lon <= 25.0 and 70.0 <= avg_lat <= 85.0:
            avg_lat, avg_lon = avg_lon, avg_lat

    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)

    bounds = [[min_lat, min_lon], [max_lat, max_lon]]
    return [avg_lat, avg_lon], bounds, matched_feature


def get_village_summary(village_name: str, district: Optional[str] = None) -> Optional[pd.Series]:
    """Fetches the tabular row for the given village from village_ai_final.csv."""
    df = load_village_dataframe()
    if df.empty:
        return None

    req_name = str(village_name).strip().casefold()
    mask = df["village"].astype(str).str.strip().str.casefold() == req_name

    if district and district != "All Districts":
        d_mask = df["district"].astype(str).str.strip().str.casefold() == district.strip().casefold()
        combined = df[mask & d_mask]
        if not combined.empty:
            return combined.iloc[0]

    matches = df[mask]
    if not matches.empty:
        return matches.iloc[0]

    return None
