import plotly.graph_objects as go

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
        margin={"l": 10, "r": 10, "t": top, "b": 90},
        height=750,
        **{map_layout_key: map_layout},
    )
    fig.add_annotation(text=f"{caption}<br>{SOURCES}", xref="paper", yref="paper",
                       x=0, y=0, yshift=-10, xanchor="left", yanchor="top",
                       align="left", showarrow=False, font={"size": 11})
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(path, include_plotlyjs="cdn")
    return fig
