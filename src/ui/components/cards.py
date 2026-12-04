"""
Card and Metric components for AI-GIS FVWPS.
"""

from typing import Optional, List, Dict, Any, Callable
import textwrap
import streamlit as st
from src.ui.theme import THEME


def render_kpi_card(
    label: str,
    value: Any,
    subtext: Optional[str] = None,
    color: Optional[str] = None,
    suffix: str = "",
    prefix: str = "",
):
    """Renders a single high-emphasis KPI metric card using dedented HTML or native metric."""
    val_color = color if color else THEME.colors.text_primary
    sub_html = f'<div class="kpi-subtext">{subtext}</div>' if subtext else ""

    html_str = textwrap.dedent(f"""
<div class="kpi-container">
    <div class="kpi-label">{label}</div>
    <div class="kpi-value" style="color: {val_color};">
        {prefix}{value}{suffix}
    </div>
    {sub_html}
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_kpi_grid(metrics: List[Dict[str, Any]]):
    """Renders a responsive multi-column KPI strip."""
    if not metrics:
        return
    cols = st.columns(len(metrics))
    for idx, m in enumerate(metrics):
        with cols[idx]:
            render_kpi_card(
                label=m.get("label", ""),
                value=m.get("value", "—"),
                subtext=m.get("subtext"),
                color=m.get("color"),
                prefix=m.get("prefix", ""),
                suffix=m.get("suffix", ""),
            )


def render_status_card(
    title: str,
    status_level: str,
    headline: str,
    description: Optional[str] = None,
    source: Optional[str] = None,
):
    """Renders a semantic status card (Normal, Watch, Warning, Critical)."""
    style = THEME.get_status_styles(status_level)
    desc_html = f'<div style="font-size:13px; margin-top:6px; color:{style["text"]};">{description}</div>' if description else ""
    source_html = f'<div style="font-size:11px; margin-top:8px; opacity:0.8;">Source: {source}</div>' if source else ""

    html_str = textwrap.dedent(f"""
<div style="background:{style['bg']}; border:1px solid {style['border']}; border-left:4px solid {style['solid']}; border-radius:{THEME.radius.md}; padding:14px 16px; margin-bottom:12px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
        <div style="font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:{style['text']};">
            {style['icon']} {title}
        </div>
        <span class="badge-pill" style="background:#ffffff; color:{style['text']}; border:1px solid {style['border']};">
            {status_level.upper()}
        </span>
    </div>
    <div style="font-size:15px; font-weight:700; color:{style['text']}; margin-top:6px;">
        {headline}
    </div>
    {desc_html}
    {source_html}
</div>
""").strip()

    st.markdown(html_str, unsafe_allow_html=True)


def render_dashboard_card(title: str, subtitle: Optional[str] = None):
    """Renders a dashboard card container header."""
    st.subheader(title)
    if subtitle:
        st.caption(subtitle)


def close_dashboard_card():
    """Closes a dashboard card container (no-op retained for backwards compatibility)."""
    pass

