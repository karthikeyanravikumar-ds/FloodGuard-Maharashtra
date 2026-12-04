import math
from pathlib import Path

import geopandas as gpd
import networkx as nx
from shapely.geometry import Point


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

ROAD_FILE = (
    BASE_DIR
    / "data"
    / "external"
    / "road.geojson"
)

FACILITY_FILE = (
    BASE_DIR
    / "data"
    / "shelters"
    / "potential_evacuation_facilities_3districts_final.geojson"
)


# ============================================================
# DISTANCE
# ============================================================

def haversine_km(lat1, lon1, lat2, lon2):

    radius = 6371.0

    lat1 = math.radians(lat1)
    lat2 = math.radians(lat2)

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return (
        2
        * radius
        * math.asin(math.sqrt(a))
    )


# ============================================================
# LOAD ROAD NETWORK
# ============================================================

def load_roads():

    if not ROAD_FILE.exists():
        raise FileNotFoundError(
            f"Road file not found:\n{ROAD_FILE}"
        )

    roads = gpd.read_file(ROAD_FILE)

    if roads.empty:
        raise ValueError(
            "Road GeoJSON is empty."
        )

    return roads


# ============================================================
# CREATE ROAD GRAPH
# ============================================================

def build_road_graph():

    roads = load_roads()

    graph = nx.Graph()

    for _, row in roads.iterrows():

        geometry = row.geometry

        if geometry is None:
            continue

        # Handle LineString
        if geometry.geom_type == "LineString":

            coordinates = list(
                geometry.coords
            )

            for i in range(
                len(coordinates) - 1
            ):

                p1 = coordinates[i]
                p2 = coordinates[i + 1]

                lon1, lat1 = p1[:2]
                lon2, lat2 = p2[:2]

                distance = haversine_km(
                    lat1,
                    lon1,
                    lat2,
                    lon2
                )

                graph.add_edge(
                    (lon1, lat1),
                    (lon2, lat2),
                    distance_km=distance
                )

        # Handle MultiLineString
        elif geometry.geom_type == "MultiLineString":

            for line in geometry.geoms:

                coordinates = list(
                    line.coords
                )

                for i in range(
                    len(coordinates) - 1
                ):

                    p1 = coordinates[i]
                    p2 = coordinates[i + 1]

                    lon1, lat1 = p1[:2]
                    lon2, lat2 = p2[:2]

                    distance = haversine_km(
                        lat1,
                        lon1,
                        lat2,
                        lon2
                    )

                    graph.add_edge(
                        (lon1, lat1),
                        (lon2, lat2),
                        distance_km=distance
                    )

    return graph


# ============================================================
# NEAREST ROAD NODE
# ============================================================

def nearest_node(
    graph,
    latitude,
    longitude
):

    best_node = None
    best_distance = float("inf")

    for node in graph.nodes:

        node_lon, node_lat = node

        distance = haversine_km(
            latitude,
            longitude,
            node_lat,
            node_lon
        )

        if distance < best_distance:

            best_distance = distance
            best_node = node

    return best_node, best_distance


# ============================================================
# SHORTEST ROUTE
# ============================================================

def calculate_route(
    user_lat,
    user_lon,
    destination_lat,
    destination_lon
):

    print("\nBuilding road network...")

    graph = build_road_graph()

    print(
        f"Road nodes: {graph.number_of_nodes()}"
    )

    print(
        f"Road edges: {graph.number_of_edges()}"
    )

    start_node, start_distance = nearest_node(
        graph,
        user_lat,
        user_lon
    )

    destination_node, destination_distance = (
        nearest_node(
            graph,
            destination_lat,
            destination_lon
        )
    )

    if start_node is None:
        return None

    if destination_node is None:
        return None

    try:

        route_nodes = nx.shortest_path(
            graph,
            start_node,
            destination_node,
            weight="distance_km"
        )

    except nx.NetworkXNoPath:

        return None


    # Calculate route distance

    route_distance = 0.0

    for i in range(
        len(route_nodes) - 1
    ):

        edge = graph[
            route_nodes[i]
        ][
            route_nodes[i + 1]
        ]

        route_distance += edge[
            "distance_km"
        ]


    return {
        "route_nodes": route_nodes,
        "route_distance_km": round(
            route_distance,
            3
        ),
        "start_road_distance_km": round(
            start_distance,
            3
        ),
        "destination_road_distance_km": round(
            destination_distance,
            3
        )
    }


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 65)
    print("ROAD ROUTE ENGINE TEST")
    print("=" * 65)

    # Example user location
    USER_LAT = 20.0000
    USER_LON = 79.5000

    # Example facility
    DEST_LAT = 20.15
    DEST_LON = 79.30

    result = calculate_route(
        USER_LAT,
        USER_LON,
        DEST_LAT,
        DEST_LON
    )

    if result is None:

        print(
            "\nNo connected route found."
        )

    else:

        print("\nRoute calculated.")

        print(
            f"Route distance: "
            f"{result['route_distance_km']} km"
        )

        print(
            f"Start road connection: "
            f"{result['start_road_distance_km']} km"
        )

        print(
            f"Destination road connection: "
            f"{result['destination_road_distance_km']} km"
        )

        print(
            f"Route nodes: "
            f"{len(result['route_nodes'])}"
        )