"""
Alert and Badge components for AI-GIS FVWPS.
"""

from typing import Optional, List
import textwrap
import streamlit as st
from src.ui.theme import THEME
from src.ui.i18n import get_ui_text


def render_situation_banner(
    level: str = "NORMAL",
    custom_message: Optional[str] = None,
    flood_exposure_pct: float = 0.0,
    has_official_alert: bool = False,
    official_source_text: Optional[str] = None,
):
    """
    Renders the prominent Citizen Situation Banner.
    Clearly distinguishes between GIS-derived baseline and official alert feeds.
    """
    lvl = (level or "NORMAL").upper()
    style = THEME.get_status_styles(lvl)

    # Dynamic message if none provided
    if not custom_message:
        if lvl == "CRITICAL":
            msg = get_ui_text("situation_critical")
        elif lvl in ("WARNING", "HIGH"):
            msg = get_ui_text("situation_warning")
        elif lvl in ("WATCH", "MODERATE"):
            msg = get_ui_text("situation_watch")
        else:
            msg = get_ui_text("situation_normal")
    else:
        msg = custom_message

    official_badge = ""
    if has_official_alert:
        official_badge = '<span class="badge-pill badge-warning" style="font-size:10px; margin-left:8px;">📡 Official Alert Signal Active</span>'
    else:
        official_badge = '<span class="badge-pill badge-normal" style="font-size:10px; margin-left:8px;">No Official Escalation</span>'

    html_str = textwrap.dedent(f"""
<div class="situation-card" style="background:{style['bg']}; border-left:5px solid {style['solid']}; border-color:{style['border']};">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <div style="display:flex; align-items:center; gap:8px;">
            <span style="font-size:18px; line-height:1;">{style['icon']}</span>
            <span style="font-size:15px; font-weight:800; color:{style['text']}; text-transform:uppercase; letter-spacing:0.04em;">
                CURRENT SITUATION: {lvl} RISK
            </span>
            {official_badge}
        </div>
        <div style="font-size:11px; color:{style['text']}; opacity:0.85;">
            Flood Inundation: <b>{float(flood_exposure_pct):.2f}%</b>
        </div>
    </div>
    <div style="font-size:13px; color:{style['text']}; margin-top:8px; line-height:1.5;">
        {msg}
    </div>
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_alert_banner(
    title: str,
    message: str,
    level: str = "NORMAL",
    reasons: Optional[List[str]] = None,
    recommended_action: Optional[str] = None,
    source: str = "AI-GIS Decision Engine",
):
    """Renders a structured, accessible emergency alert banner."""
    style = THEME.get_status_styles(level)

    reasons_html = ""
    if reasons:
        reasons_items = "".join([f"<li>{r}</li>" for r in reasons if r])
        reasons_html = f"""
<div style="margin-top:8px; font-size:12px; color:{style['text']};">
    <b>Identified Factors:</b>
    <ul style="margin:4px 0 0 16px; padding:0;">{reasons_items}</ul>
</div>
"""

    action_html = ""
    if recommended_action:
        action_html = f"""
<div style="margin-top:10px; padding:8px 12px; background:rgba(255,255,255,0.75); border-radius:6px; font-size:12px; font-weight:600; color:{style['text']};">
    🚨 <b>Recommended Action:</b> {recommended_action}
</div>
"""

    html_str = textwrap.dedent(f"""
<div class="alert-banner" style="background:{style['bg']}; border:1px solid {style['border']}; border-left:5px solid {style['solid']};">
    <div style="font-size:22px; line-height:1;">{style['icon']}</div>
    <div style="flex:1;">
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <div class="alert-banner-title" style="color:{style['text']};">
                {title}
            </div>
            <span class="badge-pill" style="background:#ffffff; color:{style['text']}; border:1px solid {style['border']}; font-size:11px;">
                LEVEL: {level.upper()}
            </span>
        </div>
        <div class="alert-banner-body" style="color:{style['text']}; margin-top:3px;">
            {message}
        </div>
        {reasons_html.strip()}
        {action_html.strip()}
        <div style="margin-top:8px; font-size:11px; opacity:0.8; color:{style['text']};">
            Source: {source} • <i>GIS Decision-Support Signal</i>
        </div>
    </div>
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_risk_badge(risk_level: str) -> str:
    """Returns HTML for inline risk badge."""
    style = THEME.get_status_styles(risk_level)
    return f'<span class="badge-pill" style="background:{style["bg"]}; border:1px solid {style["border"]}; color:{style["text"]};">{style["icon"]} {risk_level.upper()}</span>'


def render_priority_badge(priority_level: str) -> str:
    """Returns HTML for inline welfare priority badge."""
    style = THEME.get_status_styles(priority_level)
    return f'<span class="badge-pill" style="background:{style["bg"]}; border:1px solid {style["border"]}; color:{style["text"]};">{priority_level.title()} Priority</span>'
