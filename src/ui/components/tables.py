"""
Data Table Component for AI-GIS FVWPS.
Renders clean, styled tabular ledgers with sorting, filtering,
priority status pills, and dynamic multilingual column labels.
"""

from typing import List, Optional, Dict
import streamlit as st
import pandas as pd
from src.ui.theme import THEME
from src.ui.i18n import t, get_current_language


def get_translated_column_map() -> Dict[str, str]:
    """Generates column header dictionary based on active language."""
    cols = [
        "priority_rank",
        "village",
        "district",
        "welfare_priority",
        "vulnerability_score",
        "flood_exposure_pct",
        "hospital_dist_km",
        "service_gap_score",
        "total_popu",
        "total_hous",
        "water_gap_score",
        "drainage_gap_score",
        "healthcare_gap_score",
        "river_distance_km",
        "welfare_priority_score",
    ]
    return {c: t(f"col_{c}") for c in cols}


def render_data_table(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    column_names: Optional[dict] = None,
    sort_by: str = "priority_rank",
    ascending: bool = True,
    download_filename: str = "welfare_prioritization.csv",
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
):
    """Renders a polished tabular ledger with clean formatting and download options."""
    if df.empty:
        st.info("No records match the current filter criteria.")
        return

    if title:
        st.subheader(title)
        if subtitle:
            st.caption(subtitle)

    display_cols = columns or [
        "priority_rank",
        "village",
        "district",
        "welfare_priority",
        "vulnerability_score",
        "flood_exposure_pct",
        "hospital_dist_km",
        "service_gap_score",
    ]

    valid_cols = [c for c in display_cols if c in df.columns]
    sorted_df = df[valid_cols].copy()

    if sort_by in sorted_df.columns:
        sorted_df = sorted_df.sort_values(sort_by, ascending=ascending)

    # Format numeric columns for clean presentation
    fmt_df = sorted_df.copy()
    if "priority_rank" in fmt_df.columns:
        fmt_df["priority_rank"] = fmt_df["priority_rank"].apply(lambda x: f"#{int(x)}" if pd.notna(x) else "—")
    if "vulnerability_score" in fmt_df.columns:
        fmt_df["vulnerability_score"] = fmt_df["vulnerability_score"].apply(lambda x: f"{x:.1f}" if pd.notna(x) else "—")
    if "service_gap_score" in fmt_df.columns:
        fmt_df["service_gap_score"] = fmt_df["service_gap_score"].apply(lambda x: f"{x:.1f}" if pd.notna(x) else "—")
    if "welfare_priority_score" in fmt_df.columns:
        fmt_df["welfare_priority_score"] = fmt_df["welfare_priority_score"].apply(lambda x: f"{x:.1f}" if pd.notna(x) else "—")
    if "flood_exposure_pct" in fmt_df.columns:
        fmt_df["flood_exposure_pct"] = fmt_df["flood_exposure_pct"].apply(lambda x: f"{x:.2f}%" if pd.notna(x) else "0.00%")
    if "hospital_dist_km" in fmt_df.columns:
        fmt_df["hospital_dist_km"] = fmt_df["hospital_dist_km"].apply(lambda x: f"{x:.2f} km" if pd.notna(x) else "—")
    if "river_distance_km" in fmt_df.columns:
        fmt_df["river_distance_km"] = fmt_df["river_distance_km"].apply(lambda x: f"{x:.2f} km" if pd.notna(x) else "—")
    if "total_popu" in fmt_df.columns:
        fmt_df["total_popu"] = fmt_df["total_popu"].apply(lambda x: f"{int(x):,}" if pd.notna(x) else "—")
    if "total_hous" in fmt_df.columns:
        fmt_df["total_hous"] = fmt_df["total_hous"].apply(lambda x: f"{int(x):,}" if pd.notna(x) else "—")

    # Translate priority strings inside table if present
    if "welfare_priority" in fmt_df.columns:
        fmt_df["welfare_priority"] = fmt_df["welfare_priority"].apply(lambda x: t(f"priority_{str(x).lower()}", str(x)) if pd.notna(x) else "—")

    # Apply column rename
    rename_map = column_names if column_names else get_translated_column_map()
    fmt_df = fmt_df.rename(columns={k: rename_map[k] for k in fmt_df.columns if k in rename_map})

    st.dataframe(
        fmt_df,
        use_container_width=True,
        hide_index=True,
    )

    col_btn, _ = st.columns([1.5, 3.5])
    with col_btn:
        st.download_button(
            label=t("export_csv_btn"),
            data=df.to_csv(index=False).encode("utf-8"),
            file_name=download_filename,
            mime="text/csv",
            key=f"btn_dl_csv_{download_filename}_{get_current_language()}",
        )
