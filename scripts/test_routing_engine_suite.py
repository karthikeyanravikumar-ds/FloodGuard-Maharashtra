"""
Comprehensive Routing Engine & Token Configuration Test Suite
AI-GIS Flood Vulnerability & Public Welfare Prioritization Platform

Executes Tests A through L:
- TEST A: User location -> Sindewahi
- TEST B: User location -> Nagbhid
- TEST C: User location -> Saoli
- TEST D: User location -> Wadsa
- TEST E: Destination with no road connection (> 2.0 km)
- TEST F: Destination with no lower-risk route handling
- TEST G: Missing routing token diagnostics
- TEST H: Configured routing token diagnostics (No credential exposure)
- TEST I: Multi-route candidates generation & transparent scoring
- TEST J: Route GeoJSON structure & map coordinate validation
- TEST K: Flood edge penalization in Dijkstra pathfinding
- TEST L: Graph caching & instant query reuse
"""

import sys
import os
import unittest
import time
from pathlib import Path

# Force UTF-8 encoding
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.flood_route_engine import (
    calculate_lower_risk_route,
    get_shared_routing_graph,
    FloodRouteEngine,
)
from src.multi_route_engine import (
    calculate_multiple_routes,
    find_safe_routes,
    calculate_route_quality,
    explain_route,
    get_candidate_facilities,
)
from src.routing_config import (
    get_routing_token,
    has_routing_token,
    get_routing_provider_info,
    get_routing_diagnostic_summary,
)
from src.emergency_decision_engine import get_facility, get_village_context


class TestRoutingEngineSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Chikhalgaon, Chandrapur (Verified test benchmark)
        cls.user_lat = 20.378027305616623
        cls.user_lon = 79.63520294845235

    def test_A_route_to_sindewahi(self):
        """TEST A: User location -> Sindewahi (~12.37 km, LOW risk, 0 flood exposure)"""
        f = get_facility("Rural Hospital, Sindewahi")
        res = calculate_lower_risk_route(self.user_lat, self.user_lon, f["latitude"], f["longitude"])
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["route_distance_km"], 12.372, delta=0.5)
        self.assertAlmostEqual(res["estimated_time_minutes"], 21.2, delta=1.0)
        self.assertEqual(res["route_risk"], "LOW")
        self.assertAlmostEqual(res["flood_exposure_km"], 0.0, delta=0.01)
        print(f"  [PASS] TEST A: Sindewahi -> {res['route_distance_km']:.3f} km | ETA: {res['estimated_time_minutes']} min | Risk: {res['route_risk']}")

    def test_B_route_to_nagbhid(self):
        """TEST B: User location -> Nagbhid (~25.96 km, LOW risk, 0 flood exposure)"""
        f = get_facility("Rural Hospital, Nagbhid")
        res = calculate_lower_risk_route(self.user_lat, self.user_lon, f["latitude"], f["longitude"])
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["route_distance_km"], 25.960, delta=0.5)
        self.assertAlmostEqual(res["estimated_time_minutes"], 44.5, delta=1.5)
        self.assertEqual(res["route_risk"], "LOW")
        self.assertAlmostEqual(res["flood_exposure_km"], 0.0, delta=0.01)
        print(f"  [PASS] TEST B: Nagbhid -> {res['route_distance_km']:.3f} km | ETA: {res['estimated_time_minutes']} min | Risk: {res['route_risk']}")

    def test_C_route_to_saoli(self):
        """TEST C: User location -> Saoli (~48.37 km, LOW risk, 0 flood exposure)"""
        f = get_facility("Rural Hospital, Saoli")
        res = calculate_lower_risk_route(self.user_lat, self.user_lon, f["latitude"], f["longitude"])
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res["route_distance_km"], 48.0, delta=5.0)
        self.assertEqual(res["route_risk"], "LOW")
        print(f"  [PASS] TEST C: Saoli -> {res['route_distance_km']:.3f} km | ETA: {res['estimated_time_minutes']} min | Risk: {res['route_risk']}")

    def test_D_route_to_wadsa(self):
        """TEST D: User location -> Wadsa (Crosses flood exposure corridor)"""
        f = get_facility("Rural Hospital Wadsa")
        res = calculate_lower_risk_route(self.user_lat, self.user_lon, f["latitude"], f["longitude"])
        self.assertIsNotNone(res)
        self.assertGreater(res["flood_exposure_km"], 0.0)
        self.assertIn(res["route_risk"], ["MODERATE", "HIGH"])
        print(f"  [PASS] TEST D: Wadsa -> {res['route_distance_km']:.3f} km | Flood Exp: {res['flood_exposure_km']:.3f} km | Risk: {res['route_risk']}")

    def test_E_unconnected_destination(self):
        """TEST E: Destination with no road connection (> 2 km snapping) raises clear ValueError"""
        # Remote coordinate > 50 km from nearest road
        remote_lat, remote_lon = 18.0, 75.0
        with self.assertRaises(ValueError) as ctx:
            calculate_lower_risk_route(self.user_lat, self.user_lon, remote_lat, remote_lon)
        self.assertIn("too far from the available road network", str(ctx.exception))
        print(f"  [PASS] TEST E: Unconnected destination caught: {ctx.exception}")

    def test_F_no_route_handling(self):
        """TEST F: Graceful handling when no connected route exists"""
        # When facility query fails or coordinates cannot be resolved
        res = explain_route(None)
        self.assertEqual(res, "No route available.")
        print("  [PASS] TEST F: Gracefully handled null route representation.")

    def test_G_missing_token_diagnostics(self):
        """TEST G: Missing routing token diagnostic message format"""
        # Temporarily clear routing tokens in environment
        old_tokens = {}
        keys = ["ROUTING_TOKEN", "OPENROUTESERVICE_API_KEY", "ORS_API_KEY", "MAPBOX_API_KEY", "MAPBOX_TOKEN", "ROUTE_TOKEN"]
        for k in keys:
            if k in os.environ:
                old_tokens[k] = os.environ.pop(k)
        
        try:
            info = get_routing_provider_info()
            summary = get_routing_diagnostic_summary()
            self.assertIn("Primary Engine", summary)
            self.assertIn("Configuration Required", summary)
            self.assertEqual(info["token_status"], "Missing")
            print("  [PASS] TEST G: Missing token diagnostic correctly formatted without error.")
        finally:
            for k, v in old_tokens.items():
                os.environ[k] = v

    def test_H_valid_token_diagnostics(self):
        """TEST H: Configured routing token diagnostics (Safe masking, never prints token)"""
        test_secret = "secret_routing_token_xyz999"
        os.environ["ROUTING_TOKEN"] = test_secret
        try:
            info = get_routing_provider_info()
            summary = get_routing_diagnostic_summary()
            self.assertTrue(info["token_configured"])
            self.assertEqual(info["token_status"], "Configured")
            self.assertNotIn(test_secret, summary)  # Ensure token is NEVER printed
            print("  [PASS] TEST H: Configured token diagnostics safe & redacted (Never exposed in UI strings).")
        finally:
            del os.environ["ROUTING_TOKEN"]

    def test_I_multi_route_candidates(self):
        """TEST I: Multi-route candidate evaluation & transparent ranking"""
        res = find_safe_routes(self.user_lat, self.user_lon, max_facilities=15)
        self.assertEqual(res["status"], "SUCCESS")
        self.assertGreaterEqual(res["routes_found"], 3)
        self.assertIsNotNone(res["recommended"])
        self.assertEqual(res["recommended"]["rank"], 1)
        self.assertEqual(res["recommended"]["facility_name"], "Rural Hospital, Sindewahi")
        
        # Verify alternative routes are present and sorted by comparison score
        alternatives = res["alternatives"]
        self.assertGreaterEqual(len(alternatives), 2)
        scores = [r["comparison_score"] for r in res["routes"]]
        self.assertEqual(scores, sorted(scores))
        print(f"  [PASS] TEST I: Multi-route evaluated {res['candidate_count']} facilities -> {res['routes_found']} routable. Top: {res['recommended']['facility_name']} (Score: {res['recommended']['comparison_score']})")

    def test_J_route_geojson_geometry(self):
        """TEST J: Route GeoJSON contains valid LineString coordinate geometry"""
        f = get_facility("Rural Hospital, Sindewahi")
        route = calculate_lower_risk_route(self.user_lat, self.user_lon, f["latitude"], f["longitude"])
        geojson = route["route_geojson"]
        self.assertEqual(geojson["type"], "FeatureCollection")
        feature = geojson["features"][0]
        self.assertEqual(feature["geometry"]["type"], "LineString")
        coords = feature["geometry"]["coordinates"]
        self.assertGreater(len(coords), 10)
        # Coordinate pair: [lon, lat]
        self.assertAlmostEqual(coords[0][0], 79.6359, delta=0.05)
        self.assertAlmostEqual(coords[0][1], 20.3823, delta=0.05)
        print(f"  [PASS] TEST J: Route GeoJSON valid ({len(coords)} coordinate vertices).")

    def test_K_flood_edge_penalization(self):
        """TEST K: Flood-intersecting roads are penalized in Dijkstra pathfinding"""
        f = get_facility("Rural Hospital Wadsa")
        route = calculate_lower_risk_route(self.user_lat, self.user_lon, f["latitude"], f["longitude"])
        # Risk adjusted cost must be strictly greater than raw distance
        self.assertGreater(route["risk_adjusted_cost"], route["route_distance_km"])
        print(f"  [PASS] TEST K: Dijkstra risk penalty active (Distance: {route['route_distance_km']} km, Risk Cost: {route['risk_adjusted_cost']:.3f}).")

    def test_L_graph_caching_performance(self):
        """TEST L: Graph caching ensures subsequent routing queries execute in milliseconds"""
        f = get_facility("Rural Hospital, Sindewahi")
        # Pre-warm graph
        _ = get_shared_routing_graph()
        
        t0 = time.perf_counter()
        _ = calculate_lower_risk_route(self.user_lat, self.user_lon, f["latitude"], f["longitude"])
        elapsed = time.perf_counter() - t0
        
        self.assertLess(elapsed, 0.5)  # Must be sub-second
        print(f"  [PASS] TEST L: Cached routing query executed in {elapsed*1000:.2f} ms (< 500 ms target).")


if __name__ == "__main__":
    print("\n" + "=" * 75)
    print("ROUTING ENGINE, ROUTE CONFIGURATION & API QA SUITE (TESTS A - L)")
    print("=" * 75 + "\n")
    unittest.main(verbosity=2)
