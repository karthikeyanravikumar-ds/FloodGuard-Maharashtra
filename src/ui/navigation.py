"""
Navigation Architecture and Menu Management for AI-GIS FVWPS.
Provides fully translated, multilingual navigation across Citizen and Administrator experiences.
"""

from typing import Tuple, List, Dict
import textwrap
import streamlit as st
from src.ui.state import AppState
from src.ui.i18n import t, get_current_language


CITIZEN_PAGES = [
    ("HOME", "nav_home", "🏠 Home"),
    ("MY AREA", "nav_my_area", "📍 My Area Risk"),
    ("FLOOD MAP", "nav_flood_map", "🗺️ Flood Map"),
    ("WEATHER", "nav_weather", "🌦️ Live Weather"),
    ("EMERGENCY", "nav_emergency", "🚨 Emergency"),
    ("FACILITIES", "nav_facilities", "🏥 Facilities"),
    ("EVACUATION ROUTE", "nav_route", "🛣️ Evacuation Route"),
]

ADMIN_SECTIONS: Dict[str, List[Tuple[str, str]]] = {
    "OVERVIEW": [("sub_regional_overview", "Regional Overview"), ("sub_executive_command", "Executive Command")],
    "TACTICAL DIRECTIVES": [("sub_immediate_actions", "Immediate Actions"), ("sub_service_gap_directives", "Service Gap Directives")],
    "GIS INTELLIGENCE": [("sub_geospatial_command_map", "Geospatial Command Map"), ("sub_multi_layer_gis", "Multi-Layer GIS"), ("sub_flood_exposure", "Flood Exposure")],
    "VULNERABILITY": [("sub_vulnerability_index", "Vulnerability Index"), ("sub_factor_decomposition", "Factor Decomposition")],
    "WELFARE PRIORITY": [("sub_welfare_prioritization", "Welfare Prioritization"), ("sub_resource_allocation", "Resource Allocation")],
    "SERVICE GAPS": [("sub_infrastructure_deficits", "Infrastructure Deficits"), ("sub_access_shortfalls", "Access Shortfalls")],
    "FACILITIES": [("sub_healthcare_directory", "Healthcare Directory"), ("sub_emergency_capacity", "Emergency Capacity")],
    "EMERGENCY OPERATIONS": [("sub_operational_feeds", "Operational Feeds"), ("sub_lower_risk_route_diagnostics", "Lower-Risk Route Diagnostics")],
    "DATA & SYSTEM": [("sub_methodology_weights", "Methodology & Weights"), ("sub_gis_layer_verification", "GIS Layer Verification"), ("sub_system_audit", "System Audit")],
}

ADMIN_SECTION_KEYS = [
    ("OVERVIEW", "sec_overview", "OVERVIEW"),
    ("TACTICAL DIRECTIVES", "sec_tactical_directives", "TACTICAL DIRECTIVES"),
    ("GIS INTELLIGENCE", "sec_gis_intelligence", "GIS INTELLIGENCE"),
    ("VULNERABILITY", "sec_vulnerability", "VULNERABILITY"),
    ("WELFARE PRIORITY", "sec_welfare_priority", "WELFARE PRIORITY"),
    ("SERVICE GAPS", "sec_service_gaps", "SERVICE GAPS"),
    ("FACILITIES", "sec_facilities", "FACILITIES"),
    ("EMERGENCY OPERATIONS", "sec_emergency_operations", "EMERGENCY OPERATIONS"),
    ("DATA & SYSTEM", "sec_data_system", "DATA & SYSTEM"),
]


def render_sidebar_navigation() -> Tuple[str, str, str]:
    """
    Renders the simplified sidebar navigation including Role Switcher, Language selector, and navigation menu.
    Returns: (role, page_or_section, subpage)
    """
    # 1. Product Branding Header
    st.sidebar.markdown(
        textwrap.dedent(f"""
        <div style="padding: 4px 0 14px 0; border-bottom: 1px solid #1e293b; margin-bottom: 14px;">
            <div style="display:flex; align-items:center; gap:10px;">
                <div style="font-size:22px; line-height:1;">🛡️</div>
                <div>
                    <div style="font-size:15px; font-weight:800; color:#f8fafc; line-height:1.2; letter-spacing:-0.01em;">
                        {t('app_title')}
                    </div>
                    <div style="font-size:10px; color:#94a3b8; font-weight:500; margin-top:2px;">
                        {t('app_subtitle')}
                    </div>
                </div>
            </div>
        </div>
        """).strip(),
        unsafe_allow_html=True,
    )

    # 2. Experience / Role Switcher
    st.sidebar.markdown(f"<div style='font-size:11px; font-weight:700; text-transform:uppercase; color:#94a3b8; margin-bottom:4px;'>{t('platform_mode')}</div>", unsafe_allow_html=True)
    role_map = {
        t("citizen_mode"): "CITIZEN",
        t("administrator_mode"): "ADMINISTRATOR",
    }
    role_options = list(role_map.keys())
    curr_role = AppState.get_role()
    role_idx = 0 if curr_role == "CITIZEN" else 1

    selected_role_label = st.sidebar.radio(
        t("platform_mode"),
        role_options,
        index=role_idx,
        label_visibility="collapsed",
        key=f"nav_role_radio_{get_current_language()}",
    )
    new_role = role_map.get(selected_role_label, "ADMINISTRATOR")
    AppState.set_role(new_role)

    # 3. Language Selector
    st.sidebar.markdown(f"<div style='font-size:11px; font-weight:700; text-transform:uppercase; color:#94a3b8; margin-top:12px; margin-bottom:4px;'>{t('language')}</div>", unsafe_allow_html=True)
    curr_lang = get_current_language()
    lang_opts = ["English", "Marathi", "Hindi"]
    lang_idx = lang_opts.index(curr_lang) if curr_lang in lang_opts else 0

    sel_lang = st.sidebar.selectbox(
        t("language"),
        lang_opts,
        index=lang_idx,
        label_visibility="collapsed",
        key="ui_lang_selectbox",
    )
    if sel_lang != curr_lang:
        st.session_state["ui_lang"] = sel_lang
        st.session_state["language"] = sel_lang
        st.rerun()

    st.sidebar.markdown("<hr style='border-color: #1e293b; margin: 12px 0 14px 0;'>", unsafe_allow_html=True)

    # 4. Render Role-specific Navigation
    if new_role == "CITIZEN":
        st.sidebar.markdown(f"<div style='font-size:11px; font-weight:700; text-transform:uppercase; color:#94a3b8; margin-bottom:6px;'>{t('nav_home')} & {t('citizen_mode')}</div>", unsafe_allow_html=True)
        
        citizen_page_keys = [k for k, _, _ in CITIZEN_PAGES]
        citizen_page_labels = [t(trans_key, default_lbl) for _, trans_key, default_lbl in CITIZEN_PAGES]
        
        curr_page = st.session_state.get("citizen_page", "HOME")
        page_idx = citizen_page_keys.index(curr_page) if curr_page in citizen_page_keys else 0

        selected_label = st.sidebar.radio(
            "Citizen Navigation Menu",
            citizen_page_labels,
            index=page_idx,
            label_visibility="collapsed",
            key=f"citizen_nav_radio_{get_current_language()}",
        )
        if selected_label in citizen_page_labels:
            selected_page = citizen_page_keys[citizen_page_labels.index(selected_label)]
            st.session_state["citizen_page"] = selected_page
        else:
            selected_page = "HOME"
        return new_role, selected_page, ""

    else:
        st.sidebar.markdown(f"<div style='font-size:11px; font-weight:700; text-transform:uppercase; color:#94a3b8; margin-bottom:6px;'>{t('admin_menu')}</div>", unsafe_allow_html=True)
        
        sec_keys = [k for k, _, _ in ADMIN_SECTION_KEYS]
        sec_labels = [t(trans_key, default_lbl) for _, trans_key, default_lbl in ADMIN_SECTION_KEYS]
        
        curr_section = st.session_state.get("admin_section", "OVERVIEW")
        sec_idx = sec_keys.index(curr_section) if curr_section in sec_keys else 0

        selected_sec_label = st.sidebar.selectbox(
            t("admin_menu"),
            sec_labels,
            index=sec_idx,
            label_visibility="collapsed",
            key=f"admin_sec_select_{get_current_language()}",
        )
        if selected_sec_label in sec_labels:
            selected_section = sec_keys[sec_labels.index(selected_sec_label)]
        else:
            selected_section = "OVERVIEW"
        st.session_state["admin_section"] = selected_section

        subpage_pairs = ADMIN_SECTIONS.get(selected_section, [("sub_regional_overview", "Regional Overview")])
        subpage_keys = [orig_lbl for _, orig_lbl in subpage_pairs]
        subpage_labels = [t(sub_key, orig_lbl) for sub_key, orig_lbl in subpage_pairs]
        
        curr_subpage = st.session_state.get("admin_subpage", subpage_keys[0])
        sub_idx = subpage_keys.index(curr_subpage) if curr_subpage in subpage_keys else 0

        selected_sub_label = st.sidebar.radio(
            "Subpage",
            subpage_labels,
            index=sub_idx,
            key=f"admin_subpage_radio_{get_current_language()}",
        )
        if selected_sub_label in subpage_labels:
            selected_subpage = subpage_keys[subpage_labels.index(selected_sub_label)]
        else:
            selected_subpage = subpage_keys[0]
            
        st.session_state["admin_subpage"] = selected_subpage
        return new_role, selected_section, selected_subpage
