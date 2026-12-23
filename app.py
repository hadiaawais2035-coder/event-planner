"""Smart AI Event Planner - entry point.

Run with:  streamlit run app.py
Business logic lives in event_planner/services, pages in event_planner/views,
reusable UI pieces in event_planner/ui and styles in assets/styles.
"""

import logging

import streamlit as st

from event_planner import config
from event_planner.ui.state import init_session_state, show_pending_toasts, status_watcher
from event_planner.ui.styles import inject_styles
from event_planner.views import admin, hall_finder, home, my_bookings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@st.cache_resource
def _warn_default_admin_password() -> None:
    if config.USING_DEFAULT_ADMIN_PASSWORD:
        logging.getLogger(__name__).warning(
            "Using the default admin password. Set ADMIN_ID / ADMIN_PASSWORD before deploying.")


_warn_default_admin_password()

HOME, BOOKINGS, ADMIN = "🏠 Home", "📅 My Bookings", "🛡️ Admin Portal"

st.set_page_config(page_title="Smart AI Event Planner", page_icon="💍", layout="wide",
                   initial_sidebar_state="collapsed")
inject_styles()
init_session_state()

with st.container(key="topbar"):
    nav_left, nav_right = st.columns([1.05, 6.15], gap="small")
    nav_left.markdown('<div class="brand"><span class="brand-mark">♕</span><span class="brand-copy">'
                      '<span>Smart AI</span><span>Event Planner</span></span></div>', unsafe_allow_html=True)
    page = nav_right.radio("Navigation", [HOME, BOOKINGS, ADMIN], horizontal=True,
                           label_visibility="collapsed", key="nav")

if page != HOME:
    st.session_state["planner_open"] = False

show_pending_toasts()
if st.session_state["my_ids"]:
    status_watcher()

if page == HOME:
    (hall_finder if st.session_state["planner_open"] else home).render()
elif page == BOOKINGS:
    my_bookings.render()
else:
    admin.render()
