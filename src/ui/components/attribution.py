"""
Attribution, Timestamp, Action and Disclaimer components for AI-GIS FVWPS.
"""

from typing import Optional
from datetime import datetime
import textwrap
import streamlit as st
from src.ui.theme import THEME


def render_source_attribution(
    source_name: str = "Project GIS & Decision Model",
    methodology: str = "GIS-derived flood exposure and multi-factor vulnerability weighting",
    status: str = "Active",
):
    """Renders verifiable source attribution strip."""
    html_str = textwrap.dedent(f"""
<div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:{THEME.radius.md}; padding:10px 14px; font-size:11px; color:{THEME.colors.text_muted}; margin-top:16px;">
    <div><b>Data Source:</b> {source_name} &nbsp;|&nbsp; <b>Status:</b> {status}</div>
    <div style="margin-top:2px;"><b>Methodology:</b> {methodology}</div>
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)


def render_timestamp_badge(label: str = "Last Processed", dt: Optional[datetime] = None):
    """Renders formatted timestamp badge."""
    time_str = dt.strftime("%Y-%m-%d %H:%M UTC") if dt else "Real-time"
    html_str = textwrap.dedent(f"""
<span class="badge-pill" style="background:#f1f5f9; border:1px solid #cbd5e1; color:#475569; font-size:11px;">
    🕒 {label}: {time_str}
</span>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)


def render_disclaimer():
    """Renders restrained product-wide civic decision-support footer."""
    html_str = textwrap.dedent("""
    <div class="app-footer">
        <div style="font-weight:700; color:#475569; font-size:12px;">AI-GIS Flood Intelligence</div>
        <div style="color:#64748b; font-size:11px; margin-top:2px;">Maharashtra Community Decision Support</div>
        <div style="color:#94a3b8; font-size:10.5px; margin-top:6px; max-width:700px; margin-left:auto; margin-right:auto;">
            GIS baseline information is decision-support data. Official emergency instructions and evacuation orders should always follow authorized disaster authorities (NDMA, IMD, SDRF, and District Collectorate).
        </div>
    </div>
    """).strip()
    st.markdown(html_str, unsafe_allow_html=True)

