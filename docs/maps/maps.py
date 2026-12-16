from base64 import b64encode
from functools import lru_cache
import json
from pathlib import Path
import re

import plotly.graph_objects as go
from plotly.colors import sample_colorscale

# Plotly kernels from before the MapLibre trace types use the Mapbox equivalents.
if hasattr(go, "Scattermap"):
    station_trace = go.Scattermap
    block_group_trace = go.Choroplethmap
    map_layout_key = "map"
else:
    station_trace = go.Scattermapbox
    block_group_trace = go.Choroplethmapbox
    map_layout_key = "mapbox"

SOURCES = ("Data: BART station entrances (bart.gov); ACS 2020-2024 5-year B25044/B01003; "
           "TIGER 2024 block groups; OpenStreetMap via BBBike.")

HOVER_COLUMNS = ["station", "walk_minutes", "population", "no_vehicle_pct"]
HOVER = ("<b>%{customdata[0]}</b> (nearest station)<br>"
         "Walk time: %{customdata[1]:.1f} min<br>"
         "Population: %{customdata[2]:,.0f}<br>"
         "Households with no vehicle: %{customdata[3]:.1f}%"
         "<extra></extra>")


@lru_cache(maxsize=1)
def inter_font_style():
    """Embed the site font in notebook outputs and standalone maps."""
    font = Path(__file__).resolve().parents[1] / "fonts" / "inter.woff2"
    encoded = b64encode(font.read_bytes()).decode("ascii")
    return ("<style>@font-face{font-family:Inter; font-weight:100 900; "
            f"src:url(data:font/woff2;base64,{encoded}) format('woff2');}}</style>")


def prepare(study):
    data = study[["GEOID", *HOVER_COLUMNS[:3], "density_per_km2", "households",
                  "no_vehicle_households", "geometry"]].copy()
    data["no_vehicle_pct"] = 100 * data["no_vehicle_households"] / data["households"]
    data["geometry"] = data.geometry.simplify(10)
    data = data.to_crs("EPSG:4326")
    geojson = data.set_index("GEOID").geometry.__geo_interface__
    return data, geojson


def polygons(data, geojson, **style):
    return block_group_trace(
        geojson=geojson,
        locations=data["GEOID"],
        customdata=data[HOVER_COLUMNS],
        hovertemplate=HOVER,
        marker_line_width=0.3,
        marker_line_color="white",
        **style,
    )


def stations_layer(entrances):
    points = entrances.to_crs("EPSG:4326")
    return station_trace(
        lat=points.geometry.y,
        lon=points.geometry.x,
        mode="markers",
        marker={"size": 8, "color": "black"},
        text=points["station"],
        hovertemplate="%{text} entrance<extra></extra>",
        name="BART station entrance",
    )


def finish(fig, data, title, caption, path, top=60):
    west, south, east, north = data.total_bounds
    map_layout = {"style": "carto-positron", "zoom": 11.2,
                  "center": {"lat": (south + north) / 2, "lon": (west + east) / 2}}
    fig.update_layout(
        title={"text": title, "x": 0.01},
        font={"family": "Inter, sans-serif", "weight": 400},
        margin={"l": 10, "r": 10, "t": top, "b": 90},
        height=750,
        **{map_layout_key: map_layout},
    )
    fig.add_annotation(text=f"{caption}<br>{SOURCES}", xref="paper", yref="paper",
                       x=0, y=0, yshift=-10, xanchor="left", yanchor="top",
                       align="left", showarrow=False, font={"size": 11})
    path.parent.mkdir(parents=True, exist_ok=True)
    html = fig.to_html(include_plotlyjs="cdn")
    path.write_text(html.replace("<head>", f"<head>\n{inter_font_style()}", 1), encoding="utf-8")
    return fig


def update_map_data(path, payload):
    """Refresh the Python-generated data in a published HTML map."""
    template = path.read_text(encoding="utf-8")
    pattern = r'(<script\b(?=[^>]*\bid="map-data")(?=[^>]*\btype="application/json")[^>]*>).*?(</script>)'
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    html, count = re.subn(pattern, lambda match: match[1] + data + match[2], template, flags=re.DOTALL)
    if count != 1:
        raise ValueError(f"Expected one map-data script in {path}")
    if html != template:
        path.write_text(html, encoding="utf-8")


def publish_indicators(cutoff_figure, indicator_figure, directory):
    """Export the notebook's Plotly traces to the report's standalone map frames."""
    cutoff = json.loads(cutoff_figure.to_json())
    indicators = json.loads(indicator_figure.to_json())

    def polygons_for_site(trace):
        trace.pop("geojson")
        trace.pop("colorbar", None)
        trace.update(type="choroplethmap", showscale=False, showlegend=False, visible=True)
        trace["marker"]["line"]["color"] = "#969696"
        return trace

    cutoff_frames = {}
    for frame in cutoff["frames"]:
        layers = [polygons_for_site(trace) for trace in frame["data"]]
        for layer, color in zip(layers, ("#0d57a1", "#d0e1f2")):
            layer["colorscale"] = [[0, color], [1, color]]
        cutoff_frames[frame["name"]] = layers

    stations = cutoff["data"][-1]
    stations["type"] = "scattermap"
    update_map_data(directory / "walking-cutoff.html", {
        "geojson": cutoff["data"][0]["geojson"],
        "stations": stations,
        "center": cutoff["layout"][map_layout_key]["center"],
        "cutoffs": cutoff_frames,
    })

    geojson = indicators["data"][0]["geojson"]
    layers = {
        key: polygons_for_site(trace)
        for key, trace in zip(("walk", "vehicles", "density"), indicators["data"])
    }
    walk_colors = sample_colorscale("Blues_r", 9)
    layers["walk"]["colorscale"] = [
        [stop / 9, color] for i, color in enumerate(walk_colors) for stop in (i, i + 1)
    ]
    continuous_colors = [[i / 8, color] for i, color in enumerate(sample_colorscale("Blues", 9))]
    layers["vehicles"]["colorscale"] = continuous_colors
    layers["density"]["colorscale"] = continuous_colors
    layers["density"]["hovertemplate"] = layers["density"]["hovertemplate"].replace(
        "<extra></extra>", "<br>Residents per km²: %{z:,.0f}<extra></extra>"
    )
    update_map_data(directory / "indicator-map.html", {
        "geojson": geojson,
        "stations": stations,
        "center": indicators["layout"][map_layout_key]["center"],
        "indicators": layers,
    })
