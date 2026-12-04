"""
Filter and Selector Components for AI-GIS FVWPS.
Provides fully translated, multilingual filters and location selectors.
"""

from typing import Tuple, List, Optional
import textwrap
import streamlit as st
import pandas as pd
from src.ui.i18n import t, get_current_language


def render_location_selector(
    df: pd.DataFrame,
    default_district: str = "All Districts",
    default_priority: str = "All Priorities",
    key_prefix: str = "main",
) -> Tuple[str, str, str]:
    """
    Renders cascading District -> Welfare Priority -> Village selector widgets.
    Uses contextual 'Village — District' format.
    Returns (selected_district, selected_priority, selected_village).
    """
    if df.empty:
        return "All Districts", "All Priorities", ""

    # District options (Strict study districts: Bhandara, Chandrapur, Gadchiroli)
    raw_districts = sorted([d for d in df["district"].dropna().astype(str).unique() if d.strip()])
    available_districts = ["All Districts"] + raw_districts
    district_labels = [t("all_districts")] + raw_districts
    
    curr_dist = st.session_state.get(f"{key_prefix}_district", default_district)
    if curr_dist not in available_districts:
        curr_dist = "All Districts"

    dist_idx = available_districts.index(curr_dist)
    selected_dist_label = st.selectbox(
        t("select_district"),
        district_labels,
        index=dist_idx,
        key=f"{key_prefix}_district_{get_current_language()}",
    )
    selected_district = available_districts[district_labels.index(selected_dist_label)]
    st.session_state[f"{key_prefix}_district"] = selected_district

    # Priority options
    raw_priorities = ["All Priorities", "High", "Moderate", "Low"]
    priority_labels = [
        t("all_priorities"),
        t("priority_high", "High"),
        t("priority_moderate", "Moderate"),
        t("priority_low", "Low"),
    ]
    curr_priority = st.session_state.get(f"{key_prefix}_priority", default_priority)
    if curr_priority not in raw_priorities:
        curr_priority = "All Priorities"

    prio_idx = raw_priorities.index(curr_priority)
    selected_prio_label = st.selectbox(
        t("select_priority"),
        priority_labels,
        index=prio_idx,
        key=f"{key_prefix}_priority_{get_current_language()}",
    )
    selected_priority = raw_priorities[priority_labels.index(selected_prio_label)]
    st.session_state[f"{key_prefix}_priority"] = selected_priority

    # Filter DataFrame for village list
    view_df = df.copy()
    if selected_district != "All Districts":
        view_df = view_df[view_df["district"].str.casefold() == selected_district.casefold()]

    if selected_priority != "All Priorities":
        view_df = view_df[view_df["welfare_priority"].astype(str).str.casefold() == selected_priority.casefold()]

    if view_df.empty:
        view_df = df.copy()

    # Build contextual display labels: "Village — District"
    village_records = view_df[["village", "district"]].dropna().drop_duplicates().sort_values("village")
    display_options = [f"{row['village']} — {row['district']}" for _, row in village_records.iterrows()]
    raw_villages = [row["village"] for _, row in village_records.iterrows()]

    if not display_options:
        display_options = ["Wadsa — Gadchiroli"]
        raw_villages = ["Wadsa"]

    curr_village = st.session_state.get(f"{key_prefix}_village", "Wadsa")
    current_display_val = st.session_state.get(f"{key_prefix}_village_display")

    if current_display_val not in display_options:
        v_idx = 0
        for i, opt in enumerate(display_options):
            v_name = opt.split(" — ")[0].strip()
            if v_name.casefold() == curr_village.casefold():
                v_idx = i
                break
        st.session_state[f"{key_prefix}_village_display"] = display_options[v_idx]
    else:
        v_idx = display_options.index(current_display_val)

    selected_display = st.selectbox(
        t("select_village"),
        display_options,
        index=v_idx,
        key=f"{key_prefix}_village_display_{get_current_language()}",
    )

    # Extract actual village name
    selected_village = selected_display.split(" — ")[0].strip()
    st.session_state[f"{key_prefix}_village"] = selected_village

    return selected_district, selected_priority, selected_village


def render_current_area_card(
    village: str,
    district: str,
    priority_level: str = "Moderate",
    status_label: str = "GIS Active",
):
    """Renders the persistent, high-contrast CURRENT AREA widget in the sidebar."""
    p_trans = t(f"priority_{priority_level.lower()}", priority_level)
    stat_trans = t("status_gis_active", status_label)

    html_str = textwrap.dedent(f"""
    <div class="sidebar-current-area">
        <div class="sidebar-current-area-title">{t('current_area')}</div>
        <div class="sidebar-current-area-village">📍 {village}</div>
        <div class="sidebar-current-area-meta">{district} &nbsp;•&nbsp; <span style="color:#f59e0b; font-weight:600;">{p_trans}</span> &nbsp;•&nbsp; <span style="color:#10b981; font-weight:600;">{stat_trans}</span></div>
    </div>
    """).strip()
    st.sidebar.markdown(html_str, unsafe_allow_html=True)


def render_filter_bar(df: pd.DataFrame) -> pd.DataFrame:
    """Renders an inline horizontal filter bar for analytics tables."""
    c1, c2, c3 = st.columns([1, 1, 2])
    
    raw_districts = sorted(df["district"].dropna().unique().tolist())
    dist_opts = ["All Districts"] + raw_districts
    dist_labels = [t("all_districts")] + raw_districts

    raw_priorities = ["All Priorities", "High", "Moderate", "Low"]
    prio_labels = [
        t("all_priorities"),
        t("priority_high", "High"),
        t("priority_moderate", "Moderate"),
        t("priority_low", "Low"),
    ]

    with c1:
        sel_dist_lbl = st.selectbox(t("select_district"), dist_labels, key=f"tbl_dist_{get_current_language()}")
        sel_dist = dist_opts[dist_labels.index(sel_dist_lbl)]
    with c2:
        sel_prio_lbl = st.selectbox(t("select_priority"), prio_labels, key=f"tbl_prio_{get_current_language()}")
        sel_prio = raw_priorities[prio_labels.index(sel_prio_lbl)]
    with c3:
        search_query = st.text_input(t("select_village"), placeholder="e.g. Wadsa, Bramhapuri...", key=f"tbl_search_{get_current_language()}")

    filtered = df.copy()
    if sel_dist != "All Districts":
        filtered = filtered[filtered["district"].str.casefold() == sel_dist.casefold()]
    if sel_prio != "All Priorities":
        filtered = filtered[filtered["welfare_priority"].astype(str).str.casefold() == sel_prio.casefold()]
    if search_query.strip():
        filtered = filtered[filtered["village"].astype(str).str.contains(search_query.strip(), case=False, na=False)]

    return filtered
