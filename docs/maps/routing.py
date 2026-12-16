import networkx as nx
import numpy as np


def walk_times(graph, reverse_graph, entrances, origins, origin_snap, speed, weight="length"):
    """Shortest time from each origin to any entrance, including both snap distances."""
    destination = object()
    try:
        for entrance in entrances.itertuples():
            graph.add_edge(entrance.node, destination, length=entrance.snap_m)
        distances = nx.single_source_dijkstra_path_length(reverse_graph, destination, weight=weight)
    finally:
        if destination in graph:
            graph.remove_node(destination)

    network_distance = np.array([distances.get(origin, np.nan) for origin in origins])
    return (network_distance + origin_snap) / speed
