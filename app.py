"""
AI-GIS Based Flood Vulnerability & Public Welfare Prioritization Platform
Maharashtra Underserved Communities Decision Support System

Main Streamlit Application Entry Point (Build 2026.09.28 - Compact Clean Tiles)
"""

import streamlit as st
import pandas as pd
from pathlib import Path

# Configure Streamlit page
st.set_page_config(
    page_title="AI-GIS Flood Intelligence Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from src.ui.state import init_session_state, AppState
from src.ui.layout import render_app_shell
from src.ui.gis_service import load_village_dataframe
from src.ui.views.citizen import render_citizen_experience
from src.ui.views.admin import render_admin_experience


def main():
    # 1. Initialize centralized application state
    init_session_state()

    # 2. Load cached village dataset
    df = load_village_dataframe()
    if df.empty:
        st.error("Failed to load village vulnerability dataset. Please verify data/outputs/village_ai_final.csv exists.")
        st.stop()

    # 3. Render Application Shell, Theme & Navigation
    role, page, subpage, selected_district, selected_priority, selected_village = render_app_shell(df)

    # 4. Resolve Active Village Record
    selected_rows = df[df["village"].astype(str).str.casefold() == str(selected_village).casefold()]
    if selected_district != "All Districts":
        d_matches = selected_rows[selected_rows["district"].astype(str).str.casefold() == selected_district.casefold()]
        if not d_matches.empty:
            selected_rows = d_matches

    if selected_rows.empty:
        selected_rows = df.head(1)

    active_record = selected_rows.iloc[0]

    # 5. Route to Citizen or Administrator Experience
    if role == "CITIZEN":
        render_citizen_experience(
            page=page,
            selected_district=selected_district,
            selected_priority=selected_priority,
            selected_village=selected_village,
            active_record=active_record,
        )
    else:
        render_admin_experience(
            section=page,
            subpage=subpage,
            selected_district=selected_district,
            selected_priority=selected_priority,
            selected_village=selected_village,
            active_record=active_record,
            df=df,
        )


if __name__ == "__main__":
    main()
