"""
UI Design Tokens & Theme Management for AI-GIS FVWPS.

Provides a centralized design token system, semantic status colors,
typography tokens, spacing scales, and CSS injection for a modern
civic-tech emergency intelligence platform.
"""

from dataclasses import dataclass
from typing import Dict, Any
import streamlit as st


@dataclass(frozen=True)
class ColorTokens:
    # Primary brand palette (Deep Navy / Ocean / Slate)
    primary_darkest: str = "#060d17"
    primary_dark: str = "#09131f"
    primary_navy: str = "#0f172a"
    primary_blue: str = "#0284c7"
    primary_light_blue: str = "#0ea5e9"
    primary_sky: str = "#38bdf8"
    primary_ice: str = "#f0f9ff"

    # Neutral surfaces & text
    bg_main: str = "#f8fafc"
    surface_white: str = "#ffffff"
    surface_subtle: str = "#f1f5f9"
    surface_card: str = "#ffffff"
    surface_elevated: str = "#ffffff"
    surface_sidebar: str = "#0b1523"
    surface_dark_card: str = "#132238"

    # Borders & Dividers
    border_subtle: str = "#e2e8f0"
    border_medium: str = "#cbd5e1"
    border_dark: str = "#1e293b"
    border_focus: str = "#0284c7"

    # Typography colors
    text_primary: str = "#0f172a"
    text_secondary: str = "#334155"
    text_muted: str = "#64748b"
    text_light: str = "#94a3b8"
    text_inverse: str = "#f8fafc"

    # Semantic Status Colors (strictly reserved for status meanings)
    status_normal_bg: str = "#ecfdf5"
    status_normal_border: str = "#a7f3d0"
    status_normal_text: str = "#065f46"
    status_normal_solid: str = "#10b981"

    status_watch_bg: str = "#fef3c7"
    status_watch_border: str = "#fde68a"
    status_watch_text: str = "#92400e"
    status_watch_solid: str = "#f59e0b"

    status_warning_bg: str = "#ffedd5"
    status_warning_border: str = "#fed7aa"
    status_warning_text: str = "#9a3412"
    status_warning_solid: str = "#f97316"

    status_critical_bg: str = "#fee2e2"
    status_critical_border: str = "#fecaca"
    status_critical_text: str = "#991b1b"
    status_critical_solid: str = "#ef4444"

    status_info_bg: str = "#f0f9ff"
    status_info_border: str = "#bae6fd"
    status_info_text: str = "#0369a1"
    status_info_solid: str = "#0284c7"

    # GIS Vector specific map colors
    gis_flood_fill: str = "#ef4444"
    gis_flood_stroke: str = "#991b1b"
    gis_river: str = "#0284c7"
    gis_road: str = "#64748b"
    gis_hospital: str = "#dc2626"
    gis_shelter: str = "#7c3aed"
    gis_route: str = "#0284c7"
    gis_selected_village_fill: str = "#06b6d4"
    gis_selected_village_stroke: str = "#0891b2"


@dataclass(frozen=True)
class SpacingTokens:
    xs: str = "4px"
    sm: str = "8px"
    md: str = "12px"
    lg: str = "16px"
    xl: str = "24px"
    xxl: str = "32px"


@dataclass(frozen=True)
class RadiusTokens:
    sm: str = "4px"
    md: str = "8px"
    lg: str = "12px"
    xl: str = "16px"
    pill: str = "9999px"


@dataclass(frozen=True)
class ShadowTokens:
    subtle: str = "0 1px 3px rgba(15, 23, 42, 0.04), 0 1px 2px rgba(15, 23, 42, 0.02)"
    card: str = "0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)"
    elevated: str = "0 4px 6px -1px rgba(15, 23, 42, 0.08), 0 2px 4px -2px rgba(15, 23, 42, 0.04)"
    floating: str = "0 10px 15px -3px rgba(15, 23, 42, 0.1), 0 4px 6px -4px rgba(15, 23, 42, 0.05)"


class Theme:
    colors = ColorTokens()
    spacing = SpacingTokens()
    radius = RadiusTokens()
    shadows = ShadowTokens()

    @classmethod
    def get_status_styles(cls, status_level: str) -> Dict[str, str]:
        level = (status_level or "NORMAL").upper()
        if level in ("CRITICAL", "EXTREME", "HIGH_RISK"):
            return {
                "bg": cls.colors.status_critical_bg,
                "border": cls.colors.status_critical_border,
                "text": cls.colors.status_critical_text,
                "solid": cls.colors.status_critical_solid,
                "icon": "●",
                "label": "Critical Risk",
            }
        if level in ("WARNING", "SEVERE", "HIGH"):
            return {
                "bg": cls.colors.status_warning_bg,
                "border": cls.colors.status_warning_border,
                "text": cls.colors.status_warning_text,
                "solid": cls.colors.status_warning_solid,
                "icon": "▲",
                "label": "High Warning",
            }
        if level in ("WATCH", "MODERATE"):
            return {
                "bg": cls.colors.status_watch_bg,
                "border": cls.colors.status_watch_border,
                "text": cls.colors.status_watch_text,
                "solid": cls.colors.status_watch_solid,
                "icon": "■",
                "label": "Moderate / Watch",
            }
        if level in ("NORMAL", "LOW"):
            return {
                "bg": cls.colors.status_normal_bg,
                "border": cls.colors.status_normal_border,
                "text": cls.colors.status_normal_text,
                "solid": cls.colors.status_normal_solid,
                "icon": "✓",
                "label": "Normal / Low",
            }
        return {
            "bg": cls.colors.status_info_bg,
            "border": cls.colors.status_info_border,
            "text": cls.colors.status_info_text,
            "solid": cls.colors.status_info_solid,
            "icon": "ℹ",
            "label": level.title(),
        }


THEME = Theme()


def inject_custom_css():
    """Injects high-grade civic tech CSS stylesheet into the Streamlit application."""
    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

    :root {{
        --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        --font-mono: 'JetBrains Mono', monospace;
    }}

    html, body, [class*="css"], .stApp {{
        font-family: var(--font-sans) !important;
        color: {THEME.colors.text_primary};
        background-color: {THEME.colors.bg_main};
    }}

    /* Main Container layout */
    .block-container {{
        max-width: 1480px;
        padding-top: 1rem;
        padding-bottom: 3rem;
        padding-left: 1.5rem;
        padding-right: 1.5rem;
    }}

    /* Compact, Elegant Sidebar */
    [data-testid="stSidebar"] {{
        background-color: {THEME.colors.surface_sidebar} !important;
        border-right: 1px solid {THEME.colors.border_dark};
        min-width: 250px !important;
        max-width: 290px !important;
    }}

    [data-testid="stSidebar"] h1, 
    [data-testid="stSidebar"] h2, 
    [data-testid="stSidebar"] h3, 
    [data-testid="stSidebar"] h4, 
    [data-testid="stSidebar"] h5, 
    [data-testid="stSidebar"] strong {{
        color: #f8fafc !important;
    }}

    [data-testid="stSidebar"] p, 
    [data-testid="stSidebar"] label, 
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] div {{
        color: #cbd5e1;
    }}

    [data-testid="stSidebar"] .stRadio label {{
        font-size: 13px !important;
        font-weight: 500 !important;
        color: #e2e8f0 !important;
        padding: 4px 0 !important;
    }}

    [data-testid="stSidebar"] .stSelectbox label {{
        color: #94a3b8 !important;
        font-size: 11px !important;
        font-weight: 700 !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}

    /* Streamlit Metric High-Contrast Styling */
    [data-testid="stMetric"] {{
        background-color: transparent !important;
    }}
    [data-testid="stMetricLabel"] p,
    [data-testid="stMetricLabel"] div,
    [data-testid="stMetricLabel"] span,
    [data-testid="stMetricLabel"] {{
        color: #475569 !important;
        font-size: 12px !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.04em !important;
    }}
    [data-testid="stMetricValue"] div,
    [data-testid="stMetricValue"] span,
    [data-testid="stMetricValue"] {{
        color: #0f172a !important;
        font-weight: 800 !important;
        font-size: 26px !important;
    }}
    [data-testid="stMetricDelta"] div,
    [data-testid="stMetricDelta"] span,
    [data-testid="stMetricDelta"] {{
        font-weight: 700 !important;
    }}

    /* Compact Location Header Bar */
    .location-bar {{
        background: {THEME.colors.surface_white};
        border: 1px solid {THEME.colors.border_subtle};
        border-radius: {THEME.radius.lg};
        padding: 12px 20px;
        margin-bottom: 16px;
        box-shadow: {THEME.shadows.subtle};
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
    }}

    .location-title {{
        display: flex;
        align-items: center;
        gap: 10px;
    }}

    .location-name {{
        font-size: 18px;
        font-weight: 800;
        color: {THEME.colors.text_primary};
        letter-spacing: -0.01em;
    }}

    .location-district {{
        font-size: 13px;
        color: {THEME.colors.text_muted};
        font-weight: 500;
    }}

    /* Prominent Situation Card */
    .situation-card {{
        border-radius: {THEME.radius.lg};
        padding: 18px 22px;
        margin-bottom: 16px;
        border: 1px solid {THEME.colors.border_subtle};
        box-shadow: {THEME.shadows.card};
    }}

    /* Primary Action Cards */
    .action-card {{
        background: {THEME.colors.surface_white};
        border: 1px solid {THEME.colors.border_subtle};
        border-radius: {THEME.radius.md};
        padding: 14px 16px;
        transition: all 0.2s ease;
        box-shadow: {THEME.shadows.subtle};
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }}

    .action-card:hover {{
        border-color: {THEME.colors.primary_blue};
        box-shadow: {THEME.shadows.elevated};
    }}

    /* Card container styles */
    .civic-card {{
        background: {THEME.colors.surface_white};
        border: 1px solid {THEME.colors.border_subtle};
        border-radius: {THEME.radius.lg};
        padding: 18px 20px;
        margin-bottom: 16px;
        box-shadow: {THEME.shadows.card};
    }}

    .civic-card-header {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 12px;
        border-bottom: 1px solid {THEME.colors.border_subtle};
        padding-bottom: 8px;
    }}

    .civic-card-title {{
        font-size: 14px;
        font-weight: 700;
        color: {THEME.colors.text_primary};
        margin: 0;
    }}

    .civic-card-subtitle {{
        font-size: 12px;
        color: {THEME.colors.text_muted};
        margin-top: 2px;
    }}

    /* KPI Display Cards */
    .kpi-container {{
        background: {THEME.colors.surface_white};
        border: 1px solid {THEME.colors.border_subtle};
        border-radius: {THEME.radius.md};
        padding: 12px 16px;
        box-shadow: {THEME.shadows.subtle};
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }}

    .kpi-label {{
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {THEME.colors.text_muted};
        margin-bottom: 2px;
    }}

    .kpi-value {{
        font-size: 22px;
        font-weight: 800;
        line-height: 1.15;
        color: {THEME.colors.text_primary};
        letter-spacing: -0.01em;
    }}

    .kpi-subtext {{
        font-size: 11px;
        color: {THEME.colors.text_muted};
        font-weight: 500;
        margin-top: 3px;
    }}

    /* Status Badges & Pills */
    .badge-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: {THEME.radius.pill};
        font-size: 11px;
        font-weight: 700;
        line-height: 1;
        letter-spacing: 0.02em;
    }}

    .badge-critical {{
        background: {THEME.colors.status_critical_bg};
        border: 1px solid {THEME.colors.status_critical_border};
        color: {THEME.colors.status_critical_text};
    }}

    .badge-warning {{
        background: {THEME.colors.status_warning_bg};
        border: 1px solid {THEME.colors.status_warning_border};
        color: {THEME.colors.status_warning_text};
    }}

    .badge-watch {{
        background: {THEME.colors.status_watch_bg};
        border: 1px solid {THEME.colors.status_watch_border};
        color: {THEME.colors.status_watch_text};
    }}

    .badge-normal {{
        background: {THEME.colors.status_normal_bg};
        border: 1px solid {THEME.colors.status_normal_border};
        color: {THEME.colors.status_normal_text};
    }}

    .badge-info {{
        background: {THEME.colors.status_info_bg};
        border: 1px solid {THEME.colors.status_info_border};
        color: {THEME.colors.status_info_text};
    }}

    /* Weather Compact Chip */
    .weather-chip {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 6px 12px;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: {THEME.radius.md};
        font-size: 12px;
        color: {THEME.colors.text_secondary};
    }}

    /* GIS Map Container */
    .gis-map-frame {{
        border: 1px solid {THEME.colors.border_subtle};
        border-radius: {THEME.radius.lg};
        overflow: hidden;
        box-shadow: {THEME.shadows.card};
        background: #f1f5f9;
    }}

    /* Disclaimer box */
    .disclaimer-strip {{
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: {THEME.radius.md};
        padding: 10px 14px;
        font-size: 11px;
        color: {THEME.colors.text_muted};
        line-height: 1.4;
        margin-top: 14px;
    }}

    /* Facility / Route Cards */
    .facility-card {{
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 14px 16px;
        margin-bottom: 10px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }}

    /* Quick Action Card (Citizen Home) */
    .quick-action-card {{
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px;
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
    }}
    .quick-action-card:hover {{
        border-color: #0284c7;
        box-shadow: 0 4px 6px -1px rgba(15, 23, 42, 0.08);
    }}
    .quick-action-header {{
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 8px;
    }}
    .quick-action-icon {{
        font-size: 24px;
        line-height: 1;
    }}
    .quick-action-title {{
        font-size: 14px;
        font-weight: 700;
        color: #0f172a;
        margin: 0;
    }}
    .quick-action-desc {{
        font-size: 12px;
        color: #64748b;
        line-height: 1.4;
        margin-bottom: 12px;
        flex-grow: 1;
    }}

    /* HIGH CONTRAST BUTTON STYLING */
    /* Default / Secondary Buttons */
    div.stButton > button,
    div.stButton > button:first-child {{
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 13px !important;
        padding: 8px 16px !important;
        background-color: #0f172a !important;
        color: #ffffff !important;
        border: 1px solid #1e293b !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important;
        transition: all 0.15s ease !important;
        min-height: 38px !important;
    }}

    div.stButton > button:hover,
    div.stButton > button:first-child:hover {{
        background-color: #0284c7 !important;
        color: #ffffff !important;
        border-color: #0284c7 !important;
        box-shadow: 0 4px 6px -1px rgba(2, 132, 199, 0.2) !important;
    }}

    /* Primary Action / Emergency Buttons (White text on Red) */
    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="baseButton-primary"] {{
        background-color: #dc2626 !important;
        color: #ffffff !important;
        border: 1px solid #b91c1c !important;
        font-weight: 700 !important;
    }}

    div.stButton > button[kind="primary"]:hover,
    div.stButton > button[data-testid="baseButton-primary"]:hover {{
        background-color: #b91c1c !important;
        color: #ffffff !important;
        border-color: #991b1b !important;
        box-shadow: 0 4px 6px -1px rgba(220, 38, 38, 0.3) !important;
    }}

    /* Secondary outline styled buttons inside forms */
    div.stButton > button[kind="secondary"],
    div.stButton > button[data-testid="baseButton-secondary"] {{
        background-color: #0f172a !important;
        color: #ffffff !important;
        border: 1px solid #1e293b !important;
    }}

    /* Sidebar Button Tweaks */
    [data-testid="stSidebar"] div.stButton > button {{
        background-color: #1e293b !important;
        color: #f8fafc !important;
        border: 1px solid #334155 !important;
    }}
    [data-testid="stSidebar"] div.stButton > button:hover {{
        background-color: #0284c7 !important;
        color: #ffffff !important;
    }}

    /* Sidebar Current Area Widget */
    .sidebar-current-area {{
        background: #132238;
        border: 1px solid #1e3a5f;
        border-radius: 8px;
        padding: 12px 14px;
        margin: 10px 0;
    }}
    .sidebar-current-area-title {{
        font-size: 10px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #38bdf8;
        margin-bottom: 4px;
    }}
    .sidebar-current-area-village {{
        font-size: 15px;
        font-weight: 800;
        color: #f8fafc;
        line-height: 1.2;
    }}
    .sidebar-current-area-meta {{
        font-size: 11px;
        color: #94a3b8;
        margin-top: 2px;
    }}

    /* Restrained Footer */
    .app-footer {{
        border-top: 1px solid #e2e8f0;
        padding: 20px 0 10px 0;
        margin-top: 32px;
        text-align: center;
        font-size: 11px;
        color: #64748b;
        line-height: 1.5;
    }}

    /* Mobile Responsive Optimizations */
    @media (max-width: 768px) {{
        .block-container {{
            padding-left: 0.75rem;
            padding-right: 0.75rem;
        }}
        .location-bar {{
            flex-direction: column;
            align-items: flex-start;
        }}
        .kpi-container {{
            margin-bottom: 8px;
        }}
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

