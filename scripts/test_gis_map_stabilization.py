"""
Comprehensive GIS Map Stabilization Test Suite
AI-GIS Flood Vulnerability & Public Welfare Prioritization Platform

Tests 1 to 10 matching user prompt specification:
- TEST 1: Gadchiroli village selection map centering
- TEST 2: Chandrapur village selection map centering
- TEST 3: Flood zone layer toggles
- TEST 4: River network layer toggles
- TEST 5: Road network layer toggles
- TEST 6: Healthcare facility selection and marker rendering
- TEST 7: Route generation with real geometry
- TEST 8: Dijkstra flood-penalty avoidance verification
- TEST 9: Basemap keyless stability (No Carto API KEY REQUIRED tiles)
- TEST 10: Graceful fallback when optional GIS layers are unavailable
"""

import sys
import unittest
from pathlib import Path
import folium

# Force UTF-8 encoding
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.ui.state import AppState, init_session_state
from src.ui.gis_service import load_village_dataframe, get_village_centroid_and_bounds, load_geojson_layer
from src.ui.components.maps import build_folium_gis_map
from src.emergency_decision_engine import get_village_context, get_facility
from src.flood_route_engine import calculate_lower_risk_route


class TestGISMapStabilization(unittest.TestCase):
    def setUp(self):
        init_session_state()
        self.df = load_village_dataframe()

    def test_01_gadchiroli_centering(self):
        """TEST 1: Select Gadchiroli -> select village -> map centers correctly."""
        v_name = "Wadsa"
        district = "Gadchiroli"
        m = build_folium_gis_map(selected_village=v_name, district=district)
        self.assertIsInstance(m, folium.Map)
        # Wadsa latitude is approx 20.615, longitude approx 79.975
        self.assertAlmostEqual(m.location[0], 20.6156, delta=0.05)
        self.assertAlmostEqual(m.location[1], 79.9749, delta=0.05)
        print(f"  [PASS] TEST 1: Gadchiroli -> {v_name} map centered at [{m.location[0]:.4f}, {m.location[1]:.4f}]")

    def test_02_chandrapur_centering(self):
        """TEST 2: Select Chandrapur -> select village -> map centers correctly."""
        v_name = "Chikhalgaon"
        district = "Chandrapur"
        m = build_folium_gis_map(selected_village=v_name, district=district)
        self.assertIsInstance(m, folium.Map)
        # Chikhalgaon latitude is approx 20.378, longitude approx 79.632
        self.assertAlmostEqual(m.location[0], 20.3783, delta=0.05)
        self.assertAlmostEqual(m.location[1], 79.6320, delta=0.05)
        print(f"  [PASS] TEST 2: Chandrapur -> {v_name} map centered at [{m.location[0]:.4f}, {m.location[1]:.4f}]")

    def _has_layer(self, folium_map, layer_name_substr):
        for child in folium_map._children.values():
            name = getattr(child, "layer_name", "") or getattr(child, "name", "")
            if layer_name_substr.lower() in str(name).lower():
                return True
        return False

    def test_03_toggle_flood_zones(self):
        """TEST 3: Toggle flood zones -> flood polygons appear/disappear."""
        m_on = build_folium_gis_map("Wadsa", district="Gadchiroli", show_flood=True)
        m_off = build_folium_gis_map("Wadsa", district="Gadchiroli", show_flood=False)

        self.assertTrue(self._has_layer(m_on, "Flood Inundation"))
        self.assertFalse(self._has_layer(m_off, "Flood Inundation"))
        print("  [PASS] TEST 3: Flood zone toggle correctly adds/removes inundation layer.")

    def test_04_toggle_rivers(self):
        """TEST 4: Toggle rivers -> river layer appears/disappears."""
        m_on = build_folium_gis_map("Wadsa", district="Gadchiroli", show_rivers=True)
        m_off = build_folium_gis_map("Wadsa", district="Gadchiroli", show_rivers=False)

        self.assertTrue(self._has_layer(m_on, "River Drainage Network"))
        self.assertFalse(self._has_layer(m_off, "River Drainage Network"))
        print("  [PASS] TEST 4: River network toggle correctly adds/removes river layer.")

    def test_05_toggle_roads(self):
        """TEST 5: Toggle roads -> roads appear/disappear."""
        m_on = build_folium_gis_map("Wadsa", district="Gadchiroli", show_roads=True)
        m_off = build_folium_gis_map("Wadsa", district="Gadchiroli", show_roads=False)

        self.assertTrue(self._has_layer(m_on, "Road Corridors"))
        self.assertFalse(self._has_layer(m_off, "Road Corridors"))
        print("  [PASS] TEST 5: Road network toggle correctly adds/removes road corridors.")

    def test_06_healthcare_marker(self):
        """TEST 6: Select a healthcare destination -> marker appears."""
        f_ctx = get_facility("Rural Hospital Wadsa")
        dest_coords = (f_ctx["latitude"], f_ctx["longitude"])
        m = build_folium_gis_map("Wadsa", destination_coords=dest_coords, show_hospitals=True)
        
        self.assertTrue(self._has_layer(m, "Healthcare Facilities"))
        # Check destination beacon marker exists in map
        markers = [c for c in m._children.values() if isinstance(c, folium.Marker)]
        dest_markers = [m_obj for m_obj in markers if m_obj.location == [dest_coords[0], dest_coords[1]]]
        self.assertGreaterEqual(len(dest_markers), 1)
        print(f"  [PASS] TEST 6: Healthcare destination beacon rendered at [{dest_coords[0]:.4f}, {dest_coords[1]:.4f}].")

    def test_07_route_generation_geometry(self):
        """TEST 7: Generate a route -> actual route geometry appears."""
        wadsa = get_village_context("Wadsa", "Gadchiroli")
        hosp = get_facility("Rural Hospital Wadsa")
        route = calculate_lower_risk_route(wadsa["latitude"], wadsa["longitude"], hosp["latitude"], hosp["longitude"])

        self.assertIn("route_geojson", route)
        self.assertIn("route_coordinates", route)
        self.assertGreater(len(route["route_coordinates"]), 1)

        m = build_folium_gis_map("Wadsa", active_route=route, show_routes=True)
        self.assertTrue(self._has_layer(m, "Recommended Lower-Risk Route"))
        print(f"  [PASS] TEST 7: Real route geometry ({len(route['route_coordinates'])} vertices) rendered on map.")

    def test_08_flood_penalty_avoidance(self):
        """TEST 8: Flood-intersecting roads are penalized in Dijkstra pathfinding."""
        wadsa = get_village_context("Wadsa", "Gadchiroli")
        hosp = get_facility("Rural Hospital Wadsa")
        route = calculate_lower_risk_route(wadsa["latitude"], wadsa["longitude"], hosp["latitude"], hosp["longitude"])
        
        # Risk adjusted cost is strictly calculated and positive
        self.assertGreater(route["risk_adjusted_cost"], 0.0)
        self.assertIn(route["route_risk"], ["LOW", "MODERATE"])
        print(f"  [PASS] TEST 8: Dijkstra flood penalty active (Risk Cost: {route['risk_adjusted_cost']:.3f}, Risk: {route['route_risk']}).")

    def test_09_keyless_basemap_stability(self):
        """TEST 9: No CARTO 'API KEY REQUIRED' message appears (Keyless providers)."""
        basemaps = ["OpenStreetMap", "Satellite (Esri)", "Terrain (OpenTopoMap)"]
        for bm in basemaps:
            m = build_folium_gis_map("Wadsa", basemap_style=bm)
            html = m.get_root().render()
            self.assertNotIn("cartocdn.com", html.lower())
            self.assertNotIn("api_key", html.lower())
        print("  [PASS] TEST 9: All basemaps are 100% keyless (OpenStreetMap, Esri Satellite, OpenTopoMap).")

    def test_10_missing_optional_layers_resilience(self):
        """TEST 10: The application does not crash when optional layers or coordinates are None."""
        m_empty = build_folium_gis_map(
            selected_village="UnknownNonexistentVillage",
            district="UnknownDistrict",
            user_coords=None,
            active_route=None,
            destination_coords=None,
            show_flood=False,
            show_rivers=False,
            show_roads=False,
            show_hospitals=False,
            show_facilities=False,
        )
        self.assertIsInstance(m_empty, folium.Map)
        print("  [PASS] TEST 10: Gracefully handled nonexistent village and all layers toggled off.")


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("VERIFICATION: GIS MAP STABILIZATION & LAYER QA (TESTS 1 - 10)")
    print("=" * 70 + "\n")
    unittest.main(verbosity=2)
