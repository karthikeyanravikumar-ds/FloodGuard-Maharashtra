"""
State feedback components (Loading, Empty, Error, Notice) for AI-GIS FVWPS.
"""

from typing import Optional
import textwrap
import streamlit as st
from src.ui.theme import THEME


def render_loading_state(message: str = "Processing GIS data & spatial operations..."):
    """Displays a modern loading spinner indicator."""
    html_str = textwrap.dedent(f"""
<div style="display:flex; align-items:center; gap:12px; padding:16px 20px; background:#f8fafc; border:1px solid #e2e8f0; border-radius:{THEME.radius.md}; margin:10px 0;">
    <div style="font-size:20px;">⏳</div>
    <div style="font-size:13px; color:{THEME.colors.text_secondary}; font-weight:600;">{message}</div>
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)


def render_empty_state(
    title: str = "No Records Found",
    message: str = "No data points matched the specified filters or location context.",
    icon: str = "🔍",
):
    """Displays a clean empty state card."""
    html_str = textwrap.dedent(f"""
<div style="text-align:center; padding:36px 20px; background:#ffffff; border:1px dashed #cbd5e1; border-radius:{THEME.radius.lg}; margin:16px 0;">
    <div style="font-size:32px; margin-bottom:8px;">{icon}</div>
    <div style="font-size:15px; font-weight:700; color:{THEME.colors.text_primary};">{title}</div>
    <div style="font-size:13px; color:{THEME.colors.text_muted}; margin-top:4px; max-width:400px; margin-left:auto; margin-right:auto;">
        {message}
    </div>
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)


def render_error_state(
    title: str = "Operation Error",
    error_message: str = "An unexpected error occurred during calculation.",
    details: Optional[str] = None,
):
    """Displays an accessible error state banner."""
    det_html = f'<div style="font-family:monospace; font-size:11px; margin-top:8px; padding:8px; background:rgba(0,0,0,0.04); border-radius:4px; color:#991b1b;">{details}</div>' if details else ""
    html_str = textwrap.dedent(f"""
<div style="background:{THEME.colors.status_critical_bg}; border:1px solid {THEME.colors.status_critical_border}; border-left:4px solid {THEME.colors.status_critical_solid}; border-radius:{THEME.radius.md}; padding:14px 18px; margin:14px 0;">
    <div style="display:flex; align-items:center; gap:8px;">
        <span style="font-size:18px;">⚠️</span>
        <div style="font-weight:700; color:{THEME.colors.status_critical_text}; font-size:14px;">{title}</div>
    </div>
    <div style="font-size:13px; color:{THEME.colors.status_critical_text}; margin-top:4px;">{error_message}</div>
    {det_html}
</div>
""").strip()
    st.markdown(html_str, unsafe_allow_html=True)
