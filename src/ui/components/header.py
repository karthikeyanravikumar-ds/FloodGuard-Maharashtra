"""
Header components for AI-GIS FVWPS.
Provides fully translated, multilingual application and page headers.
"""

from typing import Optional
import textwrap
import streamlit as st
from src.ui.theme import THEME
from src.ui.i18n import t


def render_compact_location_bar(
    village_name: str,
    district_name: str,
    risk_level: str = "MODERATE",
    priority_level: str = "Moderate",
    status_label: str = "GIS Active",
):
    """Renders the sleek, space-efficient location & status bar."""
    r_style = THEME.get_status_styles(risk_level)
    p_style = THEME.get_status_styles(priority_level)

    risk_trans = t(f"priority_{risk_level.lower()}", risk_level.upper())
    prio_trans = t(f"priority_{priority_level.lower()}", priority_level.title())
    stat_trans = t("status_gis_active", status_label)

    html_str = textwrap.dedent(f"""
<div class="location-bar">
    <div class="location-title">
        <span style="font-size:20px; line-height:1;">📍</span>
        <div>
            <span class="location-name">{village_name}</span>
            <span class="location-district">, {district_name}</span>
        </div>
    </div>
    <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
        <span class="badge-pill" style="background:{r_style['bg']}; border:1px solid {r_style['border']}; color:{r_style['text']};">
            {r_style['icon']} <b>{risk_trans}</b>
        </span>
        <span class="badge-pill" style="background:{p_style['bg']}; border:1px solid {p_style['border']}; color:{p_style['text']};">
            {prio_trans}
        </span>
        <span class="badge-pill badge-normal">
            <span style="width:6px; height:6px; border-radius:50%; background:#10b981;"></span>
            {stat_trans}
        </span>
    </div>
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_app_header(
    village_name: str,
    district_name: str,
    priority_level: str = "Moderate",
    priority_rank: Optional[int] = None,
    role: str = "CITIZEN",
    status_label: str = "GIS Active",
):
    """Renders standard application header for admin mode."""
    p_style = THEME.get_status_styles(priority_level)
    prio_trans = t(f"priority_{priority_level.lower()}", priority_level)
    rank_label = t("priority_rank_label")
    rank_html = f"&nbsp;|&nbsp; {rank_label}: <b>#{priority_rank}</b>" if priority_rank else ""
    role_badge_text = f"🛡️ {t('citizen_mode')}" if role == "CITIZEN" else f"⚙️ {t('administrator_mode')}"
    stat_trans = t("status_admin_command", status_label) if role == "ADMINISTRATOR" else t("status_gis_active", status_label)

    html_str = textwrap.dedent(f"""
<div class="app-header-shell">
    <div class="app-title-group">
        <h1>
            <span>{village_name}</span>
            <span class="badge-pill" style="background:{p_style['bg']}; border:1px solid {p_style['border']}; color:{p_style['text']}; font-size:12px;">
                {prio_trans}
            </span>
            <span class="role-badge">{role_badge_text}</span>
        </h1>
        <p>{district_name}, Maharashtra {rank_html}</p>
    </div>
    <div style="display:flex; align-items:center; gap:12px;">
        <div class="badge-pill badge-normal">
            <span style="width:6px; height:6px; border-radius:50%; background:#10b981;"></span>
            {stat_trans}
        </div>
    </div>
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_page_header(title: str, description: Optional[str] = None, tag: Optional[str] = None):
    """Renders a standard clean page header."""
    tag_html = f'<span class="badge-pill badge-info" style="margin-left:8px; font-size:11px;">{tag}</span>' if tag else ""
    desc_html = f'<div style="font-size:13px; color:{THEME.colors.text_muted}; margin-top:2px;">{description}</div>' if description else ""

    html_str = textwrap.dedent(f"""
<div style="margin-bottom:14px;">
    <div style="display:flex; align-items:center; gap:8px;">
        <h2 style="font-size:20px; font-weight:800; color:{THEME.colors.text_primary}; margin:0; letter-spacing:-0.01em;">
            {title}
        </h2>
        {tag_html}
    </div>
    {desc_html}
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_section_header(title: str, subtitle: Optional[str] = None, icon: Optional[str] = None):
    """Renders a section header within a card or dashboard page."""
    icon_str = f"{icon} " if icon else ""
    sub_html = f'<div style="font-size:12px; color:{THEME.colors.text_muted}; margin-top:2px;">{subtitle}</div>' if subtitle else ""

    html_str = textwrap.dedent(f"""
<div style="margin-top:10px; margin-bottom:10px;">
    <h3 style="font-size:15px; font-weight:700; color:{THEME.colors.text_primary}; margin:0;">
        {icon_str}{title}
    </h3>
    {sub_html}
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)
