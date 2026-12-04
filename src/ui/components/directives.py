"""
UI Component: Immediate Tactical Directives & Explainable AI Scorecards
AI-GIS Flood Vulnerability & Public Welfare Prioritization Platform
Ultra-clean, high-contrast, responsive visual design with comprehensive multilingual translation.
"""

import textwrap
import streamlit as st
import pandas as pd
from typing import Dict, Any, Optional

from src.ui.i18n import t, get_current_language
from src.tactical_directives_engine import (
    evaluate_facility_coverage,
    create_structured_admin_payload,
    generate_admin_tactical_directives,
)


def render_admin_priority_scorecard(payload: Dict[str, Any]):
    """
    Renders the Administrator Priority Scorecard with high-contrast, non-truncating metrics.
    """
    village = payload["village"]
    district = payload["district"]
    vuln = payload["flood_vulnerability_score"]
    flood_pct = payload["flood_exposure_pct"]
    service_gap = payload["service_gap_score"]
    welfare_score = payload["welfare_priority_score"]
    tier = str(payload["welfare_priority_tier"]).upper()
    rank = payload["priority_rank"]
    pop = payload["population_total"]
    pop_exp = payload["population_exposed"]

    tier_trans = t(f"priority_{tier.lower()}", tier)
    tier_color = "#dc2626" if tier == "HIGH" else ("#d97706" if tier in ("MODERATE", "MEDIUM") else "#059669")
    tier_bg = "#fef2f2" if tier == "HIGH" else ("#fffbeb" if tier in ("MODERATE", "MEDIUM") else "#ecfdf5")
    tier_border = "#fecaca" if tier == "HIGH" else ("#fde68a" if tier in ("MODERATE", "MEDIUM") else "#a7f3d0")

    vuln_status = t("high_vulnerability") if vuln >= 50 else (t("moderate_vulnerability") if vuln >= 30 else t("baseline_vulnerability"))
    inund_status = t("exposed_residents", count=pop_exp) if flood_pct > 0 else t("zero_inundation")

    html_str = textwrap.dedent(f"""
<div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:16px 18px; margin-bottom:14px; box-shadow:0 1px 3px rgba(0,0,0,0.04);">
    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px; border-bottom:1px solid #f1f5f9; padding-bottom:10px;">
        <div>
            <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em;">{t('admin_scorecard_title')}</div>
            <div style="font-size:20px; font-weight:800; color:#0f172a; margin-top:3px; display:flex; align-items:center; gap:6px;">
                <span>📍</span><span>{village}</span>
            </div>
            <div style="font-size:12px; color:#64748b; margin-top:2px;">{district} &nbsp;•&nbsp; {pop:,} {t('residents_label')}</div>
        </div>
        <div style="text-align:right;">
            <div style="font-size:10px; font-weight:700; color:#64748b; text-transform:uppercase;">{t('priority_rank_label')}</div>
            <div style="font-size:24px; font-weight:900; color:#0f172a; line-height:1.1;">#{rank}</div>
        </div>
    </div>
    <div style="display:grid; grid-template-columns: 1fr 1fr; gap:10px;">
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:10px 12px;">
            <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase;">{t('welfare_priority')}</div>
            <div style="font-size:20px; font-weight:800; color:#0f172a; margin-top:2px;">{welfare_score:.1f}</div>
            <div style="margin-top:3px;">
                <span style="background:{tier_bg}; color:{tier_color}; border:1px solid {tier_border}; font-size:9.5px; font-weight:800; padding:2px 7px; border-radius:10px;">
                    {tier_trans}
                </span>
            </div>
        </div>
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:10px 12px;">
            <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase;">{t('vulnerability_score')}</div>
            <div style="font-size:20px; font-weight:800; color:#0f172a; margin-top:2px;">{vuln:.1f} <span style="font-size:11px; font-weight:600; color:#64748b;">/ 100</span></div>
            <div style="font-size:11px; font-weight:600; color:{'#dc2626' if vuln >= 50 else ('#d97706' if vuln >= 30 else '#059669')}; margin-top:3px;">
                {vuln_status}
            </div>
        </div>
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:10px 12px;">
            <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase;">{t('inundation_area')}</div>
            <div style="font-size:20px; font-weight:800; color:#0f172a; margin-top:2px;">{flood_pct:.2f}%</div>
            <div style="font-size:11px; font-weight:700; color:{'#dc2626' if flood_pct > 0 else '#059669'}; margin-top:3px;">
                {inund_status}
            </div>
        </div>
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:10px 12px;">
            <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase;">{t('civil_service_deficit')}</div>
            <div style="font-size:20px; font-weight:800; color:#0f172a; margin-top:2px;">{service_gap:.1f} <span style="font-size:11px; font-weight:600; color:#64748b;">/ 100</span></div>
            <div style="font-size:11px; font-weight:600; color:#0284c7; margin-top:3px;">
                {t('infrastructure_gap_label')}
            </div>
        </div>
    </div>
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)


def render_facility_coverage_matrix(coverage: Dict[str, Any], radius_km: float):
    """
    Renders the service gap indicator grid with high-contrast, accessible visual tiles.
    """
    h_info = coverage["healthcare"]
    s_info = coverage["shelter"]
    sch_info = coverage["school"]
    hos_info = coverage["hostel"]
    w_info = coverage["water"]
    r_info = coverage["road_access"]

    def _render_tile(icon: str, title: str, status_text: str, is_ok: bool, is_warning: bool = False, subtext: str = ""):
        if is_ok:
            bg, border, text_col, badge_bg, badge_col = "#f0fdf4", "#bbf7d0", "#166534", "#dcfce7", "#15803d"
        elif is_warning:
            bg, border, text_col, badge_bg, badge_col = "#fffbeb", "#fde68a", "#92400e", "#fef3c7", "#b45309"
        else:
            bg, border, text_col, badge_bg, badge_col = "#fef2f2", "#fecaca", "#991b1b", "#fee2e2", "#b91c1c"

        sub_html = f'<div style="font-size:11px; color:#475569; margin-top:4px;">{subtext}</div>' if subtext else ""
        return textwrap.dedent(f"""
        <div style="background:{bg}; border:1px solid {border}; border-radius:8px; padding:10px 12px; display:flex; flex-direction:column; justify-content:space-between; min-height:80px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div style="font-size:12.5px; font-weight:800; color:#0f172a; display:flex; align-items:center; gap:6px;">
                    <span>{icon}</span><span>{title}</span>
                </div>
            </div>
            <div style="margin-top:6px;">
                <span style="background:{badge_bg}; color:{badge_col}; border:1px solid {border}; font-size:10px; font-weight:800; padding:2px 7px; border-radius:10px;">
                    {status_text}
                </span>
                {sub_html}
            </div>
        </div>
        """).strip()

    t_health = _render_tile(
        "🏥", t("healthcare_access"),
        t("status_within_km", radius=radius_km) if h_info["facility_within_radius"] else t("status_exceeds_km", radius=radius_km),
        is_ok=h_info["facility_within_radius"],
        subtext=f"{t('nearest_clinic')}: {h_info['nearest_distance_km']} km"
    )
    t_shelter = _render_tile(
        "⛺", t("evacuation_shelter"),
        t("status_within_km", radius=radius_km) if s_info["facility_within_radius"] else t("status_none_mapped"),
        is_ok=s_info["facility_within_radius"],
        subtext=t("evacuation_shelter")
    )
    t_school = _render_tile(
        "🏫", t("school_facilities"),
        t("status_schools_count", count=sch_info['facility_count']) if sch_info["facility_within_radius"] else t("status_schools_none"),
        is_ok=sch_info["facility_within_radius"],
        subtext=t("school_facilities")
    )
    t_hostel = _render_tile(
        "🏢", t("dedicated_hostel"),
        t("status_present") if hos_info["facility_within_radius"] else t("status_no_hostel"),
        is_ok=hos_info["facility_within_radius"],
        subtext=t("dedicated_hostel")
    )
    t_water = _render_tile(
        "💧", t("potable_water"),
        t("status_deficit", score=w_info['deficit_score']) if w_info["has_gap"] else t("status_adequate"),
        is_ok=not w_info["has_gap"],
        is_warning=w_info["has_gap"],
        subtext=t("potable_water")
    )
    t_road = _render_tile(
        "🛣️", t("road_network"),
        t("status_low_access", score=r_info['accessibility_score']) if r_info["has_gap"] else t("status_access_score", score=r_info['accessibility_score']),
        is_ok=not r_info["has_gap"],
        is_warning=r_info["has_gap"],
        subtext=t("road_network")
    )

    mat_title = t("facility_matrix_title", radius=radius_km)
    html_str = textwrap.dedent(f"""
<div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:16px 18px; margin-bottom:14px; box-shadow:0 1px 3px rgba(0,0,0,0.04);">
    <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:10px;">
        {mat_title}
    </div>
    <div style="display:grid; grid-template-columns: repeat(2, 1fr); gap:10px;">
        {t_health}
        {t_shelter}
        {t_school}
        {t_hostel}
        {t_water}
        {t_road}
    </div>
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)


def render_explainable_ai_summary(directives_data: Dict[str, Any]):
    """
    Renders the Explainable AI synthesis card: 'Why is this area prioritized?'
    """
    summary = directives_data.get("priority_summary", "")
    reasons = directives_data.get("key_reasons", [])
    source = directives_data.get("source", "GEMINI_AI")
    is_gemini = "GEMINI" in str(source).upper()
    engine_label = t("engine_gemini") if is_gemini else t("engine_deterministic")

    reasons_html = "".join([f'<li style="margin-bottom:4px; color:#334155;">{r}</li>' for r in reasons])

    html_str = textwrap.dedent(f"""
<div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:16px 18px; margin-bottom:14px; box-shadow:0 1px 3px rgba(0,0,0,0.04);">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
        <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.05em;">
            {t('explainable_ai_title')}
        </div>
        <span style="background:#f1f5f9; color:#475569; border:1px solid #cbd5e1; font-size:10px; font-weight:700; padding:2px 8px; border-radius:10px;">
            {engine_label}
        </span>
    </div>
    <div style="font-size:13px; color:#0f172a; line-height:1.5; margin-bottom:12px;">
        {summary}
    </div>
    <div style="font-size:11px; font-weight:700; color:#475569; text-transform:uppercase; margin-bottom:6px;">{t('key_contributing_drivers')}</div>
    <ul style="margin:0; padding-left:18px; font-size:12.5px; line-height:1.45;">
        {reasons_html}
    </ul>
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)


def render_immediate_tactical_directives(directives_data: Dict[str, Any]):
    """
    Renders actionable tactical directive cards with priority pills, operational context, and evidence callouts.
    """
    directives = directives_data.get("immediate_tactical_directives", [])

    st.markdown(f"### {t('immediate_directives_title')}")

    if not directives:
        st.info(t("no_urgent_directives"))
        return

    cards_html = []
    for idx, d in enumerate(directives, start=1):
        cat = str(d.get("category", "COMMUNITY SUPPORT")).upper()
        prio = str(d.get("priority", "MEDIUM")).upper()
        action = d.get("action", "")
        why = d.get("why", d.get("reason", ""))
        evidence = d.get("evidence", "")

        prio_trans = t(f"priority_{prio.lower()}", prio)
        prio_color = "#dc2626" if prio == "HIGH" else ("#ea580c" if prio == "MEDIUM" else "#16a34a")
        prio_bg = "#fef2f2" if prio == "HIGH" else ("#fff7ed" if prio == "MEDIUM" else "#f0fdf4")
        prio_border = "#fecaca" if prio == "HIGH" else ("#fed7aa" if prio == "MEDIUM" else "#bbf7d0")

        cat_badge = f'<span style="background:#0f172a; color:#ffffff; font-size:10px; font-weight:800; padding:2px 8px; border-radius:4px; letter-spacing:0.04em;">{cat}</span>'
        dir_num = t("directive_num", idx=idx)

        card = textwrap.dedent(f"""
<div style="background:#ffffff; border:1px solid #e2e8f0; border-left:4px solid {prio_color}; border-radius:10px; padding:16px 18px; margin-bottom:14px; box-shadow:0 1px 3px rgba(0,0,0,0.04);">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <div style="display:flex; align-items:center; gap:8px;">
            <span style="background:{prio_bg}; color:{prio_color}; border:1px solid {prio_border}; font-size:10px; font-weight:800; padding:2px 8px; border-radius:12px;">
                ● {prio_trans}
            </span>
            {cat_badge}
        </div>
        <div style="font-size:11px; font-weight:700; color:#94a3b8;">{dir_num}</div>
    </div>
    <div style="font-size:15px; font-weight:800; color:#0f172a; line-height:1.35; margin-bottom:6px;">
        {action}
    </div>
    <div style="font-size:12.5px; color:#334155; line-height:1.45; margin-bottom:10px;">
        <b>{t('operational_context')}</b> {why}
    </div>
    <div style="background:#f1f5f9; border:1px solid #cbd5e1; border-left:3px solid #0284c7; border-radius:6px; padding:8px 12px; font-size:11.5px; color:#0f172a; display:flex; align-items:center; gap:8px;">
        <span style="font-size:14px;">📊</span>
        <span><b>{t('data_evidence')}</b> {evidence}</span>
    </div>
</div>
""").strip()
        cards_html.append(card)

    st.markdown("\n".join(cards_html), unsafe_allow_html=True)


def render_tactical_directives_section(record: pd.Series, df: pd.DataFrame, village: str, district: str):
    """
    Main integrated container for the Immediate Tactical Directives Admin experience.
    """
    st.write("")
    st.markdown("---")
    
    st.subheader(f"🚨 {t('sec_tactical_directives')}")
    st.caption(t("app_subtitle"))

    # Service radius slider
    col_rad, col_btn = st.columns([2, 1.2])
    with col_rad:
        radius_km = st.slider(
            t("service_radius_slider"),
            min_value=3.0,
            max_value=15.0,
            value=float(st.session_state.get("admin_service_radius", 5.0)),
            step=1.0,
            help=t("service_radius_help"),
            key=f"admin_service_radius_slider_{get_current_language()}",
        )
        st.session_state["admin_service_radius"] = radius_km

    # Payload & Directives Resolution
    payload = create_structured_admin_payload(record, radius_km=radius_km)
    current_lang = get_current_language()
    cache_key = f"directives_{village}_{district}_{radius_km}_{current_lang}"
    
    with col_btn:
        st.write("")
        if st.button(t("btn_refresh_directives"), type="primary", use_container_width=True, key=f"btn_refresh_directives_{current_lang}"):
            with st.spinner("..."):
                directives_data = generate_admin_tactical_directives(
                    record,
                    radius_km=radius_km,
                    language=current_lang,
                )
                st.session_state[cache_key] = directives_data

    # Load from cache or generate baseline
    if cache_key not in st.session_state:
        directives_data = generate_admin_tactical_directives(record, radius_km=radius_km, language=current_lang)
        st.session_state[cache_key] = directives_data
    else:
        directives_data = st.session_state[cache_key]

    # Render Visuals
    c_score, c_direct = st.columns([1.1, 1.4])
    
    with c_score:
        render_admin_priority_scorecard(payload)
        render_facility_coverage_matrix(payload["facility_coverage_matrix"], radius_km=radius_km)
        render_explainable_ai_summary(directives_data)

    with c_direct:
        render_immediate_tactical_directives(directives_data)
        
        # Administrative Note Box
        if directives_data.get("administrative_note"):
            st.caption(f"ℹ️ {directives_data['administrative_note']}")
