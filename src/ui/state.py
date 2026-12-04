"""
Session State Architecture and Management for AI-GIS FVWPS.

Provides type-safe state tracking for:
- User role (Citizen vs Administrator)
- Navigation page & subpage
- Selected district & village
- Selected emergency facility
- Calculated lower-risk route
- Layer visibility toggles
- Multi-lingual selection
- Emergency assessment cache
"""

from typing import Optional, Dict, Any, List, Tuple
import streamlit as st
import pandas as pd


class AppState:
    """Convenience wrapper around st.session_state for type-safe state access."""

    @staticmethod
    def init():
        """Initialize default session state keys if not already present."""
        defaults = {
            # User Role & Navigation
            "user_role": "CITIZEN",  # "CITIZEN" | "ADMINISTRATOR"
            "citizen_page": "HOME",   # HOME | FLOOD STATUS | MY AREA | EMERGENCY | MAP | FACILITIES | ROUTE
            "admin_section": "OVERVIEW", # OVERVIEW | FLOOD INTELLIGENCE | COMMUNITY RISK | EMERGENCY RESPONSE | ANALYTICS | DATA & SYSTEM
            "admin_subpage": "Overview",
            
            # Geography & Selection
            "selected_district": "All Districts",
            "selected_priority": "All Priorities",
            "selected_village": "Wadsa",
            "selected_village_lat": 20.61566,
            "selected_village_lon": 79.97495,
            "user_lat": None,
            "user_lon": None,
            "route_origin": "Wadsa",
            "route_destination": "Rural Hospital Wadsa",
            "selected_facility": None,
            
            # GIS & Map Options
            "basemap_style": "OpenStreetMap",
            "layer_flood": True,
            "layer_rivers": True,
            "layer_hospitals": True,
            "layer_roads": False,
            "layer_facilities": True,
            "layer_study_area": True,
            "map_zoom_override": None,
            "map_center_override": None,
            
            # Route & Emergency Calculation State
            "active_route_data": None,
            "emergency_dashboard_data": None,
            "emergency_context_key": None,
            "multi_facility_routes": None,
            
            # Language & Copilot
            "ui_lang": "English",
            "ai_data": None,
            "ai_cache_key": None,
        }

        for key, val in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = val

    @classmethod
    def get_role(cls) -> str:
        return st.session_state.get("user_role", "CITIZEN")

    @classmethod
    def set_role(cls, role: str):
        st.session_state["user_role"] = role

    @classmethod
    def get_citizen_page(cls) -> str:
        return st.session_state.get("citizen_page", "HOME")

    @classmethod
    def navigate_citizen_page(cls, page: str):
        """Programmatically switch citizen view and clean associated widget keys."""
        st.session_state["citizen_page"] = page
        st.session_state.pop("citizen_nav_radio", None)

    @classmethod
    def navigate_admin_section(cls, section: str, subpage: Optional[str] = None):
        """Programmatically switch administrator section and subpage."""
        st.session_state["admin_section"] = section
        st.session_state.pop("admin_sec_select", None)
        if subpage:
            st.session_state["admin_subpage"] = subpage
            st.session_state.pop("admin_subpage_radio", None)

    @classmethod
    def get_district(cls) -> str:
        return st.session_state.get("selected_district", "All Districts")

    @classmethod
    def set_district(cls, district: str):
        st.session_state["selected_district"] = district

    @classmethod
    def get_village(cls) -> str:
        return st.session_state.get("selected_village", "Wadsa")

    @classmethod
    def get_village_coordinates(cls) -> Tuple[float, float]:
        lat = st.session_state.get("selected_village_lat", 20.61566)
        lon = st.session_state.get("selected_village_lon", 79.97495)
        return float(lat), float(lon)

    @classmethod
    def set_village_coordinates(cls, lat: float, lon: float):
        st.session_state["selected_village_lat"] = float(lat)
        st.session_state["selected_village_lon"] = float(lon)

    @classmethod
    def get_user_coordinates(cls) -> Tuple[Optional[float], Optional[float]]:
        u_lat = st.session_state.get("user_lat")
        u_lon = st.session_state.get("user_lon")
        return (float(u_lat) if u_lat is not None else None, float(u_lon) if u_lon is not None else None)

    @classmethod
    def set_user_coordinates(cls, lat: Optional[float], lon: Optional[float]):
        st.session_state["user_lat"] = float(lat) if lat is not None else None
        st.session_state["user_lon"] = float(lon) if lon is not None else None

    @classmethod
    def get_route_endpoints(cls) -> Tuple[str, str]:
        origin = st.session_state.get("route_origin", "Wadsa")
        dest = st.session_state.get("route_destination", "Rural Hospital Wadsa")
        return origin, dest

    @classmethod
    def set_route_endpoints(cls, origin: str, dest: str):
        st.session_state["route_origin"] = origin
        st.session_state["route_destination"] = dest

    @classmethod
    def set_village(cls, village: str, lat: Optional[float] = None, lon: Optional[float] = None):
        old_village = st.session_state.get("selected_village")
        if old_village != village:
            st.session_state["selected_village"] = village
            st.session_state["route_origin"] = village
            if lat is not None and lon is not None:
                st.session_state["selected_village_lat"] = float(lat)
                st.session_state["selected_village_lon"] = float(lon)
            # Stale state protection: clear old routes & emergency data when village changes
            st.session_state["active_route_data"] = None
            st.session_state["active_route_context"] = None
            st.session_state["emergency_dashboard_data"] = None
            st.session_state["emergency_context_key"] = None
        elif lat is not None and lon is not None:
            st.session_state["selected_village_lat"] = float(lat)
            st.session_state["selected_village_lon"] = float(lon)

    @classmethod
    def get_emergency_data(cls) -> Optional[Dict[str, Any]]:
        return st.session_state.get("emergency_dashboard_data")

    @classmethod
    def set_emergency_data(cls, data: Dict[str, Any], key: Any):
        st.session_state["emergency_dashboard_data"] = data
        st.session_state["emergency_context_key"] = key

    @classmethod
    def get_active_route(cls) -> Optional[Dict[str, Any]]:
        return st.session_state.get("active_route_data")

    @classmethod
    def set_active_route(cls, route_data: Optional[Dict[str, Any]], origin: Optional[str] = None, dest: Optional[str] = None):
        st.session_state["active_route_data"] = route_data
        if origin and dest:
            st.session_state["active_route_context"] = (origin.strip().casefold(), dest.strip().casefold())
            st.session_state["route_origin"] = origin
            st.session_state["route_destination"] = dest
        else:
            st.session_state["active_route_context"] = None

    @classmethod
    def clear_active_route(cls):
        st.session_state["active_route_data"] = None
        st.session_state["active_route_context"] = None


def init_session_state():
    AppState.init()

