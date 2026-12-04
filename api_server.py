"""
Fast/lightweight Starlette + Uvicorn REST API backend for the React AI-GIS Flood Intelligence Platform.
Reuses all existing Python GIS, routing, tactical directives, and live data engines in src/.
"""

import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
import pandas as pd
import uvicorn
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from src.ui.i18n import TRANSLATIONS
from src.ui.gis_service import (
    GIS_PATHS,
    load_village_dataframe,
    load_geojson_layer,
    get_village_centroid_and_bounds,
)
from src.facility_engine import load_facilities, add_user_distance
from src.emergency_decision_engine import get_village_context, get_facility
from src.flood_route_engine import calculate_lower_risk_route
from src.tactical_directives_engine import (
    evaluate_facility_coverage,
    generate_admin_tactical_directives,
)
from src.live_data.openweather import get_current_weather
from src.live_data.imd_alerts import fetch_imd_district_alerts, get_strongest_imd_alert
from src.live_data.sachet_alerts import get_sachet_alerts
from src.live_data.cwc_flood_status import get_cwc_summary
from src.live_data.elevation import get_terrain_elevation, get_landslide_proximity


def _clean_record(obj: Any) -> Any:
    """Recursively converts NaN/Inf/numpy scalars to JSON-safe Python primitives."""
    if isinstance(obj, dict):
        return {str(k): _clean_record(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean_record(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if hasattr(obj, "item"):
        try:
            return _clean_record(obj.item())
        except Exception:
            return str(obj)
    if pd.isna(obj) if not isinstance(obj, (str, bytes, bool, int, float, type(None))) else False:
        return None
    return obj


def _resolve_village_row(df: pd.DataFrame, village: str, district: Optional[str] = None) -> pd.Series:
    rows = df[df["village"].astype(str).str.casefold() == str(village).casefold()]
    if district and district != "All Districts":
        d_rows = rows[rows["district"].astype(str).str.casefold() == str(district).casefold()]
        if not d_rows.empty:
            rows = d_rows
    if rows.empty:
        return df.iloc[0]
    return rows.iloc[0]


async def health(request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "AI-GIS Flood Intelligence API"})


async def get_i18n(request: Request) -> JSONResponse:
    return JSONResponse(TRANSLATIONS)


def get_villages(request: Request) -> JSONResponse:
    df = load_village_dataframe()
    if df.empty:
        return JSONResponse({"error": "Village dataset unavailable"}, status_code=500)

    district = request.query_params.get("district", "All Districts")
    priority = request.query_params.get("priority", "All Priorities")

    filtered = df.copy()
    if district and district != "All Districts":
        filtered = filtered[filtered["district"].astype(str).str.casefold() == district.casefold()]
    if priority and priority != "All Priorities":
        filtered = filtered[filtered["welfare_priority"].astype(str).str.casefold() == priority.casefold()]

    display_cols = [
        "priority_rank", "village", "district", "block", "subdistric", "welfare_priority",
        "vulnerability_score", "flood_exposure_pct", "hospital_dist_km",
        "service_gap_score", "total_popu", "total_hous",
        "water_gap_score", "drainage_gap_score", "healthcare_gap_score",
        "river_distance_km", "welfare_priority_score", "flood_risk",
        "vulnerability_class", "priority_services", "priority_reason",
    ]
    cols = [c for c in display_cols if c in filtered.columns]
    records = _clean_record(filtered[cols].sort_values("priority_rank", ascending=True).to_dict(orient="records"))

    high_vuln = int((filtered["vulnerability_score"] >= 50).sum()) if "vulnerability_score" in filtered.columns else 0
    flood_exposed = int((filtered["flood_exposure_pct"] > 0).sum()) if "flood_exposure_pct" in filtered.columns else 0
    high_gaps = int((filtered["service_gap_score"] >= 50).sum()) if "service_gap_score" in filtered.columns else 0
    high_prio = int((filtered["welfare_priority"].astype(str).str.casefold() == "high").sum()) if "welfare_priority" in filtered.columns else 0

    fac_gdf = load_facilities()
    hosp_count = int(fac_gdf["facility_type"].astype(str).str.contains("Health", case=False, na=False).sum()) if not fac_gdf.empty else 0
    shelter_count = int(fac_gdf["facility_type"].astype(str).str.contains("Shelter", case=False, na=False).sum()) if not fac_gdf.empty else 0

    districts = sorted(df["district"].dropna().unique().tolist())

    return JSONResponse({
        "villages": records,
        "districts": districts,
        "summary": {
            "total_villages": int(len(filtered)),
            "high_vulnerability": high_vuln,
            "flood_exposed": flood_exposed,
            "high_service_gaps": high_gaps,
            "high_welfare_priority": high_prio,
            "mapped_healthcare": hosp_count,
            "mapped_shelters": shelter_count,
        },
    })


def get_village_detail(request: Request) -> JSONResponse:
    village = request.path_params["village"]
    district = request.query_params.get("district")
    radius_km = float(request.query_params.get("radius_km", "5.0"))

    df = load_village_dataframe()
    if df.empty:
        return JSONResponse({"error": "Dataset unavailable"}, status_code=500)

    row = _resolve_village_row(df, village, district)
    row_dict = _clean_record(row.to_dict())

    v_name = str(row_dict.get("village", village))
    d_name = str(row_dict.get("district", district or ""))

    try:
        v_ctx = get_village_context(v_name, d_name)
        row_dict["latitude"] = v_ctx.get("latitude")
        row_dict["longitude"] = v_ctx.get("longitude")
    except Exception:
        pass

    centroid, bounds, _ = get_village_centroid_and_bounds(v_name, d_name)
    if centroid and not row_dict.get("latitude"):
        row_dict["latitude"] = centroid[0]
        row_dict["longitude"] = centroid[1]

    coverage = evaluate_facility_coverage(row_dict, radius_km=radius_km)

    ref_lat = row_dict.get("latitude") or (centroid[0] if centroid else None)
    ref_lon = row_dict.get("longitude") or (centroid[1] if centroid else None)
    terrain = get_terrain_elevation(float(ref_lat), float(ref_lon)) if (ref_lat and ref_lon) else {}
    landslide_proximity = get_landslide_proximity(float(ref_lat), float(ref_lon)) if (ref_lat and ref_lon) else {}

    return JSONResponse({
        "record": row_dict,
        "centroid": centroid,
        "bounds": bounds,
        "facility_coverage": _clean_record(coverage),
        "terrain": _clean_record(terrain),
        "landslide_proximity": _clean_record(landslide_proximity),
    })


def get_facilities_list(request: Request) -> JSONResponse:
    fac_gdf = load_facilities()
    if fac_gdf.empty:
        return JSONResponse({"facilities": []})

    village = request.query_params.get("village")
    district = request.query_params.get("district")
    lat = request.query_params.get("lat")
    lon = request.query_params.get("lon")

    ref_lat, ref_lon = 20.378, 79.632
    if lat and lon:
        ref_lat, ref_lon = float(lat), float(lon)
    elif village:
        try:
            v_ctx = get_village_context(village, district)
            if v_ctx.get("latitude") and v_ctx.get("longitude"):
                ref_lat, ref_lon = float(v_ctx["latitude"]), float(v_ctx["longitude"])
        except Exception:
            pass

    with_dist = add_user_distance(fac_gdf, ref_lat, ref_lon)
    cols = [c for c in with_dist.columns if c != "geometry"]
    records = _clean_record(with_dist[cols].sort_values("user_distance_km", ascending=True).to_dict(orient="records"))
    return JSONResponse({"facilities": records})


_GEOJSON_BYTES_CACHE: Dict[str, bytes] = {}


def get_gis_layer(request: Request) -> Response:
    layer = request.path_params["layer"]
    if layer not in GIS_PATHS:
        return JSONResponse({"error": f"Unknown layer: {layer}"}, status_code=404)
    if layer not in _GEOJSON_BYTES_CACHE:
        path = GIS_PATHS[layer]
        if not path.exists() and layer == "villages" and GIS_PATHS["villages_fallback"].exists():
            path = GIS_PATHS["villages_fallback"]
        if not path.exists():
            return JSONResponse({"error": f"Layer file missing: {layer}"}, status_code=404)
        _GEOJSON_BYTES_CACHE[layer] = path.read_bytes()
    return Response(content=_GEOJSON_BYTES_CACHE[layer], media_type="application/json")


async def post_directives(request: Request) -> JSONResponse:
    body = await request.json()
    village = body.get("village", "Wadsa")
    district = body.get("district")
    radius_km = float(body.get("radius_km", 5.0))
    language = body.get("language", "English")

    df = load_village_dataframe()
    if df.empty:
        return JSONResponse({"error": "Dataset unavailable"}, status_code=500)

    row = _resolve_village_row(df, village, district)
    row_dict = row.to_dict()
    try:
        v_ctx = get_village_context(str(row_dict.get("village", village)), str(row_dict.get("district", district or "")))
        row_dict["latitude"] = v_ctx.get("latitude")
        row_dict["longitude"] = v_ctx.get("longitude")
    except Exception:
        pass

    result = generate_admin_tactical_directives(
        row_dict,
        radius_km=radius_km,
        language=language,
    )
    coverage = evaluate_facility_coverage(row_dict, radius_km=radius_km)

    return JSONResponse({
        "directives": _clean_record(result),
        "coverage": _clean_record(coverage),
    })


async def post_route(request: Request) -> JSONResponse:
    body = await request.json()
    origin_village = body.get("origin_village")
    origin_district = body.get("origin_district")
    dest_facility = body.get("dest_facility")
    o_lat = body.get("origin_lat")
    o_lon = body.get("origin_lon")
    d_lat = body.get("dest_lat")
    d_lon = body.get("dest_lon")

    try:
        if (o_lat is None or o_lon is None) and origin_village:
            v_ctx = get_village_context(origin_village, origin_district)
            o_lat, o_lon = v_ctx["latitude"], v_ctx["longitude"]
        if (d_lat is None or d_lon is None) and dest_facility:
            f_ctx = get_facility(dest_facility)
            d_lat, d_lon = f_ctx["latitude"], f_ctx["longitude"]

        if o_lat is None or o_lon is None or d_lat is None or d_lon is None:
            return JSONResponse({"error": "Origin or destination coordinates missing"}, status_code=400)

        route_res = calculate_lower_risk_route(float(o_lat), float(o_lon), float(d_lat), float(d_lon))
        return JSONResponse({"status": "SUCCESS", "route": _clean_record(route_res)})
    except Exception as exc:
        return JSONResponse({"status": "ERROR", "error": str(exc)}, status_code=400)


def get_live_telemetry(request: Request) -> JSONResponse:
    district = request.path_params["district"]
    lat = float(request.query_params.get("lat", "20.10"))
    lon = float(request.query_params.get("lon", "79.30"))

    weather = {}
    imd = {}
    imd_strongest = None
    sachet = {}
    cwc = {}

    try:
        weather = get_current_weather(lat, lon)
    except Exception as e:
        weather = {"status": "ERROR", "error": str(e)}

    try:
        imd = fetch_imd_district_alerts(district)
        imd_strongest = get_strongest_imd_alert(imd)
    except Exception as e:
        imd = {"status": "ERROR", "error": str(e)}

    try:
        sachet = get_sachet_alerts(district=district)
    except Exception as e:
        sachet = {"status": "ERROR", "error": str(e), "alerts": []}

    try:
        cwc = get_cwc_summary(district=district)
    except Exception as e:
        cwc = {"status": "ERROR", "error": str(e), "stations_count": 0}

    return JSONResponse(_clean_record({
        "weather": weather,
        "imd": imd,
        "imd_strongest": imd_strongest,
        "sachet": sachet,
        "cwc": cwc,
    }))


def get_system_audit(request: Request) -> JSONResponse:
    layers = []
    for k, p in GIS_PATHS.items():
        layers.append({
            "key": k,
            "path": str(p),
            "exists": p.exists(),
            "size_kb": round(p.stat().st_size / 1024.0, 1) if p.exists() else 0.0,
            "crs": "EPSG:4326 (WGS84)",
        })

    # Live connector health probes
    connectors = []
    try:
        w = get_current_weather(20.10, 79.30)
        connectors.append({"name": "OpenWeather / Live Meteo", "status": "LIVE" if w.get("status") == "SUCCESS" else "STANDBY", "detail": w.get("source", "Weather API")})
    except Exception as e:
        connectors.append({"name": "OpenWeather / Live Meteo", "status": "ERROR", "detail": str(e)})

    try:
        imd = fetch_imd_district_alerts("Gadchiroli")
        connectors.append({"name": "IMD District CAP Feed", "status": "LIVE" if imd.get("status") == "SUCCESS" else "STANDBY", "detail": str(imd.get("status", "UNKNOWN"))})
    except Exception as e:
        connectors.append({"name": "IMD District CAP Feed", "status": "ERROR", "detail": str(e)})

    try:
        sac = get_sachet_alerts("Gadchiroli")
        connectors.append({"name": "NDMA SACHET CAP", "status": "LIVE" if sac.get("status") == "SUCCESS" else "STANDBY", "detail": f"{len(sac.get('alerts') or [])} active alerts"})
    except Exception as e:
        connectors.append({"name": "NDMA SACHET CAP", "status": "ERROR", "detail": str(e)})

    try:
        cwc = get_cwc_summary("Gadchiroli")
        connectors.append({"name": "CWC Flood Portal", "status": "LIVE" if cwc.get("status") == "SUCCESS" else "STANDBY", "detail": f"{cwc.get('stations_count', 0)} stations"})
    except Exception as e:
        connectors.append({"name": "CWC Flood Portal", "status": "ERROR", "detail": str(e)})

    try:
        elev = get_terrain_elevation(20.615, 79.974)
        connectors.append({"name": "Copernicus 90m DEM Elevation", "status": "LIVE" if elev.get("status") == "SUCCESS" else "STANDBY", "detail": elev.get("source", "Open-Meteo DEM")})
    except Exception as e:
        connectors.append({"name": "Copernicus 90m DEM Elevation", "status": "ERROR", "detail": str(e)})

    return JSONResponse({"layers": layers, "connectors": connectors})


DISTRICT_DDMA_HELPLINES = {
    "Chandrapur": {"control_room": "1077", "collectorate_phone": "07172-251412"},
    "Gadchiroli": {"control_room": "1077", "collectorate_phone": "07132-222001"},
    "Bhandara": {"control_room": "1077", "collectorate_phone": "07184-252414"},
}


def _build_local_offices(row_dict: Dict[str, Any]) -> Dict[str, Any]:
    v_name = str(row_dict.get("village") or "Unknown Village")
    d_name = str(row_dict.get("district") or "Maharashtra")
    taluka = str(row_dict.get("subdistric") or row_dict.get("block") or d_name)
    ddma = DISTRICT_DDMA_HELPLINES.get(d_name, {"control_room": "1077", "collectorate_phone": "1070"})

    return {
        "village": v_name,
        "taluka": taluka,
        "district": d_name,
        "admin_office": {
            "name": f"{taluka} Tehsil & Local Administration Office",
            "secondary": f"{d_name} District Disaster Management Authority (DDMA)",
            "helpline": ddma["control_room"],
            "phone": ddma["collectorate_phone"],
            "role": "Immediate evacuation, relief camp & civil administration dispatch",
        },
        "post_office": {
            "name": f"{v_name} Branch Post Office (BO) / {taluka} Sub Post Office (SO)",
            "secondary": f"India Post {d_name} Postal Division",
            "helpline": "1800-266-6868",
            "phone": "1800-266-6868",
            "role": "Local village communication relay, community alert & postal checkpoint",
        },
    }


async def get_sos_contacts(request: Request) -> JSONResponse:
    village = request.path_params["village"]
    district = request.query_params.get("district")
    df = load_village_dataframe()
    if df.empty:
        return JSONResponse({"error": "Dataset unavailable"}, status_code=500)
    row = _resolve_village_row(df, village, district)
    row_dict = _clean_record(row.to_dict())
    return JSONResponse(_build_local_offices(row_dict))


async def post_sos_dispatch(request: Request) -> JSONResponse:
    body = await request.json()
    village = body.get("village", "Wadsa")
    district = body.get("district")
    note = str(body.get("note") or "").strip()
    sender_phone = str(body.get("sender_phone") or "").strip()
    targets = body.get("targets") or ["admin_office", "post_office"]

    df = load_village_dataframe()
    if df.empty:
        return JSONResponse({"error": "Dataset unavailable"}, status_code=500)
    row = _resolve_village_row(df, village, district)
    row_dict = _clean_record(row.to_dict())
    try:
        v_ctx = get_village_context(str(row_dict.get("village", village)), str(row_dict.get("district", district or "")))
        lat = v_ctx.get("latitude")
        lon = v_ctx.get("longitude")
    except Exception:
        lat, lon = None, None

    offices = _build_local_offices(row_dict)
    now_utc = datetime.now(timezone.utc).isoformat()
    sos_id = f"SOS-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

    dispatched_to = []
    if "admin_office" in targets:
        dispatched_to.append(offices["admin_office"]["name"])
    if "post_office" in targets:
        dispatched_to.append(offices["post_office"]["name"])

    entry = {
        "sos_id": sos_id,
        "timestamp_utc": now_utc,
        "village": offices["village"],
        "taluka": offices["taluka"],
        "district": offices["district"],
        "coordinates": {"latitude": lat, "longitude": lon},
        "vulnerability_score": row_dict.get("vulnerability_score"),
        "flood_exposure_pct": row_dict.get("flood_exposure_pct"),
        "dispatched_to": dispatched_to,
        "note": note or "Emergency SOS assistance requested",
        "sender_phone": sender_phone or "Not provided",
        "status": "DISPATCHED",
    }

    log_path = Path(__file__).resolve().parent / "outputs" / "sos_dispatch_log.json"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        existing = []
        if log_path.exists():
            existing = json.loads(log_path.read_text(encoding="utf-8"))
            if not isinstance(existing, list):
                existing = []
        existing.append(entry)
        log_path.write_text(json.dumps(existing[-100:], indent=2), encoding="utf-8")
    except Exception:
        pass

    return JSONResponse({"status": "DISPATCHED", "receipt": entry, "offices": offices})


DIST_DIR = Path(__file__).resolve().parent / "frontend" / "dist"


async def spa_fallback(request: Request) -> Response:
    index_file = DIST_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return JSONResponse({"status": "ok", "message": "API running. Build frontend/dist for bundled UI."})


routes = [
    Route("/api/health", health, methods=["GET"]),
    Route("/api/i18n", get_i18n, methods=["GET"]),
    Route("/api/villages", get_villages, methods=["GET"]),
    Route("/api/village/{village}", get_village_detail, methods=["GET"]),
    Route("/api/facilities", get_facilities_list, methods=["GET"]),
    Route("/api/gis/{layer}", get_gis_layer, methods=["GET"]),
    Route("/api/directives", post_directives, methods=["POST"]),
    Route("/api/route", post_route, methods=["POST"]),
    Route("/api/live/{district}", get_live_telemetry, methods=["GET"]),
    Route("/api/system/audit", get_system_audit, methods=["GET"]),
    Route("/api/sos/contacts/{village}", get_sos_contacts, methods=["GET"]),
    Route("/api/sos", post_sos_dispatch, methods=["POST"]),
]

if (DIST_DIR / "assets").exists():
    routes.append(Mount("/assets", app=StaticFiles(directory=str(DIST_DIR / "assets")), name="assets"))

routes.append(Route("/", spa_fallback, methods=["GET"]))
routes.append(Route("/{full_path:path}", spa_fallback, methods=["GET"]))

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
]

app = Starlette(debug=False, routes=routes, middleware=middleware)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
