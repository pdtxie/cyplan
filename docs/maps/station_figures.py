"""Station-scale maps used in the final report."""

import re

import geopandas as gpd
import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import osmnx as ox
from matplotlib.lines import Line2D
from shapely.geometry import box


def routes_within_15_minutes(graph, reverse_graph, entrances, access, access_nodes, walk_speed):
    """Collect the network links from the shortest routes displayed in the close-ups."""
    closeup_nodes = np.unique(access_nodes[access["network_minutes"].le(15).to_numpy()])
    closeup_endpoint = object()
    try:
        for entrance in entrances.itertuples():
            graph.add_edge(entrance.node, closeup_endpoint, length=entrance.snap_m)
        closeup_distances, closeup_paths = nx.single_source_dijkstra(
            reverse_graph, closeup_endpoint, cutoff=15 * walk_speed, weight="length"
        )
    finally:
        if closeup_endpoint in graph:
            graph.remove_node(closeup_endpoint)

    closeup_route_edges = set()
    for origin in closeup_nodes:
        path = closeup_paths[origin]
        for next_node, node in zip(path[1:], path[2:]):
            parallel = graph[node][next_node]
            key = min(parallel, key=lambda key: parallel[key]["length"])
            closeup_route_edges.add((node, next_node, key))
    return closeup_route_edges


def plot_crossings(graph, entrances, closeup_route_edges, crossing_ways, major_road_classes, crs, images):
    """Show mapped crossings and major roads around the two station examples."""
    closeup_streets = ox.graph_to_gdfs(graph, nodes=False)
    closeup_routes = closeup_streets.loc[sorted(closeup_route_edges)]
    closeup_crossings = gpd.GeoSeries(crossing_ways, crs="EPSG:4326").to_crs(crs)

    closeup_locations = {
        "Oakland · 40th Street / Walter Miles Way": (-122.266139, 37.829274),
        "Berkeley · Allston Way": (-122.267791, 37.869440),
    }
    closeup_lon, closeup_lat = zip(*closeup_locations.values())
    closeup_centers = gpd.GeoSeries(
        gpd.points_from_xy(closeup_lon, closeup_lat),
        index=list(closeup_locations), crs="EPSG:4326",
    ).to_crs(crs)

    closeup_fig, closeup_axes = plt.subplots(1, 2, figsize=(10, 5.5))
    for (title, point), ax in zip(closeup_centers.items(), closeup_axes):
        extent = box(point.x - 165, point.y - 165, point.x + 165, point.y + 165)
        local_streets = closeup_streets.clip(extent)
        local_streets.plot(ax=ax, color="#dddddd", linewidth=1)
        road_links = local_streets.loc[local_streets["highway"].map(
            lambda tags: bool(major_road_classes.intersection(tags if isinstance(tags, list) else [tags]))
        )]
        if not road_links.empty:
            road_links.plot(ax=ax, color="#6b6b6b", linewidth=2.3, zorder=2)
        closeup_routes.clip(extent).plot(ax=ax, color="#d0e1f2", linewidth=1.6, alpha=1, zorder=3)
        closeup_crossings.clip(extent).plot(ax=ax, color="#0d57a1", linewidth=2, zorder=4)

        local_entrances = entrances.clip(extent)
        if not local_entrances.empty:
            local_entrances.plot(ax=ax, color="#222222", marker="D", markersize=13, zorder=5)

        ax.set_title(title, fontsize=10)
        ax.set(xlim=(extent.bounds[0], extent.bounds[2]), ylim=(extent.bounds[1], extent.bounds[3]))
        scale_x, scale_y = extent.bounds[0] + 14, extent.bounds[1] + 14
        ax.plot([scale_x, scale_x + 50], [scale_y, scale_y], color="#222222", linewidth=1.6)
        ax.text(scale_x + 25, scale_y + 5, "50 m", ha="center", va="bottom", fontsize=8)
        ax.set_axis_off()

    closeup_fig.legend(
        handles=[Line2D([0], [0], color="#dddddd", label="Walking network"),
                 Line2D([0], [0], color="#6b6b6b", linewidth=2.3, label="Major road"),
                 Line2D([0], [0], color="#d0e1f2", linewidth=1.6, alpha=1, label="Modeled walk to BART"),
                 Line2D([0], [0], color="#0d57a1", linewidth=2, label="Mapped crossing"),
                 Line2D([0], [0], color="#222222", marker="D", markersize=4, linestyle="None", label="BART entrance")],
        loc="lower center", ncol=3, frameon=False, fontsize=9
    )
    closeup_fig.subplots_adjust(left=.025, right=.975, top=.92, bottom=.12, wspace=.075)
    closeup_fig.savefig(images / "crossing-closeups.png", dpi=170)
    return closeup_fig


def plot_downtown_entrances(graph, entrances, folder, ns, images):
    """Show the Downtown Berkeley entrance locations from the BART KML."""
    downtown_entrances = entrances.loc[entrances["station"].eq("Downtown Berkeley")]
    west, south, east, north = downtown_entrances.total_bounds
    downtown_extent = box(west - 78, south - 35, east + 78, north + 35)
    downtown_streets = ox.graph_to_gdfs(graph, nodes=False).clip(downtown_extent)

    entrance_fig, entrance_ax = plt.subplots(figsize=(6, 6))
    downtown_streets.plot(ax=entrance_ax, color="#d6d6d6", linewidth=1.1)
    downtown_entrances.plot(ax=entrance_ax, color="#2171b5", markersize=108,
                            edgecolor="#969696", linewidth=1.1, zorder=4)
    downtown_label_styles = {
        "A1": ("Addison east", 11),
        "B1": ("Addison west", -11),
        "B3": ("BART Plaza", -11),
        "A2": ("Allston east", 11),
        "B4": ("Allston west", -11),
    }
    downtown_label_points = {}
    for place in folder.findall("k:Placemark", ns):
        description = place.findtext("k:description", namespaces=ns) or ""
        if re.search(r"\bplace_DBRK\b", description):
            name = place.findtext("k:name", namespaces=ns)
            coordinates = place.findtext(".//k:Point/k:coordinates", namespaces=ns)
            lon, lat = map(float, coordinates.strip().split(",")[:2])
            downtown_label_points[lon, lat] = downtown_label_styles.get(name.split()[0])

    for entrance in downtown_entrances.itertuples():
        label_style = downtown_label_points.get((entrance.lon, entrance.lat))
        if label_style is None:
            continue
        label, offset = label_style
        entrance_ax.annotate(label, (entrance.geometry.x, entrance.geometry.y), xytext=(offset, 0),
                             textcoords="offset points", ha="left" if offset > 0 else "right",
                             va="center", fontsize=9, color="#242424",
                             path_effects=[path_effects.withStroke(linewidth=2.5, foreground="white")])

    left, bottom, right, top = downtown_extent.bounds
    entrance_ax.set(xlim=(left, right), ylim=(bottom, top))
    entrance_ax.set_axis_off()
    entrance_ax.set_title("Downtown Berkeley BART", loc="left", fontsize=11, pad=7)
    entrance_fig.tight_layout(pad=0)
    entrance_fig.savefig(images / "downtown-berkeley-entrances.png", dpi=190, bbox_inches="tight")
    return entrance_fig
