"""
Analytics Charts & Visualization Components for AI-GIS FVWPS.

Provides clean, publication-quality Plotly charts matching the design system
color palette: Slate, Blue, Cyan, Amber, Crimson, Emerald.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
import plotly.graph_objects as go
from src.ui.theme import THEME


def render_district_comparison_chart(df: pd.DataFrame) -> go.Figure:
    """
    Renders a grouped comparative bar chart for the study districts
    comparing Mean Vulnerability, Flood Exposure (%), and Service Gap.
    Objective, descriptive comparison without ranking winners/losers.
    """
    if "district" not in df.columns:
        return go.Figure()

    grouped = df.groupby("district").agg({
        "village": "count",
        "vulnerability_score": "mean",
        "flood_exposure_pct": "mean",
        "service_gap_score": "mean",
    }).reset_index()

    fig = go.Figure()
    
    # 1. Vulnerability Score (0-100)
    fig.add_trace(go.Bar(
        name="Avg Vulnerability (0–100)",
        x=grouped["district"],
        y=grouped["vulnerability_score"],
        marker_color="#ef4444",
        text=[f"{v:.1f}" for v in grouped["vulnerability_score"]],
        textposition="outside",
    ))

    # 2. Service Gap Score (0-100)
    fig.add_trace(go.Bar(
        name="Avg Service Gap (0–100)",
        x=grouped["district"],
        y=grouped["service_gap_score"],
        marker_color="#0284c7",
        text=[f"{v:.1f}" for v in grouped["service_gap_score"]],
        textposition="outside",
    ))

    # 3. Flood Exposure (%)
    fig.add_trace(go.Bar(
        name="Avg Flood Exposure (%)",
        x=grouped["district"],
        y=grouped["flood_exposure_pct"],
        marker_color="#06b6d4",
        text=[f"{v:.2f}%" for v in grouped["flood_exposure_pct"]],
        textposition="outside",
    ))

    fig.update_layout(
        barmode="group",
        height=320,
        xaxis=dict(title="Study District", tickfont=dict(size=12, color="#334155")),
        yaxis=dict(title="Indicator Value", gridcolor="#f1f5f9", tickfont=dict(size=11, color="#64748b")),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=11)),
        margin=dict(l=10, r=10, t=25, b=10),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        font=dict(family="Plus Jakarta Sans, sans-serif"),
    )
    return fig


def render_vulnerability_tier_chart(df: pd.DataFrame) -> go.Figure:
    """Renders distribution across project vulnerability tiers: Low (<30), Moderate (30-50), High (>=50)."""
    if "vulnerability_score" not in df.columns:
        return go.Figure()

    low_c = len(df[df["vulnerability_score"] < 30.0])
    mod_c = len(df[(df["vulnerability_score"] >= 30.0) & (df["vulnerability_score"] < 50.0)])
    high_c = len(df[df["vulnerability_score"] >= 50.0])

    fig = go.Figure(
        go.Bar(
            x=["Low (<30)", "Moderate (30–50)", "High (≥50)"],
            y=[low_c, mod_c, high_c],
            marker_color=["#10b981", "#f59e0b", "#ef4444"],
            text=[f"{low_c} villages", f"{mod_c} villages", f"{high_c} villages"],
            textposition="outside",
        )
    )
    fig.update_layout(
        height=280,
        xaxis=dict(title="Vulnerability Tier", tickfont=dict(size=12, color="#334155")),
        yaxis=dict(title="Community Count", gridcolor="#f1f5f9", tickfont=dict(size=11, color="#64748b")),
        margin=dict(l=10, r=10, t=15, b=10),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        font=dict(family="Plus Jakarta Sans, sans-serif"),
    )
    return fig


def render_welfare_priority_pie(df: pd.DataFrame) -> go.Figure:
    """Renders clean donut distribution of Welfare Priority tiers."""
    if "welfare_priority" not in df.columns:
        return go.Figure()

    counts = df["welfare_priority"].astype(str).str.capitalize().value_counts()
    
    order = ["High", "Moderate", "Low"]
    labels = [o for o in order if o in counts.index]
    values = [counts[o] for o in labels]
    colors = {"High": "#ef4444", "Moderate": "#f59e0b", "Low": "#10b981"}

    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.55,
            marker_colors=[colors.get(l, "#64748b") for l in labels],
            textinfo="label+value+percent",
            hoverinfo="label+value+percent",
        )
    )
    fig.update_layout(
        height=280,
        showlegend=False,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="#ffffff",
        font=dict(family="Plus Jakarta Sans, sans-serif", size=12),
    )
    return fig


def render_flood_exposure_histogram(df: pd.DataFrame) -> go.Figure:
    """Renders histogram of GIS-derived flood exposure percentages."""
    if "flood_exposure_pct" not in df.columns:
        return go.Figure()

    fig = go.Figure(
        go.Histogram(
            x=df["flood_exposure_pct"],
            nbinsx=12,
            marker=dict(color="#06b6d4", line=dict(color="#0891b2", width=1)),
        )
    )
    fig.update_layout(
        height=280,
        xaxis=dict(title="Flood Inundation Area (%)", tickfont=dict(size=11, color="#334155")),
        yaxis=dict(title="Community Count", gridcolor="#f1f5f9", tickfont=dict(size=11, color="#64748b")),
        margin=dict(l=10, r=10, t=10, b=10),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        font=dict(family="Plus Jakarta Sans, sans-serif"),
    )
    return fig


def render_service_gap_breakdown_chart(df: pd.DataFrame) -> go.Figure:
    """Renders comparative infrastructure deficit breakdown by district."""
    cols = ["healthcare_gap_score", "water_gap_score", "drainage_gap_score"]
    valid_cols = [c for c in cols if c in df.columns]
    
    if "district" not in df.columns or not valid_cols:
        return go.Figure()

    grouped = df.groupby("district")[valid_cols].mean().reset_index()

    fig = go.Figure()
    if "healthcare_gap_score" in grouped.columns:
        fig.add_trace(go.Bar(name="Healthcare Deficit", x=grouped["district"], y=grouped["healthcare_gap_score"], marker_color="#0284c7"))
    if "water_gap_score" in grouped.columns:
        fig.add_trace(go.Bar(name="Potable Water Deficit", x=grouped["district"], y=grouped["water_gap_score"], marker_color="#f59e0b"))
    if "drainage_gap_score" in grouped.columns:
        fig.add_trace(go.Bar(name="Storm Drainage Deficit", x=grouped["district"], y=grouped["drainage_gap_score"], marker_color="#7c3aed"))

    fig.update_layout(
        barmode="group",
        height=280,
        xaxis=dict(title="District", tickfont=dict(size=12, color="#334155")),
        yaxis=dict(title="Mean Deficit Score (0–100)", gridcolor="#f1f5f9", tickfont=dict(size=11, color="#64748b")),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=11)),
        margin=dict(l=10, r=10, t=25, b=10),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        font=dict(family="Plus Jakarta Sans, sans-serif"),
    )
    return fig
