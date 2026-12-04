"""
Live Terrain Elevation, Slope & Landslide Proximity Engine.

- Uses Open-Meteo Elevation API (Copernicus 90m DEM) for real-time terrain elevation
  and 5-point local slope calculation around a coordinate.
- Computes metric (EPSG:32644) proximity to historical landslide features if present
  in data/external/landslides_maharashtra.geojson.
"""

import math
from pathlib import Path
from typing import Any, Dict, List, Optional
import geopandas as gpd
import requests
from shapely.geometry import Point

BASE_DIR = Path(__file__).resolve().parents[2]
LANDSLIDE_FILE = BASE_DIR / "data" / "external" / "landslides_maharashtra.geojson"

_ELEVATION_CACHE: Dict[str, Dict[str, Any]] = {}
_LANDSLIDE_GDF: Optional[gpd.GeoDataFrame] = None


def get_landslides_gdf() -> gpd.GeoDataFrame:
    """Loads historical landslide features in metric CRS (EPSG:32644)."""
    global _LANDSLIDE_GDF
    if _LANDSLIDE_GDF is None:
        if LANDSLIDE_FILE.exists():
            try:
                gdf = gpd.read_file(LANDSLIDE_FILE)
                if not gdf.empty:
                    if gdf.crs is None or gdf.crs.to_string() != "EPSG:32644":
                        gdf = gdf.to_crs("EPSG:32644")
                _LANDSLIDE_GDF = gdf
            except Exception:
                _LANDSLIDE_GDF = gpd.GeoDataFrame()
        else:
            _LANDSLIDE_GDF = gpd.GeoDataFrame()
    return _LANDSLIDE_GDF


def get_terrain_elevation(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Fetches real Copernicus 90m DEM elevation (meters) and estimates local terrain slope
    by sampling center + 4 cardinal offsets (~500m) via Open-Meteo Elevation API.
    """
    cache_key = f"{round(latitude, 3)},{round(longitude, 3)}"
    if cache_key in _ELEVATION_CACHE:
        return _ELEVATION_CACHE[cache_key]

    # ~0.0045 deg ≈ 500m
    d = 0.0045
    lats = [latitude, latitude + d, latitude - d, latitude, latitude]
    lons = [longitude, longitude, longitude, longitude + d, longitude - d]

    try:
        elevs: List[float] = []
        last_err: Optional[Exception] = None
        for _ in range(2):
            try:
                resp = requests.get(
                    "https://api.open-meteo.com/v1/elevation",
                    params={
                        "latitude": ",".join(f"{x:.5f}" for x in lats),
                        "longitude": ",".join(f"{x:.5f}" for x in lons),
                    },
                    timeout=10,
                )
                resp.raise_for_status()
                elevs = resp.json().get("elevation", [])
                if elevs:
                    break
            except Exception as err:
                last_err = err
        if not elevs:
            raise last_err or ValueError("Empty elevation response")

        center_m = float(elevs[0])
        min_m = float(min(elevs))
        max_m = float(max(elevs))
        relief_m = max_m - min_m

        # Approximate local slope over ~1000m span
        slope_deg = math.degrees(math.atan2(relief_m, 1000.0))

        if slope_deg >= 15.0:
            terrain_class = "Steep / Landslide-Prone Slope"
        elif slope_deg >= 5.0:
            terrain_class = "Moderate Slope"
        elif center_m <= 210.0:
            terrain_class = "Low-Lying Floodplain"
        else:
            terrain_class = "Gentle Plain"

        result = {
            "status": "SUCCESS",
            "source": "Open-Meteo Copernicus 90m DEM",
            "elevation_m": round(center_m, 1),
            "min_elevation_m": round(min_m, 1),
            "max_elevation_m": round(max_m, 1),
            "local_relief_m": round(relief_m, 1),
            "local_slope_deg": round(slope_deg, 2),
            "terrain_class": terrain_class,
        }
        _ELEVATION_CACHE[cache_key] = result
        return result
    except Exception as e:
        return {
            "status": "UNAVAILABLE",
            "source": "Open-Meteo DEM",
            "elevation_m": None,
            "local_slope_deg": None,
            "terrain_class": "Elevation unavailable",
            "error": str(e),
        }


def get_landslide_proximity(latitude: float, longitude: float, radius_km: float = 10.0) -> Dict[str, Any]:
    """Computes distance (km) and count of mapped historical landslides within radius_km."""
    gdf = get_landslides_gdf()
    if gdf.empty:
        return {
            "dataset_loaded": True,
            "total_mapped_events": 0,
            "events_within_radius": 0,
            "nearest_landslide_km": None,
            "radius_km": radius_km,
        }

    try:
        pt_proj = gpd.GeoSeries([Point(longitude, latitude)], crs="EPSG:4326").to_crs("EPSG:32644").iloc[0]
        dists_km = gdf.geometry.distance(pt_proj) / 1000.0
        within = int((dists_km <= radius_km).sum())
        nearest = round(float(dists_km.min()), 2) if len(dists_km) > 0 else None
        return {
            "dataset_loaded": True,
            "total_mapped_events": int(len(gdf)),
            "events_within_radius": within,
            "nearest_landslide_km": nearest,
            "radius_km": radius_km,
        }
    except Exception:
        return {
            "dataset_loaded": False,
            "total_mapped_events": 0,
            "events_within_radius": 0,
            "nearest_landslide_km": None,
            "radius_km": radius_km,
        }
