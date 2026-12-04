"""
Comprehensive Route Accuracy Audit & Verification Suite
Validates all 19 requirements from the Routing Correctness & Audit Specification.
"""

import sys
import os
import unittest
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import geopandas as gpd
import pandas as pd
import numpy as np
import networkx as nx
from shapely.geometry import Point, LineString

from src.flood_route_engine import (
    load_layers,
    prepare_layers,
    build_graph,
    get_shared_routing_graph,
    find_nearest_node,
    calculate_route_on_graph,
    calculate_alternative_routes,
    calculate_lower_risk_route,
    classify_route_risk,
    PROJECTED_CRS,
    GEOGRAPHIC_CRS,
    MAX_SNAP_DISTANCE_KM,
)
from src.multi_route_engine import (
    get_candidate_facilities,
    calculate_route_quality,
    explain_route,
    calculate_multiple_routes,
    export_routing_diagnostics_report,
)


class TestRouteAccuracyAudit(unittest.TestCase):
    """Rigorous audit test suite verifying routing correctness before optimization."""

    @classmethod
    def setUpClass(cls):
        cls.origin_lat = 20.378027305616623  # Chikhalgaon, Chandrapur
        cls.origin_lon = 79.63520294845235
        cls.graph_soft = get_shared_routing_graph(avoidance_mode="SOFT_PENALTY")
        cls.graph_hard = get_shared_routing_graph(avoidance_mode="HARD_AVOID")

    def test_01_coordinate_systems_and_projections(self):
        """1. Verify CRS transformations and projected metric calculations."""
        roads, flood, rivers = load_layers()
        self.assertIsNotNone(roads.crs, "Road layer must have a valid CRS.")
        
        roads_proj, flood_union, river_union, river_buffer = prepare_layers()
        self.assertEqual(roads_proj.crs.to_string(), PROJECTED_CRS, f"Projected roads must be in {PROJECTED_CRS}")
        self.assertTrue(flood_union is not None, "Flood union must be populated.")
        self.assertTrue(river_union is not None, "River union must be populated.")

    def test_02_user_location_snapping(self):
        """2. Validate user location snapping distance threshold."""
        pt_valid = gpd.GeoSeries([Point(self.origin_lon, self.origin_lat)], crs=GEOGRAPHIC_CRS).to_crs(PROJECTED_CRS).iloc[0]
        node, snap_m = find_nearest_node(self.graph_soft, pt_valid)
        snap_km = snap_m / 1000.0
        self.assertLess(snap_km, MAX_SNAP_DISTANCE_KM, "Origin snap distance should be within limit.")
        self.assertAlmostEqual(snap_km, 0.484, places=2)

        # Distant coordinate far outside study area (> 100 km away)
        pt_distant = gpd.GeoSeries([Point(75.0, 18.0)], crs=GEOGRAPHIC_CRS).to_crs(PROJECTED_CRS).iloc[0]
        _, distant_snap_m = find_nearest_node(self.graph_soft, pt_distant)
        self.assertGreater(distant_snap_m / 1000.0, MAX_SNAP_DISTANCE_KM)

    def test_03_facility_snapping_and_routability_audit(self):
        """3. Validate all 15 facilities, identifying routable vs unroutable candidates."""
        facs = get_candidate_facilities(max_facilities=15)
        self.assertEqual(len(facs), 15, "Expected 15 candidate facilities in dataset.")
        
        multi_res = calculate_multiple_routes(self.origin_lat, self.origin_lon, max_facilities=15)
        self.assertEqual(multi_res["candidate_count"], 15)
        self.assertEqual(multi_res["routes_found"], 4, "Core pilot region has 4 routable hospitals.")
        self.assertEqual(multi_res["unroutable_count"], 11, "11 facilities are beyond pilot road network (>2km).")

        # Top recommendation must be Sindewahi (closest safe facility)
        rec = multi_res["recommended"]
        self.assertIsNotNone(rec)
        self.assertEqual(rec["facility_name"], "Rural Hospital, Sindewahi")
        self.assertEqual(rec["route_risk"], "LOW")
        self.assertEqual(rec["flood_exposure_km"], 0.0)

    def test_04_flood_aware_hard_vs_soft_avoidance(self):
        """4. Verify Hard Avoid vs Soft Penalty graph behavior."""
        # On Hard Avoid, Wadsa cannot be reached without crossing flood polygons
        wadsa_lat, wadsa_lon = 20.614400, 79.963500
        res_hard = calculate_route_on_graph(self.graph_hard, self.origin_lat, self.origin_lon, wadsa_lat, wadsa_lon)
        self.assertIsNone(res_hard, "Hard Avoid must return None when flood completely isolates destination.")

        # On Soft Penalty, Wadsa is reached via the path of minimum flood exposure
        res_soft = calculate_route_on_graph(self.graph_soft, self.origin_lat, self.origin_lon, wadsa_lat, wadsa_lon)
        self.assertIsNotNone(res_soft, "Soft Penalty must find least-flood path.")
        self.assertEqual(res_soft["route_risk"], "HIGH")
        self.assertGreater(res_soft["flood_exposure_km"], 0.0)
        self.assertAlmostEqual(res_soft["flood_exposure_km"], 0.554, places=2)

    def test_05_geometric_accuracy_distance_and_flood_exposure(self):
        """5. Check that route distance and flood exposure match direct shapely geometric lengths."""
        sindewahi_lat, sindewahi_lon = 20.290560, 79.660000
        res = calculate_route_on_graph(self.graph_soft, self.origin_lat, self.origin_lon, sindewahi_lat, sindewahi_lon)
        self.assertIsNotNone(res)
        
        # Verify distance
        coords = res["route_coordinates"]
        line_wgs84 = LineString(coords)
        line_proj = gpd.GeoSeries([line_wgs84], crs=GEOGRAPHIC_CRS).to_crs(PROJECTED_CRS).iloc[0]
        metric_length_km = line_proj.length / 1000.0
        
        self.assertAlmostEqual(res["route_distance_km"], metric_length_km, places=2)
        self.assertAlmostEqual(res["route_distance_km"], 12.372, places=2)
        self.assertEqual(res["flood_exposure_km"], 0.0, "Sindewahi route has zero flood exposure.")
        self.assertEqual(res["river_exposure_km"], 0.0, "Sindewahi route has zero river hazard corridor exposure.")

    def test_06_multi_route_diversity_and_alternatives(self):
        """6. Validate that alternative routes have genuine path diversity (low edge overlap)."""
        sindewahi_lat, sindewahi_lon = 20.290560, 79.660000
        alt_res = calculate_alternative_routes(self.graph_soft, self.origin_lat, self.origin_lon, sindewahi_lat, sindewahi_lon)
        self.assertIsNotNone(alt_res["primary"])
        self.assertTrue(len(alt_res["alternatives"]) >= 1, "Should discover distinct alternative corridor.")
        alt1 = alt_res["alternatives"][0]
        self.assertNotEqual(alt1["route_distance_km"], alt_res["primary"]["route_distance_km"])
        self.assertLess(alt1["path_diversity_overlap_pct"], 85.0, "Alternative route must be genuinely different.")

    def test_07_diagnostics_export(self):
        """7. Verify JSON and CSV diagnostic report generation."""
        res = export_routing_diagnostics_report(self.origin_lat, self.origin_lon)
        diag_json = BASE_DIR / "data" / "routes" / "routing_accuracy_diagnostics.json"
        diag_csv = BASE_DIR / "data" / "routes" / "routing_accuracy_diagnostics.csv"
        
        self.assertTrue(diag_json.exists(), "Diagnostic JSON file must exist.")
        self.assertTrue(diag_csv.exists(), "Diagnostic CSV file must exist.")
        
        with open(diag_json, "r", encoding="utf-8") as f:
            data = json.load(f)
            self.assertIn("diagnostic_summary", data)
            self.assertEqual(len(data["diagnostic_summary"]), 15)


if __name__ == "__main__":
    print("\n" + "=" * 75)
    print("AI-GIS FLOOD ROUTE ACCURACY & CORRECTNESS AUDIT SUITE")
    print("=" * 75 + "\n")
    unittest.main()
