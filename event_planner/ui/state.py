"""Per-browser-session state and the admin-decision notifier."""

import streamlit as st

from event_planner.config import STATUS_POLL_SECONDS
from event_planner.services.booking_service import load_bookings

DEFAULTS = {
    "last_search": None,
    "admin_logged_in": False,
    "success_id": None,
    "my_ids": [],
    "seen_status": {},
    "toasts": [],
    "planner_open": False,
    "geo_requested": False,
    "geo_error": None,
    "user_location": None,
}


def init_session_state() -> None:
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value.copy() if isinstance(value, (list, dict)) else value


def show_pending_toasts() -> None:
    for message in st.session_state["toasts"]:
        st.toast(message, icon="🔔")
    st.session_state["toasts"] = []


@st.fragment(run_every=STATUS_POLL_SECONDS)
def status_watcher() -> None:
    """Every few seconds, notice when the admin changed one of this user's bookings."""
    seen = st.session_state["seen_status"]
    changes = [b for b in load_bookings()
               if b["id"] in st.session_state["my_ids"] and seen.get(b["id"]) not in (None, b["status"])]
    if not changes:
        return
    st.session_state["seen_status"] = {**seen, **{b["id"]: b["status"] for b in changes}}
    st.session_state["toasts"] = st.session_state["toasts"] + [
        f"Your booking {b['id']} at {b['hall']} was {b['status'].upper()} by the admin." for b in changes]
    st.rerun()
