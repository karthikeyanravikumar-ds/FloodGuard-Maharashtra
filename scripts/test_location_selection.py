"""
Automated Verification Suite: Location, District & Village Selection & GIS Map Focus
AI-GIS Flood Vulnerability & Public Welfare Prioritization Platform
"""

import sys
import unittest
from pathlib import Path
import pandas as pd
import numpy as np

# Reconfigure stdout for UTF-8 encoding
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.ui.state import AppState, init_session_state
from src.ui.gis_service import load_village_dataframe, get_village_centroid_and_bounds, load_geojson_layer
from src.ui.components.maps import build_folium_gis_map
from src.emergency_decision_engine import get_village_context, get_facility
from src.flood_route_engine import calculate_lower_risk_route


class TestLocationSelectionWorkflow(unittest.TestCase):
    def setUp(self):
        init_session_state()
        self.df = load_village_dataframe()

    def test_01_dataset_district_village_counts(self):
        """Verify strict village counts per district in the study area."""
        self.assertEqual(len(self.df), 199)
        
        chandrapur_villages = self.df[self.df["district"].str.casefold() == "chandrapur"]
        gadchiroli_villages = self.df[self.df["district"].str.casefold() == "gadchiroli"]
        bhandara_villages = self.df[self.df["district"].str.casefold() == "bhandara"]

        self.assertEqual(len(chandrapur_villages), 93)
        self.assertEqual(len(gadchiroli_villages), 92)
        self.assertEqual(len(bhandara_villages), 14)
        print("  [PASS] Dataset counts verified: Chandrapur: 93, Gadchiroli: 92, Bhandara: 14.")

    def test_02_district_filtering_village_isolation(self):
        """Verify selecting district isolates only villages in that district."""
        gadchiroli_df = self.df[self.df["district"].str.casefold() == "gadchiroli"]
        gadchiroli_names = set(gadchiroli_df["village"].astype(str).str.casefold())

        self.assertIn("municipal council desaiganj", gadchiroli_names)
        self.assertIn("adapalli", gadchiroli_names)
        self.assertNotIn("chikhalgaon", gadchiroli_names)  # Chandrapur village

        chandrapur_df = self.df[self.df["district"].str.casefold() == "chandrapur"]
        chandrapur_names = set(chandrapur_df["village"].astype(str).str.casefold())

        self.assertIn("chikhalgaon", chandrapur_names)
        self.assertIn("mokhala", chandrapur_names)
        self.assertNotIn("municipal council desaiganj", chandrapur_names)  # Gadchiroli village
        print("  [PASS] District filtering strictly isolates Gadchiroli and Chandrapur village pools.")

    def test_03_actual_coordinate_resolution(self):
        """Verify dynamic coordinate resolution for villages across all districts."""
        test_cases = [
            ("Wadsa", "Gadchiroli", 20.6156, 79.9749),
            ("Adapalli", "Gadchiroli", 20.2143, 80.0121),
            ("Chikhalgaon", "Chandrapur", 20.3783, 79.6320),
            ("Mokhala", "Chandrapur", 20.4472, 79.1039),
        ]
        for v_name, dist_name, exp_lat, exp_lon in test_cases:
            centroid, bounds, feature = get_village_centroid_and_bounds(v_name, dist_name)
            self.assertIsNotNone(feature, f"Feature missing for {v_name}")
            self.assertAlmostEqual(centroid[0], exp_lat, delta=0.05, msg=f"Latitude mismatch for {v_name}")
            self.assertAlmostEqual(centroid[1], exp_lon, delta=0.05, msg=f"Longitude mismatch for {v_name}")
            self.assertIsNotNone(bounds, f"Bounding box missing for {v_name}")
            print(f"  [PASS] {v_name} ({dist_name}) resolved to [{centroid[0]:.4f}, {centroid[1]:.4f}].")

    def test_04_user_coordinates_separate_from_village_coordinates(self):
        """Verify user_lat/user_lon and selected_village_lat/selected_village_lon remain distinct."""
        # Set village coordinates
        AppState.set_village("Wadsa", lat=20.61566, lon=79.97495)
        self.assertEqual(AppState.get_village(), "Wadsa")
        v_lat, v_lon = AppState.get_village_coordinates()
        self.assertAlmostEqual(v_lat, 20.61566, places=4)
        self.assertAlmostEqual(v_lon, 79.97495, places=4)

        # Set user GPS coordinates separately
        AppState.set_user_coordinates(20.5500, 79.8800)
        u_lat, u_lon = AppState.get_user_coordinates()
        self.assertAlmostEqual(u_lat, 20.5500, places=4)
        self.assertAlmostEqual(u_lon, 79.8800, places=4)

        # Changing village does NOT overwrite user coordinates
        AppState.set_village("Chikhalgaon", lat=20.3783, lon=79.6320)
        new_v_lat, new_v_lon = AppState.get_village_coordinates()
        self.assertAlmostEqual(new_v_lat, 20.3783, places=4)
        self.assertAlmostEqual(new_v_lon, 79.6320, places=4)
        
        # User coordinates remain intact
        still_u_lat, still_u_lon = AppState.get_user_coordinates()
        self.assertAlmostEqual(still_u_lat, 20.5500, places=4)
        self.assertAlmostEqual(still_u_lon, 79.8800, places=4)
        print("  [PASS] Village coordinates and User coordinates are completely separated and non-conflicting.")

    def test_05_map_center_and_focus(self):
        """Verify build_folium_gis_map centers on selected village and creates valid Folium map."""
        m_wadsa = build_folium_gis_map(selected_village="Wadsa", district="Gadchiroli")
        self.assertAlmostEqual(m_wadsa.location[0], 20.6156, delta=0.05)
        self.assertAlmostEqual(m_wadsa.location[1], 79.9749, delta=0.05)

        m_chikhal = build_folium_gis_map(selected_village="Chikhalgaon", district="Chandrapur")
        self.assertAlmostEqual(m_chikhal.location[0], 20.3783, delta=0.05)
        self.assertAlmostEqual(m_chikhal.location[1], 79.6320, delta=0.05)
        print("  [PASS] Map location focus shifts dynamically with village & district selection.")

    def test_06_route_invalidation_and_origin_destination_tracking(self):
        """Verify route state invalidation on village change and route endpoint tracking."""
        AppState.set_village("Wadsa")
        AppState.set_route_endpoints("Wadsa", "Rural Hospital Wadsa")
        
        wadsa_ctx = get_village_context("Wadsa", "Gadchiroli")
        f_ctx = get_facility("Rural Hospital Wadsa")

        route = calculate_lower_risk_route(
            wadsa_ctx["latitude"],
            wadsa_ctx["longitude"],
            f_ctx["latitude"],
            f_ctx["longitude"],
        )
        AppState.set_active_route(route, "Wadsa", "Rural Hospital Wadsa")
        self.assertIsNotNone(AppState.get_active_route())

        # Switch village -> active route must be cleared
        AppState.set_village("Adapalli")
        self.assertIsNone(AppState.get_active_route())
        self.assertEqual(AppState.get_village(), "Adapalli")
        print("  [PASS] Route invalidation on village change verified.")

    def test_07_baseline_routing_metrics(self):
        """Verify standard baseline route metrics remain exact."""
        wadsa_ctx = get_village_context("Wadsa", "Gadchiroli")
        f_ctx = get_facility("Rural Hospital Wadsa")

        route = calculate_lower_risk_route(
            wadsa_ctx["latitude"],
            wadsa_ctx["longitude"],
            f_ctx["latitude"],
            f_ctx["longitude"],
        )
        self.assertAlmostEqual(route["route_distance_km"], 1.609, places=2)
        self.assertAlmostEqual(route["estimated_time_minutes"], 2.8, places=1)
        self.assertIn(route["route_risk"], ["LOW", "MODERATE"])
        self.assertAlmostEqual(route["flood_exposure_km"], 0.0, places=2)
        self.assertAlmostEqual(route["river_exposure_km"], 0.0, places=2)
        print(f"  [PASS] Baseline route metrics verified exact ({route['route_distance_km']} km, {route['estimated_time_minutes']} min, {route['route_risk']}).")


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("VERIFICATION: LOCATION SELECTION & MAP FOCUS INTEGRITY")
    print("=" * 70 + "\n")
    unittest.main(verbosity=2)
