"""
Route Visualization Components for AI-GIS FVWPS.

Displays calculated flood-aware lower-risk routes, alternative facilities,
travel times, flood exposures, and essential safety disclaimers.
"""

from typing import Dict, Any, List, Optional
import textwrap
import streamlit as st
from src.ui.theme import THEME


def render_route_card(
    route: Dict[str, Any],
    destination_name: str = "Emergency Facility",
    origin_name: Optional[str] = None,
):
    """
    Renders the primary calculated Flood-Aware Lower-Risk Route card.
    Note: NEVER labelled 'Safe Route'.
    """
    dist = route.get("route_distance_km") or route.get("distance_km")
    eta = route.get("estimated_time_minutes") or route.get("estimated_time_min")
    risk = str(route.get("route_risk") or route.get("risk") or "MODERATE").upper()
    flood_exp = route.get("flood_exposure_km")
    river_exp = route.get("river_exposure_km")
    
    risk_style = THEME.get_status_styles(risk)

    dist_str = f"{float(dist):.2f} km" if dist is not None else "—"
    eta_str = f"{float(eta):.1f} min" if eta is not None else "—"
    flood_str = f"{float(flood_exp):.2f} km" if flood_exp is not None else "0.00 km"
    river_str = f"{float(river_exp):.2f} km" if river_exp is not None else "0.00 km"

    # Risk explanation text
    if risk == "LOW":
        risk_exp = "Low calculated exposure across the available route."
    elif risk == "MODERATE":
        risk_exp = "Moderate exposure detected along portions of the available route."
    elif risk == "HIGH":
        risk_exp = "High exposure detected along portions of the available route."
    elif risk == "BLOCKED":
        risk_exp = "No connected road route available."
    else:
        risk_exp = "Route risk assessed via spatial multi-layer graph engine."

    origin_html = f'<div style="font-size:12px; color:{THEME.colors.text_muted}; margin-bottom:2px;">Origin: <b>{origin_name}</b></div>' if origin_name else ""

    html_str = textwrap.dedent(f"""
<div class="civic-card" style="border-left: 5px solid {THEME.colors.primary_blue}; margin-bottom:14px;">
    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:10px;">
        <div>
            <div style="font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:{THEME.colors.primary_blue};">
                🛣️ Flood-Aware Lower-Risk Route Recommendation
            </div>
            <div style="font-size:18px; font-weight:800; color:{THEME.colors.text_primary}; margin-top:2px;">
                Destination: {destination_name}
            </div>
            {origin_html}
        </div>
        <span class="badge-pill" style="background:{risk_style['bg']}; border:1px solid {risk_style['border']}; color:{risk_style['text']}; font-size:12px; font-weight:700;">
            {risk_style['icon']} GIS Risk: {risk}
        </span>
    </div>

    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap:10px; margin-bottom:12px;">
        <div class="kpi-container" style="min-height:70px; padding:8px 12px;">
            <div class="kpi-label">Route Distance</div>
            <div class="kpi-value" style="font-size:19px;">{dist_str}</div>
        </div>
        <div class="kpi-container" style="min-height:70px; padding:8px 12px;">
            <div class="kpi-label">Est. Travel Time</div>
            <div class="kpi-value" style="font-size:19px;">{eta_str}</div>
        </div>
        <div class="kpi-container" style="min-height:70px; padding:8px 12px;">
            <div class="kpi-label">Flood Exposure</div>
            <div class="kpi-value" style="font-size:19px; color:{'#dc2626' if float(flood_exp or 0) > 0 else '#0f172a'};">{flood_str}</div>
        </div>
        <div class="kpi-container" style="min-height:70px; padding:8px 12px;">
            <div class="kpi-label">River Exposure</div>
            <div class="kpi-value" style="font-size:19px;">{river_str}</div>
        </div>
    </div>

    <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; padding:8px 12px; font-size:12px; color:#334155; margin-bottom:10px;">
        <b>ℹ️ Assessment Summary:</b> {risk_exp}
    </div>

    <div class="disclaimer-strip" style="font-size:11px;">
        ⚠️ <b>GIS Decision-Support Output:</b> This route minimizes hazard exposure using project GIS flood layers. It is <b>NOT an official safety clearance</b>. Always adhere to local administration, NDRF, and police advisories.
    </div>
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_alternative_routes(alternatives: List[Dict[str, Any]], on_select_key: str = "alt_route_sel"):
    """Renders alternative accessible facilities with lower-risk routes."""
    if not alternatives:
        st.info("No additional routable alternative facilities found in the network.")
        return

    st.caption(f"🧭 ALTERNATIVE AVAILABLE FACILITIES ({len(alternatives)})")

    cols = st.columns(min(len(alternatives), 3))
    for idx, alt in enumerate(alternatives):
        with cols[idx % len(cols)]:
            name = alt.get("facility_name") or alt.get("name") or "Alternative Facility"
            dist = alt.get("route_distance_km") or alt.get("distance_km")
            eta = alt.get("estimated_time_minutes") or alt.get("estimated_time_min")
            risk = str(alt.get("route_risk") or alt.get("risk") or "MODERATE").upper()
            flood_exp = alt.get("flood_exposure_km", 0.0)
            r_style = THEME.get_status_styles(risk)

            html_str = textwrap.dedent(f"""
<div class="facility-card" style="border-top:3px solid {r_style['solid']}; margin-bottom:10px;">
    <div style="font-weight:700; font-size:13px; color:{THEME.colors.text_primary};">{name}</div>
    <div style="font-size:12px; color:{THEME.colors.text_muted}; margin:4px 0 6px 0;">
        Distance: <b>{float(dist):.2f} km</b> &nbsp;•&nbsp; ETA: <b>{float(eta):.1f} min</b>
    </div>
    <div style="font-size:11px; color:#64748b; margin-bottom:8px;">
        Flood Exp: <b>{float(flood_exp):.2f} km</b>
    </div>
    <span class="badge-pill" style="background:{r_style['bg']}; color:{r_style['text']}; border:1px solid {r_style['border']}; font-size:10px;">
        GIS Risk: {risk}
    </span>
</div>
""").strip()

            st.markdown(html_str, unsafe_allow_html=True)


def render_admin_route_diagnostics(route: Dict[str, Any]):
    """Renders technical route diagnostics specifically for Administrator Mode."""
    html_str = textwrap.dedent(f"""
<div class="civic-card" style="margin-top:12px; padding:14px; background:#f8fafc;">
    <div style="font-size:13px; font-weight:700; color:{THEME.colors.text_primary}; margin-bottom:8px;">
        ⚙️ Technical Route Diagnostics (Dijkstra Risk-Penalized Graph)
    </div>
    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap:10px; font-size:12px;">
        <div>• Start Road Snapping: <b>{route.get('start_connection_km', 0.0):.3f} km</b></div>
        <div>• Destination Snapping: <b>{route.get('destination_connection_km', 0.0):.3f} km</b></div>
        <div>• Risk-Adjusted Cost: <b>{route.get('risk_adjusted_cost', 0.0):.3f}</b></div>
        <div>• Route Coordinates Count: <b>{route.get('route_points', len(route.get('route_coordinates', [])))} nodes</b></div>
        <div>• Flood High-Risk Segments: <b>{route.get('flood_high_segments', 0)}</b></div>
        <div>• Flood Moderate Segments: <b>{route.get('flood_moderate_segments', 0)}</b></div>
        <div>• River High-Risk Segments: <b>{route.get('river_high_segments', 0)}</b></div>
        <div>• River Moderate Segments: <b>{route.get('river_moderate_segments', 0)}</b></div>
    </div>
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_route_disclaimer():
    """Renders standard route disclaimer."""
    html_str = textwrap.dedent("""
<div class="disclaimer-strip">
    <b>Important Route Disclaimer:</b> Calculated paths represent <i>Flood-Aware Lower-Risk Routes</i> using spatial penalty optimization across road and flood hazard networks. No absolute guarantee of passability is implied.
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)


def render_routing_configuration_card():
    """
    Renders the Routing Engine & Token Configuration Diagnostic card.
    Guaranteed NEVER to expose or print actual tokens.
    """
    from src.routing_config import get_routing_provider_info
    info = get_routing_provider_info()
    
    status_bg = "#dcfce7" if info["token_configured"] else "#fef9c3"
    status_border = "#86efac" if info["token_configured"] else "#fde047"
    status_text = "#15803d" if info["token_configured"] else "#a16207"

    html_str = textwrap.dedent(f"""
<div class="civic-card" style="margin-top:10px; margin-bottom:14px; padding:14px; background:#ffffff; border:1px solid #e2e8f0;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <div style="font-size:13px; font-weight:700; color:{THEME.colors.text_primary};">
            📡 Routing Service & API Configuration Status
        </div>
        <span class="badge-pill" style="background:{status_bg}; border:1px solid {status_border}; color:{status_text}; font-size:11px; font-weight:700;">
            Token: {info['token_status']}
        </span>
    </div>
    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:8px; font-size:12px; color:#475569;">
        <div>• <b>Primary Engine:</b> {info['primary_engine']}</div>
        <div>• <b>External Gateway:</b> {info['external_provider']}</div>
        <div>• <b>Operational Status:</b> {info['operational_status']}</div>
        <div>• <b>Data Source:</b> {info['source_of_truth']}</div>
    </div>
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)
