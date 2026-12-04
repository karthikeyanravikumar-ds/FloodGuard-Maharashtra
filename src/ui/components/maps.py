"""
GIS Decision Map Component for AI-GIS FVWPS.

Provides an interactive Folium map synchronized with village selection,
distinct polygon highlighting, permanent centroid badge marker, surrounding village context,
multi-layer toggles, analytical mode choropleths, intelligent dynamic fit_bounds,
route rendering, facility markers, destination beacon, and transparent metadata attribution.
"""

from typing import Optional, Dict, Any, List, Tuple
import textwrap
import folium
from folium.plugins import Fullscreen
import streamlit as st

try:
    from streamlit_folium import st_folium
except ImportError:
    st_folium = None

from src.ui.theme import THEME
from src.ui.gis_service import (
    load_geojson_layer,
    get_village_centroid_and_bounds,
    VILLAGE_ALIASES,
)


def render_map_legend(mode: str = "DEFAULT"):
    """Renders a clean, accessible map legend card tailored to the analytical mode with zero raw HTML artifacts."""
    mode_upper = (mode or "DEFAULT").upper()
    
    if mode_upper == "VULNERABILITY":
        legend_items = """
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#06b6d4; border:2px solid #0891b2; border-radius:2px;"></span>
    <span><b>Selected Village</b></span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#ef4444; opacity:0.75; border:1px solid #991b1b; border-radius:2px;"></span>
    <span>High Vulnerability (Score ≥ 50)</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#f59e0b; opacity:0.65; border:1px solid #b45309; border-radius:2px;"></span>
    <span>Moderate Vulnerability (Score 30–50)</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#10b981; opacity:0.55; border:1px solid #047857; border-radius:2px;"></span>
    <span>Low Vulnerability (Score < 30)</span>
</div>
"""
    elif mode_upper == "WELFARE_PRIORITY":
        legend_items = """
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#06b6d4; border:2px solid #0891b2; border-radius:2px;"></span>
    <span><b>Selected Village</b></span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#ef4444; opacity:0.75; border:1px solid #991b1b; border-radius:2px;"></span>
    <span>High Welfare Priority</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#f59e0b; opacity:0.65; border:1px solid #b45309; border-radius:2px;"></span>
    <span>Moderate Welfare Priority</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#10b981; opacity:0.55; border:1px solid #047857; border-radius:2px;"></span>
    <span>Low Welfare Priority</span>
</div>
"""
    elif mode_upper == "SERVICE_GAP":
        legend_items = """
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#06b6d4; border:2px solid #0891b2; border-radius:2px;"></span>
    <span><b>Selected Village</b></span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#7c3aed; opacity:0.75; border:1px solid #5b21b6; border-radius:2px;"></span>
    <span>High Service Deficit (Score ≥ 60)</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#0284c7; opacity:0.65; border:1px solid #0369a1; border-radius:2px;"></span>
    <span>Moderate Service Deficit (Score 40–60)</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#0d9488; opacity:0.55; border:1px solid #0f766e; border-radius:2px;"></span>
    <span>Lower Service Deficit (Score < 40)</span>
</div>
"""
    elif mode_upper == "FLOOD_EXPOSURE":
        legend_items = """
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#06b6d4; border:2px solid #0891b2; border-radius:2px;"></span>
    <span><b>Selected Village</b></span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#dc2626; opacity:0.75; border:1px solid #991b1b; border-radius:2px;"></span>
    <span>High Flood Exposure (Area ≥ 5%)</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#f97316; opacity:0.65; border:1px solid #c2410c; border-radius:2px;"></span>
    <span>Moderate Inundation (Area > 0%)</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#ef4444; opacity:0.45; border:1px solid #991b1b; border-radius:2px;"></span>
    <span>NRSC Flood Inundation Polygon</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:3px; background:#0284c7;"></span>
    <span>River Drainage Network</span>
</div>
"""
    elif mode_upper == "FACILITIES":
        legend_items = """
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#06b6d4; border:2px solid #0891b2; border-radius:2px;"></span>
    <span><b>Selected Village</b></span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="font-size:14px;">🏥</span>
    <span>Healthcare Facility (15 Mapped Clinics)</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:2px; background:#64748b;"></span>
    <span>Road Access Corridors</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:4px; background:#0284c7; border-radius:2px;"></span>
    <span>Active Lower-Risk Route</span>
</div>
"""
    else:
        # Default Multi-Layer Overview
        legend_items = """
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#06b6d4; border:2px solid #0891b2; border-radius:2px;"></span>
    <span><b>Selected Village</b></span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#ef4444; opacity:0.6; border:1px solid #991b1b; border-radius:2px;"></span>
    <span>Flood Inundation Zone</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:3px; background:#0284c7;"></span>
    <span>River Network</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:2px; background:#64748b;"></span>
    <span>Road Corridors</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="font-size:14px;">🏥</span>
    <span>Healthcare Facility</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:4px; background:#0284c7; border-radius:2px;"></span>
    <span>Lower-Risk Route</span>
</div>
<div style="display:flex; align-items:center; gap:8px;">
    <span style="display:inline-block; width:16px; height:12px; background:#fee2e2; border:1px solid #dc2626; border-radius:2px;"></span>
    <span>High Priority Area (Rank ≤ 10)</span>
</div>
"""

    html_block = textwrap.dedent(f"""
<div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:{THEME.radius.md}; padding:12px 16px; margin-top:10px; font-size:12px;">
    <div style="font-weight:700; color:{THEME.colors.text_primary}; margin-bottom:8px; text-transform:uppercase; font-size:11px; letter-spacing:0.05em;">
        🗺️ Map Legend ({mode_upper.replace('_', ' ').title()})
    </div>
    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap:8px;">
        {legend_items.strip()}
    </div>
</div>
""").strip()

    st.markdown(html_block, unsafe_allow_html=True)


def render_map_metadata_panel():
    """Renders a compact, structured metadata panel detailing GIS layer sources and baseline provenance."""
    meta_html = """
<div style="background-color:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:12px 14px; margin-top:10px;">
    <div style="font-size:11px; font-weight:700; color:#475569; letter-spacing:0.05em; text-transform:uppercase; margin-bottom:8px;">
        🛰️ MAP DATA SOURCES & ATTRIBUTION
    </div>
    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:8px; font-size:12px; color:#334155;">
        <div>• <strong>Flood:</strong> NRSC ISRO Satellite Baseline</div>
        <div>• <strong>Hydrography:</strong> Central Water Commission / WRD</div>
        <div>• <strong>Roads & Facilities:</strong> OpenStreetMap / SOI</div>
        <div>• <strong>Basemap:</strong> Keyless OpenStreetMap</div>
    </div>
    <div style="font-size:11px; color:#64748b; margin-top:8px; border-top:1px solid #e2e8f0; padding-top:6px;">
        Notice: GIS layers represent baseline structural models. Always follow official district emergency broadcasts.
    </div>
</div>
"""
    st.markdown(meta_html, unsafe_allow_html=True)


def render_map_context_panel(village_data: Dict[str, Any], on_route_click: Optional[str] = None):
    """
    Renders the redesigned Active Village Context panel using high-contrast, structured UI.
    Avoids truncated delta pills and provides clean layout for key risk metrics.
    """
    v_name = str(village_data.get("village", "Unknown Village"))
    d_name = str(village_data.get("district", "Maharashtra"))
    vuln = float(village_data.get("vulnerability_score", 0) or 0.0)
    flood = float(village_data.get("flood_exposure_pct", 0) or 0.0)
    service = float(village_data.get("service_gap_score", 0) or 0.0)
    priority = str(village_data.get("welfare_priority", "Moderate")).title()
    rank = village_data.get("priority_rank", "—")

    # Priority badge colors
    p_lower = priority.lower()
    if "high" in p_lower or "critical" in p_lower:
        badge_bg = "#fef2f2"
        badge_border = "#fecaca"
        badge_text = "#991b1b"
    elif "moderate" in p_lower:
        badge_bg = "#fffbeb"
        badge_border = "#fde68a"
        badge_text = "#92400e"
    else:
        badge_bg = "#f0fdf4"
        badge_border = "#bbf7d0"
        badge_text = "#166534"

    card_html = f"""
<div style="background-color:#ffffff; border:1px solid #e2e8f0; border-radius:10px; padding:16px; margin-bottom:14px; box-shadow:0 1px 3px rgba(0,0,0,0.05);">
    <div style="font-size:11px; font-weight:700; color:#64748b; letter-spacing:0.05em; text-transform:uppercase; margin-bottom:4px;">
        ACTIVE VILLAGE CONTEXT
    </div>
    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px;">
        <div>
            <div style="font-size:18px; font-weight:800; color:#0f172a; line-height:1.2;">📍 {v_name}</div>
            <div style="font-size:12px; color:#64748b; margin-top:2px;">{d_name} District &nbsp;•&nbsp; Rank: <strong style="color:#0f172a;">#{rank}</strong></div>
        </div>
        <span style="background-color:{badge_bg}; border:1px solid {badge_border}; color:{badge_text}; font-size:11px; font-weight:700; padding:3px 8px; border-radius:6px;">
            {priority}
        </span>
    </div>
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">
        <div style="background-color:#f8fafc; border:1px solid #f1f5f9; border-radius:8px; padding:10px;">
            <div style="font-size:11px; font-weight:600; color:#64748b; margin-bottom:2px;">Vulnerability</div>
            <div style="font-size:16px; font-weight:800; color:#0f172a;">{vuln:.1f} <span style="font-size:11px; font-weight:500; color:#64748b;">/ 100</span></div>
        </div>
        <div style="background-color:#f8fafc; border:1px solid #f1f5f9; border-radius:8px; padding:10px;">
            <div style="font-size:11px; font-weight:600; color:#64748b; margin-bottom:2px;">Flood Exposure</div>
            <div style="font-size:16px; font-weight:800; color:{'#b91c1c' if flood > 0 else '#0f172a'};">{flood:.2f}%</div>
        </div>
        <div style="background-color:#f8fafc; border:1px solid #f1f5f9; border-radius:8px; padding:10px;">
            <div style="font-size:11px; font-weight:600; color:#64748b; margin-bottom:2px;">Service Gap</div>
            <div style="font-size:16px; font-weight:800; color:#0f172a;">{service:.1f} <span style="font-size:11px; font-weight:500; color:#64748b;">/ 100</span></div>
        </div>
        <div style="background-color:#f8fafc; border:1px solid #f1f5f9; border-radius:8px; padding:10px;">
            <div style="font-size:11px; font-weight:600; color:#64748b; margin-bottom:2px;">Priority Tier</div>
            <div style="font-size:14px; font-weight:800; color:#0f172a; margin-top:2px;">{priority}</div>
        </div>
    </div>
</div>
"""
    st.markdown(card_html, unsafe_allow_html=True)


def _to_lat_lon(point: Any) -> Optional[Tuple[float, float]]:
    """Converts varied coordinate pairs to valid [lat, lon] tuple."""
    if not isinstance(point, (list, tuple)) or len(point) < 2:
        return None
    try:
        p0 = float(point[0])
        p1 = float(point[1])
        # Standard Maharashtra latitude is ~ 18.0 - 22.5, longitude is ~ 77.0 - 82.0
        if 15.0 <= p0 <= 25.0 and 70.0 <= p1 <= 85.0:
            return (p0, p1)
        elif 15.0 <= p1 <= 25.0 and 70.0 <= p0 <= 85.0:
            return (p1, p0)
        return (p0, p1)
    except Exception:
        return None


def build_folium_gis_map(
    selected_village: str,
    district: Optional[str] = None,
    user_coords: Optional[Tuple[float, float]] = None,
    basemap_style: str = "OpenStreetMap",
    show_study_area: bool = True,
    show_villages: bool = True,
    show_flood: bool = True,
    show_rivers: bool = True,
    show_roads: bool = False,
    show_hospitals: bool = True,
    show_facilities: bool = True,
    show_shelters: bool = True,
    show_routes: bool = True,
    show_user_loc: bool = True,
    active_route: Optional[Dict[str, Any]] = None,
    destination_coords: Optional[Tuple[float, float]] = None,
    zoom_override: Optional[int] = None,
    analysis_mode: str = "DEFAULT",
) -> folium.Map:
    """
    Builds the high-grade Folium GIS Map with:
    - Distinct selected village polygon highlighting + Centroid label badge
    - Subdued surrounding villages context with mode choropleths
    - Intelligent automatic fit_bounds on routes, facilities, or village extent
    - Visual hierarchy of hazards (Flood Zones, Rivers, Roads, Routes)
    - Grouped facility markers with destination beacon
    - User location pin when user coordinates are shared
    - Keyless, reliable basemap tiles (OpenStreetMap, Esri Satellite, OpenTopoMap)
    """
    # 1. Compute Centroid & Bounding Box for the selected village
    centroid, bounds, selected_feature = get_village_centroid_and_bounds(selected_village, district)
    
    map_center = centroid
    map_zoom = zoom_override if zoom_override is not None else 12

    # Reliable keyless tile providers (100% free of API key requirements)
    tile_providers = {
        "OpenStreetMap": ("OpenStreetMap", None),
        "Satellite (Esri)": (
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            "Esri World Imagery",
        ),
        "Terrain (OpenTopoMap)": (
            "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, &copy; <a href="http://viewfinderpanoramas.org">SRTM</a> | Map style: &copy; <a href="https://opentopomap.org">OpenTopoMap</a>',
        ),
    }

    tile_url, attr = tile_providers.get(basemap_style, ("OpenStreetMap", None))

    m = folium.Map(
        location=map_center,
        zoom_start=map_zoom,
        tiles=tile_url,
        attr=attr,
        control_scale=True,
        prefer_canvas=True,
    )
    Fullscreen().add_to(m)

    # 2. Add District Study Area Boundary
    if show_study_area:
        study_geojson = load_geojson_layer("study_area")
        if study_geojson:
            folium.GeoJson(
                study_geojson,
                name="District Boundaries",
                style_function=lambda x: {
                    "fillColor": "#0284c7",
                    "fillOpacity": 0.02,
                    "color": "#334155",
                    "weight": 1.5,
                    "dashArray": "4, 4",
                },
            ).add_to(m)

    # 3. Add Road Corridors (Subtle underneath hazard layers)
    if show_roads:
        roads_geojson = load_geojson_layer("roads")
        if roads_geojson:
            folium.GeoJson(
                roads_geojson,
                name="Road Corridors",
                style_function=lambda x: {
                    "color": "#64748b",
                    "weight": 1.0,
                    "opacity": 0.40,
                },
            ).add_to(m)

    # 4. Add Flood Inundation Zones
    if show_flood:
        flood_geojson = load_geojson_layer("flood")
        if flood_geojson:
            folium.GeoJson(
                flood_geojson,
                name="Flood Inundation Zones (NRSC Baseline)",
                style_function=lambda x: {
                    "fillColor": "#ef4444",
                    "color": "#991b1b",
                    "weight": 1.0,
                    "fillOpacity": 0.50 if analysis_mode == "FLOOD_EXPOSURE" else 0.40,
                },
                tooltip=folium.GeoJsonTooltip(
                    fields=["subdistric", "district"],
                    aliases=["Subdistrict:", "District:"],
                    localize=True,
                ) if "features" in flood_geojson and flood_geojson["features"] and "subdistric" in (flood_geojson["features"][0].get("properties") or {}) else "Flood Inundation Zone (NRSC Satellite Baseline)",
            ).add_to(m)

    # 5. Add River Drainage Network (Rendered distinctly on top of flood zones)
    if show_rivers:
        rivers_geojson = load_geojson_layer("rivers")
        if rivers_geojson:
            folium.GeoJson(
                rivers_geojson,
                name="River Drainage Network",
                style_function=lambda x: {
                    "color": "#0284c7",
                    "weight": 2.5,
                    "opacity": 0.85,
                },
            ).add_to(m)

    # 6. Add Assessed Villages with Dynamic Mode Styling & Highlighted Polygon
    if show_villages:
        villages_geojson = load_geojson_layer("villages")
        if villages_geojson:
            req_name = str(selected_village).strip().casefold()
            target_name = VILLAGE_ALIASES.get(req_name, req_name).casefold()
            mode_upper = (analysis_mode or "DEFAULT").upper()

        def village_styler(feat):
            props = feat.get("properties", {}) or {}
            v_name = str(props.get("village", props.get("name", ""))).strip().casefold()
            subdist = str(props.get("subdistric", "")).strip().casefold()
            is_active = (v_name == req_name or v_name == target_name or req_name in v_name or req_name in subdist)
            
            # Prominent Selected Village Highlight
            if is_active:
                return {
                    "fillColor": "#06b6d4",
                    "color": "#0891b2",
                    "weight": 3.8,
                    "fillOpacity": 0.65,
                }

            # Mode-Specific Choropleths for Surrounding Villages
            if mode_upper == "VULNERABILITY":
                vuln = float(props.get("vulnerability_score", 0) or 0)
                if vuln >= 50.0:
                    return {"fillColor": "#ef4444", "color": "#991b1b", "weight": 1.0, "fillOpacity": 0.55}
                elif vuln >= 30.0:
                    return {"fillColor": "#f59e0b", "color": "#b45309", "weight": 0.8, "fillOpacity": 0.40}
                else:
                    return {"fillColor": "#10b981", "color": "#047857", "weight": 0.6, "fillOpacity": 0.25}

            elif mode_upper == "WELFARE_PRIORITY":
                prio = str(props.get("welfare_priority", "Moderate")).lower()
                if prio == "high":
                    return {"fillColor": "#ef4444", "color": "#991b1b", "weight": 1.0, "fillOpacity": 0.55}
                elif prio == "moderate":
                    return {"fillColor": "#f59e0b", "color": "#b45309", "weight": 0.8, "fillOpacity": 0.40}
                else:
                    return {"fillColor": "#10b981", "color": "#047857", "weight": 0.6, "fillOpacity": 0.25}

            elif mode_upper == "SERVICE_GAP":
                sg = float(props.get("service_gap_score", 0) or 0)
                if sg >= 60.0:
                    return {"fillColor": "#7c3aed", "color": "#5b21b6", "weight": 1.0, "fillOpacity": 0.55}
                elif sg >= 40.0:
                    return {"fillColor": "#0284c7", "color": "#0369a1", "weight": 0.8, "fillOpacity": 0.40}
                else:
                    return {"fillColor": "#0d9488", "color": "#0f766e", "weight": 0.6, "fillOpacity": 0.25}

            elif mode_upper == "FLOOD_EXPOSURE":
                fl = float(props.get("flood_exposure_pct", 0) or 0)
                if fl >= 5.0:
                    return {"fillColor": "#dc2626", "color": "#991b1b", "weight": 1.2, "fillOpacity": 0.60}
                elif fl > 0.0:
                    return {"fillColor": "#f97316", "color": "#c2410c", "weight": 0.8, "fillOpacity": 0.40}
                else:
                    return {"fillColor": "#94a3b8", "color": "#64748b", "weight": 0.5, "fillOpacity": 0.15}

            elif mode_upper == "FACILITIES":
                return {"fillColor": "#94a3b8", "color": "#64748b", "weight": 0.5, "fillOpacity": 0.15}

            else:
                # Default Overview Mode (Rank based)
                rank = props.get("priority_rank", 999)
                if rank <= 10:
                    return {"fillColor": "#dc2626", "color": "#991b1b", "weight": 1.0, "fillOpacity": 0.45}
                elif rank <= 30:
                    return {"fillColor": "#f59e0b", "color": "#b45309", "weight": 0.8, "fillOpacity": 0.30}
                else:
                    return {"fillColor": "#10b981", "color": "#047857", "weight": 0.5, "fillOpacity": 0.20}

        folium.GeoJson(
            villages_geojson,
            name="Village Boundaries",
            style_function=village_styler,
            highlight_function=lambda x: {
                "weight": 2.5,
                "color": "#ffffff",
                "fillOpacity": 0.80,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["village", "district", "welfare_priority", "vulnerability_score", "flood_exposure_pct", "service_gap_score"],
                aliases=["Village:", "District:", "Welfare Priority:", "Vulnerability Score:", "Flood Exposure (%):", "Service Gap Score:"],
                localize=True,
                sticky=True,
            ),
            popup=folium.GeoJsonPopup(
                fields=["village", "district", "welfare_priority", "vulnerability_score", "flood_exposure_pct", "hospital_dist_km", "service_gap_score"],
                aliases=["Village", "District", "Priority Level", "Vulnerability Score", "Flood Exposure (%)", "Hospital Dist (km)", "Service Deficit"],
                localize=True,
            ),
        ).add_to(m)

    # 7. Add Visible Centroid Label Badge for Selected Village
    if centroid and len(centroid) == 2:
        badge_html = textwrap.dedent(f"""
<div style="
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: #ffffff;
    color: #0891b2;
    border: 2px solid #06b6d4;
    border-radius: 16px;
    padding: 3px 10px;
    font-family: 'Plus Jakarta Sans', -apple-system, sans-serif;
    font-size: 11px;
    font-weight: 700;
    box-shadow: 0 2px 6px rgba(0,0,0,0.18);
    white-space: nowrap;
    transform: translate(-50%, -50%);
    pointer-events: none;
">
    <span style="font-size:12px;">📍</span> {selected_village.title()}
</div>
""").strip()
        folium.Marker(
            location=centroid,
            icon=folium.DivIcon(html=badge_html, icon_size=(150, 36)),
            tooltip=f"Selected Village: {selected_village}",
        ).add_to(m)

    # 7b. Add Distinct User Location Marker (when user coordinates are provided)
    if show_user_loc and user_coords:
        u_pt = _to_lat_lon(user_coords)
        if u_pt:
            u_badge_html = textwrap.dedent("""
<div style="
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: #1e293b;
    color: #38bdf8;
    border: 2px solid #38bdf8;
    border-radius: 16px;
    padding: 3px 10px;
    font-family: 'Plus Jakarta Sans', -apple-system, sans-serif;
    font-size: 11px;
    font-weight: 700;
    box-shadow: 0 2px 6px rgba(0,0,0,0.25);
    white-space: nowrap;
    transform: translate(-50%, -50%);
">
    <span style="font-size:12px;">🔵</span> Your Location
</div>
""").strip()
            folium.Marker(
                location=[u_pt[0], u_pt[1]],
                icon=folium.DivIcon(html=u_badge_html, icon_size=(150, 36)),
                tooltip="Your Shared Location",
            ).add_to(m)

    # 8. Add Healthcare Facilities Layer
    if show_hospitals:
        # Load the 15 primary emergency healthcare facilities
        hospitals_geojson = load_geojson_layer("facilities") or load_geojson_layer("hospitals")
        if hospitals_geojson:
            fg_hospitals = folium.FeatureGroup(name="Healthcare Facilities")
            for f in hospitals_geojson.get("features", []):
                geom = f.get("geometry", {})
                if geom.get("type") == "Point":
                    coords = geom.get("coordinates", [])
                    p = f.get("properties", {})
                    h_name = p.get("facility_name", p.get("name", "Healthcare Unit"))
                    f_type = p.get("facility_type", "Healthcare")
                    
                    # Only plot health facilities
                    if "health" in f_type.lower() or "hospital" in h_name.lower():
                        folium.CircleMarker(
                            location=[coords[1], coords[0]],
                            radius=6 if analysis_mode == "FACILITIES" else 5,
                            color="#dc2626",
                            fill=True,
                            fillColor="#fee2e2",
                            fillOpacity=0.95,
                            weight=1.5,
                            tooltip=f"🏥 Healthcare: {h_name}",
                            popup=f"<b>{h_name}</b><br>Type: Healthcare Facility",
                        ).add_to(fg_hospitals)
            fg_hospitals.add_to(m)

    # 9. Add Potential / Dedicated Evacuation Facilities Layer (if any non-healthcare facilities exist)
    if show_facilities or show_shelters:
        facilities_geojson = load_geojson_layer("facilities")
        if facilities_geojson:
            fg_evac = folium.FeatureGroup(name="Potential Evacuation Facilities")
            evac_count = 0
            for f in facilities_geojson.get("features", []):
                geom = f.get("geometry", {})
                if geom.get("type") == "Point":
                    coords = geom.get("coordinates", [])
                    p = f.get("properties", {})
                    fac_name = p.get("facility_name", "Emergency Facility")
                    fac_type = p.get("facility_type", "Facility")
                    
                    if not ("health" in fac_type.lower() or "hospital" in fac_name.lower()):
                        evac_count += 1
                        folium.CircleMarker(
                            location=[coords[1], coords[0]],
                            radius=5 if analysis_mode == "FACILITIES" else 4,
                            color="#7c3aed",
                            fill=True,
                            fillColor="#ede9fe",
                            fillOpacity=0.90,
                            weight=1.5,
                            tooltip=f"🏫 Evacuation Facility: {fac_name}",
                            popup=f"<b>{fac_name}</b><br>Type: {fac_type}<br>Status: Potential Community Node",
                        ).add_to(fg_evac)
            if evac_count > 0:
                fg_evac.add_to(m)

    # 10. Destination Facility Beacon (if destination coordinates provided or extracted from route)
    dest_pt = None
    if destination_coords:
        dest_pt = _to_lat_lon(destination_coords)

    # 11. Add Active Calculated Route (Flood-Aware Lower-Risk Route) & Dynamic Fit Bounds
    route_points: List[Tuple[float, float]] = []

    if show_routes and active_route:
        route_geojson = active_route.get("route_geojson")
        route_coords = active_route.get("route_coordinates")
        route_dist = active_route.get("route_distance_km", active_route.get("distance_km", "—"))
        route_risk = active_route.get("route_risk", active_route.get("risk", "MODERATE"))
        route_time = active_route.get("estimated_time_minutes", active_route.get("estimated_time_min", "—"))
        flood_exp = active_route.get("flood_exposure_km", active_route.get("flood_exposure_distance_km", "0.0"))
        river_exp = active_route.get("river_exposure_km", active_route.get("river_exposure_distance_km", "0.0"))
        tooltip_text = (
            f"Recommended Lower-Risk Route | Distance: {route_dist} km | "
            f"ETA: {route_time} min | Risk: {str(route_risk).upper()} | "
            f"Flood Exposure: {flood_exp} km | River Exposure: {river_exp} km"
        )

        # Parse GeoJSON route geometry or coordinates
        if isinstance(route_geojson, dict):
            try:
                folium.GeoJson(
                    route_geojson,
                    name="Recommended Lower-Risk Route",
                    style_function=lambda x: {
                        "color": "#0284c7",
                        "weight": 5.5,
                        "opacity": 0.95,
                    },
                    tooltip=tooltip_text,
                ).add_to(m)

                # Extract coordinates for bounding box
                geom = route_geojson.get("geometry", route_geojson)
                raw_c = geom.get("coordinates", [])
                
                def walk_route(c):
                    if isinstance(c, (list, tuple)):
                        if len(c) == 2 and isinstance(c[0], (int, float)) and isinstance(c[1], (int, float)):
                            pt = _to_lat_lon((c[1], c[0]))
                            if pt:
                                route_points.append(pt)
                        else:
                            for sub in c:
                                walk_route(sub)

                walk_route(raw_c)
            except Exception:
                pass

        elif route_coords:
            try:
                converted_coords = []
                for p in route_coords:
                    pt = _to_lat_lon((p[1], p[0]))
                    if pt:
                        converted_coords.append(pt)
                        route_points.append(pt)
                
                if converted_coords:
                    folium.PolyLine(
                        locations=converted_coords,
                        name="Recommended Lower-Risk Route",
                        color="#0284c7",
                        weight=5.5,
                        opacity=0.95,
                        tooltip=tooltip_text,
                    ).add_to(m)
            except Exception:
                pass

        # Destination Beacon at the end of the route
        if route_points:
            dest_pt = route_points[-1]

    # Render Destination Beacon if found
    if dest_pt:
        dest_badge_html = textwrap.dedent("""
<div style="
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 26px;
    height: 26px;
    border-radius: 50%;
    background: #10b981;
    color: #ffffff;
    border: 2px solid #ffffff;
    box-shadow: 0 0 10px rgba(16, 185, 129, 0.9);
    font-size: 13px;
    transform: translate(-50%, -50%);
">
    🎯
</div>
""").strip()
        folium.Marker(
            location=[dest_pt[0], dest_pt[1]],
            icon=folium.DivIcon(html=dest_badge_html, icon_size=(32, 32)),
            tooltip="Destination Emergency Facility",
        ).add_to(m)

    # 12. Intelligent Dynamic Zoom & Fit Bounds
    if route_points:
        # Fit bounds to encompass entire route + village centroid + destination
        all_lats = [p[0] for p in route_points] + [centroid[0]]
        all_lons = [p[1] for p in route_points] + [centroid[1]]
        if dest_pt:
            all_lats.append(dest_pt[0])
            all_lons.append(dest_pt[1])

        min_lat, max_lat = min(all_lats), max(all_lats)
        min_lon, max_lon = min(all_lons), max(all_lons)
        
        # Add slight margin
        pad = 0.005
        bbox = [[min_lat - pad, min_lon - pad], [max_lat + pad, max_lon + pad]]
        m.fit_bounds(bbox, padding=(30, 30))

    elif bounds and len(bounds) == 2:
        # Fit bounds to the selected village polygon
        min_p, max_p = bounds[0], bounds[1]
        pad = 0.008
        bbox = [[min_p[0] - pad, min_p[1] - pad], [max_p[0] + pad, max_p[1] + pad]]
        m.fit_bounds(bbox, padding=(20, 20))

    return m


def render_gis_map(
    selected_village: str,
    district: Optional[str] = None,
    user_coords: Optional[Tuple[float, float]] = None,
    basemap_style: str = "OpenStreetMap",
    show_study_area: bool = True,
    show_villages: bool = True,
    show_flood: bool = True,
    show_rivers: bool = True,
    show_roads: bool = False,
    show_hospitals: bool = True,
    show_facilities: bool = True,
    show_shelters: bool = True,
    show_routes: bool = True,
    show_user_loc: bool = True,
    active_route: Optional[Dict[str, Any]] = None,
    destination_coords: Optional[Tuple[float, float]] = None,
    height: int = 580,
    analysis_mode: str = "DEFAULT",
    key: str = "gis_decision_map",
):
    """Streamlit wrapper for rendering the GIS Decision map."""
    m = build_folium_gis_map(
        selected_village=selected_village,
        district=district,
        user_coords=user_coords,
        basemap_style=basemap_style,
        show_study_area=show_study_area,
        show_villages=show_villages,
        show_flood=show_flood,
        show_rivers=show_rivers,
        show_roads=show_roads,
        show_hospitals=show_hospitals,
        show_facilities=show_facilities,
        show_shelters=show_shelters,
        show_routes=show_routes,
        show_user_loc=show_user_loc,
        active_route=active_route,
        destination_coords=destination_coords,
        analysis_mode=analysis_mode,
    )

    if st_folium is not None:
        return st_folium(
            m,
            width=None,
            height=height,
            returned_objects=["last_active_drawing"],
            key=key,
        )
    else:
        st.warning("`streamlit-folium` package is not available in the current environment.")
        return None
