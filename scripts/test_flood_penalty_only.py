import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import networkx as nx
from shapely.geometry import LineString, Point
from src.flood_route_engine import (
    prepare_layers,
    get_flood_risk,
    get_river_risk,
)


def build_penalty_only_graph():
    roads, flood_union, river_union = prepare_layers()

    graph = nx.Graph()

    for _, row in roads.iterrows():

        geometry = row.geometry

        if geometry is None or geometry.is_empty:
            continue

        if geometry.geom_type != "LineString":
            continue

        coords = list(geometry.coords)

        for i in range(len(coords) - 1):

            p1 = coords[i]
            p2 = coords[i + 1]

            edge_geometry = LineString([p1, p2])

            distance_km = edge_geometry.length / 1000

            flood = get_flood_risk(
                edge_geometry,
                flood_union
            )

            river = get_river_risk(
                edge_geometry,
                river_union
            )

            # IMPORTANT:
            # Do NOT remove flood-intersecting roads.
            flood_penalty = (
                100.0
                if flood["blocked"]
                else flood["penalty"]
            )

            weighted_cost = (
                distance_km
                * (
                    1.0
                    + flood_penalty
                    + river["penalty"]
                )
            )

            graph.add_edge(
                p1,
                p2,
                distance_km=distance_km,
                weighted_cost=weighted_cost,
                flood_status=flood["status"],
                flood_distance_m=flood["distance_m"],
                river_status=river["status"],
                river_distance_m=river["distance_m"],
            )

    return graph


if __name__ == "__main__":

    print("=" * 70)
    print("FLOOD PENALTY-ONLY GRAPH TEST")
    print("=" * 70)

    graph = build_penalty_only_graph()

    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())

    components = list(
        nx.connected_components(
            graph.to_undirected()
        )
    )

    sizes = sorted(
        [len(c) for c in components],
        reverse=True
    )

    print("Components:", len(components))
    print("Largest components:", sizes[:10])