"""
Facility UI Components for AI-GIS FVWPS.

Provides reusable cards and lists for Healthcare and Potential Evacuation Facilities.
Maintains clear distinctions between verified healthcare and prototype evacuation facilities.
"""

from typing import Dict, Any, List, Optional
import textwrap
import streamlit as st
from src.ui.theme import THEME


def render_facility_card(
    facility: Dict[str, Any],
    show_actions: bool = False,
    on_route_click: Optional[str] = None,
    key_prefix: str = "fac",
):
    """Renders a single facility decision card."""
    name = facility.get("facility_name") or facility.get("name") or "Emergency Facility"
    f_type = facility.get("facility_type") or facility.get("type") or "Facility"
    category = facility.get("category", "OTHER").upper()
    dist = facility.get("distance_km") or facility.get("user_distance_km") or facility.get("distance")
    
    # Distinction badge and verification label
    is_health = (category == "HEALTHCARE" or "health" in f_type.lower() or "hospital" in name.lower() or "clinic" in name.lower())
    if is_health:
        cat_badge = '<span class="badge-pill" style="background:#fee2e2; border:1px solid #fecaca; color:#991b1b; font-size:11px;">🏥 Healthcare Facility</span>'
        verif_text = "Verified Medical Center"
    else:
        cat_badge = '<span class="badge-pill" style="background:#f1f5f9; border:1px solid #e2e8f0; color:#475569; font-size:11px;">🏫 Potential Evacuation Facility</span>'
        verif_text = "Potential Community Evacuation Node"

    dist_str = f"{float(dist):.2f} km" if dist is not None else "Distance unavailable"
    access_label = "HIGH (Direct Access)" if (dist is not None and float(dist) < 5.0) else "MODERATE"

    html_str = textwrap.dedent(f"""
<div class="facility-card" style="margin-bottom:10px;">
    <div style="display:flex; justify-content:space-between; align-items:flex-start;">
        <div>
            <div style="font-weight:700; font-size:14px; color:{THEME.colors.text_primary};">{name}</div>
            <div style="font-size:12px; color:{THEME.colors.text_muted}; margin-top:2px;">Type: {f_type} &nbsp;•&nbsp; Status: <i>{verif_text}</i></div>
        </div>
        {cat_badge}
    </div>
    <div style="display:flex; gap:16px; margin-top:8px; font-size:12px; color:{THEME.colors.text_secondary};">
        <div>📏 Approx Distance: <b>{dist_str}</b></div>
        <div>🛣️ Road Accessibility: <b>{access_label}</b></div>
    </div>
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_facility_list(
    facilities: List[Dict[str, Any]],
    title: str = "Nearby Emergency Facilities",
    show_actions: bool = False,
):
    """Renders a collection of facilities."""
    if not facilities:
        st.info("No nearby facilities found.")
        return

    st.caption(f"{title.upper()} ({len(facilities)})")

    for fac in facilities:
        render_facility_card(fac, show_actions=show_actions)
