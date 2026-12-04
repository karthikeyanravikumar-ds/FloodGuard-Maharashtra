from pathlib import Path
import geopandas as gpd
import networkx as nx
from shapely.geometry import Point
from shapely.ops import nearest_points
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


from src.flood_route_engine import FloodRouteEngine


BASE_DIR = Path(__file__).resolve().parents[1]

ROAD_FILE = BASE_DIR / "data" / "external" / "road.geojson"

ORIGIN = "Chikhalgaon"
DESTINATION = "Rural Hospital Wadsa"


def graph_components(graph):
    undirected = graph.to_undirected()

    components = list(
        nx.connected_components(undirected)
    )

    sizes = sorted(
        [len(component) for component in components],
        reverse=True,
    )

    return components, sizes


def nearest_road_node(
    graph,
    point,
):
    """
    Find the graph node closest to a projected point.
    """

    best_node = None
    best_distance = float("inf")

    for node, data in graph.nodes(data=True):

        x = data.get("x")
        y = data.get("y")

        if x is None or y is None:
            continue

        dx = x - point.x
        dy = y - point.y

        distance = (dx * dx + dy * dy) ** 0.5

        if distance < best_distance:
            best_distance = distance
            best_node = node

    return best_node, best_distance


def main():

    print("=" * 75)
    print("FLOOD GRAPH vs ORIGINAL ROAD GRAPH DIAGNOSTIC")
    print("=" * 75)

    engine = FloodRouteEngine()

    flood_graph = engine.graph

    # ---------------------------------------------------------------
    # FLOOD-AWARE GRAPH
    # ---------------------------------------------------------------

    flood_components, flood_sizes = graph_components(
        flood_graph
    )

    print("\nFLOOD-AWARE GRAPH")
    print(
        "Nodes:",
        len(flood_graph.nodes),
    )
    print(
        "Edges:",
        len(flood_graph.edges),
    )
    print(
        "Components:",
        len(flood_components),
    )
    print(
        "Largest:",
        flood_sizes[:10],
    )

    # ---------------------------------------------------------------
    # ROAD LAYER
    # ---------------------------------------------------------------

    print("\nLoading original roads...")

    roads = gpd.read_file(
        ROAD_FILE
    )

    roads = roads[
        roads.geometry.notna()
        & ~roads.geometry.is_empty
    ].copy()

    roads = roads.to_crs(
        "EPSG:32644"
    )

    print(
        "Road features:",
        len(roads),
    )

    # ---------------------------------------------------------------
    # REBUILD SIMPLE ORIGINAL GRAPH
    # ---------------------------------------------------------------

    print(
        "\nBuilding original road graph "
        "without flood blocking..."
    )

    original = nx.Graph()

    for idx, row in roads.iterrows():

        geometry = row.geometry

        if geometry.geom_type == "MultiLineString":

            lines = list(
                geometry.geoms
            )

        elif geometry.geom_type == "LineString":

            lines = [geometry]

        else:

            continue

        for line in lines:

            coords = list(
                line.coords
            )

            for a, b in zip(
                coords[:-1],
                coords[1:],
            ):

                node_a = (
                    round(a[0], 3),
                    round(a[1], 3),
                )

                node_b = (
                    round(b[0], 3),
                    round(b[1], 3),
                )

                if node_a == node_b:
                    continue

                distance = (
                    (a[0] - b[0]) ** 2
                    +
                    (a[1] - b[1]) ** 2
                ) ** 0.5

                original.add_edge(
                    node_a,
                    node_b,
                    weight=distance,
                )

    original_components, original_sizes = (
        graph_components(
            original
        )
    )

    print("\nORIGINAL ROAD GRAPH")

    print(
        "Nodes:",
        len(original.nodes),
    )

    print(
        "Edges:",
        len(original.edges),
    )

    print(
        "Components:",
        len(original_components),
    )

    print(
        "Largest components:",
        original_sizes[:10],
    )

    # ---------------------------------------------------------------
    # FLOOD GRAPH COMPONENT CHECK
    # ---------------------------------------------------------------

    print("\n" + "=" * 75)
    print("INTERPRETATION")
    print("=" * 75)

    print(
        f"""
Flood-aware graph:
    {len(flood_components)} components

Original road graph:
    {len(original_components)} components

Flood-aware largest component:
    {flood_sizes[0]}

Flood-aware second component:
    {flood_sizes[1] if len(flood_sizes) > 1 else 0}

Flood-blocked edges reported by engine:
    799
"""
    )

    print(
        """
If the original graph has approximately the same
two-major-component structure, the fragmentation
already exists in the road dataset.

If the original graph is mostly one connected
component but the flood-aware graph becomes
fragmented, then flood-edge removal is creating
the route disconnection.

That distinction determines the correct fix.
"""
    )


if __name__ == "__main__":
    main()