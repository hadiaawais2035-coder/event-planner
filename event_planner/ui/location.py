"""Where is the user? Browser GPS (with permission) or a manually chosen area."""

from html import escape

import streamlit as st

from event_planner.config import LAHORE_CENTER
from event_planner.data.halls import AREA_COORDINATES
from event_planner.services.geo import is_valid_coordinate

MANUAL_PROMPT = "— Choose your area —"
GPS_LABEL = "your location"


def _read_browser_location() -> None:
    """Ask the browser for GPS; the result arrives on a later rerun."""
    from streamlit_js_eval import get_geolocation  # lazy: only loaded when asked

    result = get_geolocation(component_key="geo_request")
    if result is None:
        st.info("📡 Waiting for your browser… please click **Allow** on the location prompt.")
        return
    st.session_state["geo_requested"] = False
    coords = (result or {}).get("coords") if isinstance(result, dict) else None
    if not coords:
        message = (result or {}).get("error", {}).get("message", "permission denied")
        st.session_state["geo_error"] = f"Could not get your location ({message}). Choose your area instead."
        return
    lat, lon = float(coords["latitude"]), float(coords["longitude"])
    if not is_valid_coordinate(lat, lon):
        st.session_state["geo_error"] = "Your browser returned an invalid location."
        return
    st.session_state["user_location"] = {"lat": lat, "lon": lon, "label": GPS_LABEL,
                                         "accuracy_m": int(coords.get("accuracy") or 0)}
    st.session_state["geo_error"] = None
    st.rerun()


def location_picker() -> tuple[tuple[float, float], str]:
    """Renders the location controls; returns ((lat, lon), human label)."""
    gps_col, area_col = st.columns([1, 1.4])
    if gps_col.button("📍 Use my current location", key="btn_gps", width="stretch"):
        st.session_state["geo_requested"] = True
        st.session_state["geo_error"] = None
    area = area_col.selectbox("Or choose your area", [MANUAL_PROMPT] + sorted(AREA_COORDINATES),
                              key="in_area", label_visibility="collapsed")

    if st.session_state.get("geo_requested"):
        _read_browser_location()
    if st.session_state.get("geo_error"):
        st.warning(st.session_state["geo_error"])

    # A manually chosen area always wins (user may be planning from elsewhere).
    if area != MANUAL_PROMPT:
        lat, lon = AREA_COORDINATES[area]
        return (lat, lon), area
    saved = st.session_state.get("user_location")
    if saved:
        return (saved["lat"], saved["lon"]), GPS_LABEL
    return LAHORE_CENTER, "Lahore city centre"


def location_summary_html(label: str, origin: tuple[float, float]) -> str:
    if label == "Lahore city centre":
        return ('<div class="loc-box">📍 Distances are measured from <b>Lahore city centre</b>. '
                'Tap <b>Use my current location</b> or pick your area to see halls nearest to you.</div>')
    return (f'<div class="loc-box">📍 Showing halls nearest to <b>{escape(label)}</b> '
            f'({origin[0]:.4f}, {origin[1]:.4f}).</div>')
