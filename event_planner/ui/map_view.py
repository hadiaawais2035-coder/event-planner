"""Interactive OpenStreetMap of the user's position and the matching halls."""

from html import escape

import folium
import streamlit as st
from streamlit_folium import st_folium

from event_planner.models import Hall, HallMatch
from event_planner.ui.components import maps_link, money

MAP_HEIGHT_PX = 460
SINGLE_HALL_ZOOM = 14


def _popup(hall: Hall, extra: str = "") -> folium.Popup:
    body = (f"<b>{escape(hall.name)}</b><br>{escape(hall.area)}<br>{money(hall.price_per_head)} / head"
            f"{extra}<br><a href='{maps_link(hall.name, hall.area)}' target='_blank'>Directions ↗</a>")
    return folium.Popup(body, max_width=240)


def halls_map(matches: list[HallMatch], origin: tuple[float, float], origin_label: str) -> None:
    fmap = folium.Map(location=origin, zoom_start=12, tiles="OpenStreetMap", control_scale=True)
    folium.Marker(origin, tooltip=f"📍 {escape(origin_label)}",
                  icon=folium.Icon(color="blue", icon="user", prefix="fa")).add_to(fmap)
    points = [origin]
    for rank, match in enumerate(matches):
        hall = match.hall
        point = (hall.latitude, hall.longitude)
        points.append(point)
        folium.Marker(
            point,
            tooltip=f"{rank + 1}. {hall.name} · {match.distance_km} km",
            popup=_popup(hall, f"<br>{match.distance_km} km away"),
            icon=folium.Icon(color="orange" if rank == 0 else "darkred", icon="glass", prefix="fa"),
        ).add_to(fmap)
    if len(points) > 1:
        fmap.fit_bounds(points, padding=(30, 30))
    st_folium(fmap, height=MAP_HEIGHT_PX, use_container_width=True, returned_objects=[],
              key="results_map")


def single_hall_map(hall: Hall) -> None:
    point = (hall.latitude, hall.longitude)
    fmap = folium.Map(location=point, zoom_start=SINGLE_HALL_ZOOM, tiles="OpenStreetMap")
    folium.Marker(point, tooltip=hall.name, popup=_popup(hall),
                  icon=folium.Icon(color="darkred", icon="glass", prefix="fa")).add_to(fmap)
    st_folium(fmap, height=280, use_container_width=True, returned_objects=[],
              key=f"hall_map_{hall.slug}")
