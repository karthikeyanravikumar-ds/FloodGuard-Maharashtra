"""
Global Application Shell and Layout for AI-GIS FVWPS.
Provides fully translated, multilingual application shell and sidebar components.
"""

from typing import Tuple
import textwrap
import streamlit as st
import pandas as pd
from src.ui.theme import inject_custom_css
from src.ui.navigation import render_sidebar_navigation
from src.ui.components.filters import render_location_selector, render_current_area_card
from src.ui.state import AppState
from src.ui.gis_service import get_village_centroid_and_bounds
from src.ui.i18n import t


def render_app_shell(df: pd.DataFrame) -> Tuple[str, str, str, str, str, str]:
    """
    Renders the global application shell, CSS styles, and sidebar filters.
    Returns: (role, page, subpage, selected_district, selected_priority, selected_village)
    """
    # 1. Inject design system stylesheet
    inject_custom_css()

    # 2. Render sidebar navigation & role switcher
    role, page, subpage = render_sidebar_navigation()

    # 3. Sidebar Location & Scope Filters
    st.sidebar.markdown("<hr style='border-color: #1e293b; margin: 12px 0 14px 0;'>", unsafe_allow_html=True)
    st.sidebar.markdown(f"<div style='font-size:11px; font-weight:700; text-transform:uppercase; color:#94a3b8; margin-bottom:6px;'>{t('scope_and_location')}</div>", unsafe_allow_html=True)

    selected_district, selected_priority, selected_village = render_location_selector(
        df,
        default_district=AppState.get_district(),
        default_priority=st.session_state.get("selected_priority", "All Priorities"),
        key_prefix="sidebar_loc",
    )

    # Compute actual village centroid coordinates
    v_centroid, _, _ = get_village_centroid_and_bounds(selected_village, selected_district)
    AppState.set_district(selected_district)
    AppState.set_village(selected_village, lat=v_centroid[0], lon=v_centroid[1])
    st.session_state["selected_priority"] = selected_priority

    # 4. Resolve Active Record for Persistent Sidebar Current Area Card
    v_matches = df[df["village"].astype(str).str.casefold() == str(selected_village).casefold()]
    if selected_district != "All Districts":
        d_matches = v_matches[v_matches["district"].astype(str).str.casefold() == selected_district.casefold()]
        if not d_matches.empty:
            v_matches = d_matches

    if not v_matches.empty:
        rec = v_matches.iloc[0]
        actual_district = str(rec.get("district", selected_district))
        actual_priority = str(rec.get("welfare_priority", "Moderate"))
    else:
        actual_district = selected_district if selected_district != "All Districts" else "Maharashtra"
        actual_priority = "Moderate"

    # Render Persistent Current Area Card
    render_current_area_card(
        village=selected_village,
        district=actual_district,
        priority_level=actual_priority,
        status_label="GIS Active",
    )

    # 5. Restrained Sidebar System Status
    st.sidebar.markdown(
        textwrap.dedent(f"""
        <div style="margin-top: 24px; padding-top: 12px; border-top: 1px solid #1e293b; font-size: 10px; color: #64748b;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span>{t('system_status')}</span>
                <span style="color:#10b981; font-weight:600;">{t('status_online')}</span>
            </div>
            <div style="margin-top:2px;">{t('surveyed_villages_count')}</div>
        </div>
        """).strip(),
        unsafe_allow_html=True,
    )

    return role, page, subpage, selected_district, selected_priority, selected_village
