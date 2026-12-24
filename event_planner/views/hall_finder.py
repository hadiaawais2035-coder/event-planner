"""Hall search: location-aware, date/shift-aware, with list + map results."""

from datetime import date

import streamlit as st

from event_planner import config
from event_planner.models import HallMatch
from event_planner.services import booking_service, photo_service, review_service
from event_planner.services.hall_service import all_halls, budget_plan, search_halls
from event_planner.ui import location
from event_planner.ui.components import hall_card_html, money, photo_placeholder_html, success_html
from event_planner.ui.dialogs import booking_dialog, hall_details_dialog
from event_planner.ui.map_view import halls_map

DISTANCE_CHOICES_KM = (5, 10, 15, 20, 30, 50, 100)
DEFAULT_DISTANCE_KM = 20
ANY_SHIFT = "Any shift"

HOW_IT_WORKS = (
    ("📍", "1. Share Location", "Use GPS or pick your area — names are optional"),
    ("🤖", "2. AI Finds Halls", "Nearest halls that fit your budget, guests and date"),
    ("✅", "3. Book and Track", "Pick a free date & shift and see the admin's decision"),
)

FOOTER_HTML = """
<div class="site-footer">
  <div class="footer-title">About Smart AI Event Planner</div>
  <div class="footer-copy"><strong>Smart AI Event Planner</strong> helps you find a suitable marriage hall in
  Lahore. Enter your budget and guest count, share your location, and explore the nearest matching venues
  on a map. Pick a free date and shift, send a booking request, and track the admin's decision.</div>
  <div class="footer-note">Disclaimer: Hall rates, facilities, capacity and map pins may be estimated or based on
  available listings. Please confirm all details and availability directly with the venue before booking.</div>
</div>
"""


def _header() -> None:
    if st.button("← Back to Home", key="planner_back_home"):
        st.session_state["planner_open"] = False
        st.rerun()
    st.markdown(
        '<div class="hero"><div class="hero-title"><span class="float"></span> Plan Your Perfect Event</div>'
        '<div class="hero-sub">Tell us your budget and guests. Our AI agent finds the nearest marriage halls '
        'that fit, shows them on a map, and plans your budget.</div>'
        f'<span class="chip">🏛️ {len(all_halls())} halls</span><span class="chip">📍 Nearest to you</span>'
        '<span class="chip">🗺️ Live map</span><span class="chip">📅 Date & shift calendar</span></div>',
        unsafe_allow_html=True)
    if st.session_state["success_id"] is not None:
        st.markdown(success_html(st.session_state["success_id"]), unsafe_allow_html=True)
        st.session_state["success_id"] = None
    for col, (icon, title, text) in zip(st.columns(3), HOW_IT_WORKS):
        col.markdown(f'<div class="how"><div class="how-icon">{icon}</div><div class="how-title">{title}</div>'
                     f'<div class="how-text">{text}</div></div>', unsafe_allow_html=True)


def _search_form() -> tuple[tuple[float, float], str]:
    """Renders the form; stores submitted criteria in session state. Returns the live origin."""
    _, middle, _ = st.columns([1, 4, 1])
    with middle, st.container(key="form_card"):
        st.markdown('<div class="form-title">🤖 AI Event Manager</div>'
                    '<div class="form-sub">Share your event details below — your name is optional. '
                    'We will instantly match the nearest halls to your budget, guests and date.</div>',
                    unsafe_allow_html=True)
        origin, origin_label = location.location_picker()
        st.markdown(location.location_summary_html(origin_label, origin), unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        name = c1.text_input("Your Name (optional)", placeholder="e.g. Ali Khan", key="in_name")
        budget = c2.number_input("Total Budget (Rs.)", min_value=50000, value=800000, step=50000, key="in_budget")
        c3, c4 = st.columns(2)
        guests = c3.number_input("Number of Guests", min_value=10, value=250, step=10, key="in_guests")
        max_km = c4.select_slider("Maximum distance from you (km)", DISTANCE_CHOICES_KM,
                                  value=DEFAULT_DISTANCE_KM, key="in_km")
        c5, c6 = st.columns(2)
        want_date = c5.checkbox("I have an event date in mind", key="in_has_date")
        event_date = c5.date_input("Event date", min_value=date.today(), key="in_date", disabled=not want_date)
        shift = c6.selectbox("Shift", (ANY_SHIFT,) + config.SHIFTS, key="in_shift", disabled=not want_date)
        only_listed = st.checkbox("Only halls with a listed rate (not estimated)", key="in_only")
        if st.button("🔍 Find My Perfect Hall", width="stretch", key="btn_search"):
            st.session_state["last_search"] = {
                "name": name.strip(), "budget": int(budget), "guests": int(guests), "max_km": max_km,
                "event_date": event_date if want_date else None,
                "shift": shift if want_date else ANY_SHIFT, "only_listed": only_listed,
            }
    return origin, origin_label


def _unavailable(search: dict) -> frozenset[str]:
    if search["event_date"] is None:
        return frozenset()
    bookings = booking_service.load_bookings()
    day = search["event_date"].isoformat()
    if search["shift"] != ANY_SHIFT:
        return booking_service.halls_unavailable_on(bookings, day, search["shift"])
    # "Any shift": hide only halls where every shift is taken.
    per_shift = [booking_service.halls_unavailable_on(bookings, day, s) for s in config.SHIFTS]
    return frozenset.intersection(*per_shift)


def _result_row(match: HallMatch, rank: int, search: dict, summaries: dict, distance_label: str) -> None:
    hall = match.hall
    photo_col, card_col = st.columns([1, 3.2])
    with photo_col:
        photos = photo_service.list_photos(hall.slug)
        if not photos:
            photos = list(photo_service.default_photos(hall.slug))
        if photos:
            st.image(str(photos[0]), width="stretch")
        else:
            st.markdown(photo_placeholder_html(hall.name), unsafe_allow_html=True)
    with card_col:
        st.markdown(hall_card_html(match, rank, search["budget"], summaries.get(hall.name), distance_label),
                    unsafe_allow_html=True)
        b1, b2, _ = st.columns([1, 1, 2])
        if b1.button("📅 Book Now", key=f"book_{hall.slug}", width="stretch"):
            shift = search["shift"] if search["shift"] != ANY_SHIFT else None
            booking_dialog(match, search["guests"], search["name"], search["event_date"], shift)
        if b2.button("🔎 Details & reviews", key=f"details_{hall.slug}", width="stretch"):
            hall_details_dialog(match)


def _results(search: dict, origin: tuple[float, float], origin_label: str) -> None:
    matches = search_halls(search["budget"], search["guests"], origin, search["max_km"],
                           search["only_listed"], _unavailable(search))
    greeting = f"Hello {search['name']}! " if search["name"] else ""
    when = (f" on {search['event_date']:%d %b %Y} ({search['shift']})" if search["event_date"] else "")
    st.success(f"{greeting}{len(matches)} halls within {search['max_km']} km of {origin_label} for "
               f"{search['guests']} guests and a budget of {money(search['budget'])}{when}.")
    st.caption("⚠️ Rates are online listed starting prices. Items marked 'estimated' are approximations. "
               "Map pins show the hall's area. Please confirm details with the hall before booking.")
    summaries = review_service.rating_summaries(review_service.load_reviews())
    distance_label = "from you" if origin_label == location.GPS_LABEL else f"from {origin_label}"

    results_col, plan_col = st.columns([2.2, 1])
    with results_col:
        # A toggle (not st.tabs): Leaflet maps drawn inside a hidden tab get the wrong size.
        list_label, map_label = f"🏛️ Halls ({len(matches)})", "🗺️ Map"
        view = st.segmented_control("View", [list_label, map_label], default=list_label,
                                    key="results_view", label_visibility="collapsed")
        if view == map_label:
            halls_map(matches, origin, origin_label)
        else:
            if not matches:
                st.error("No hall found. Increase your budget or distance, or try another date.")
            for rank, match in enumerate(matches):
                _result_row(match, rank, search, summaries, distance_label)
    with plan_col:
        st.markdown('<div class="section">💰 AI Budget Plan</div>', unsafe_allow_html=True)
        rows = "".join(f'<div class="plan-row"><span>{item}</span><span>{money(amount)}</span></div>'
                       f'<div class="bar-bg"><div class="bar" style="width:{pct}%"></div></div>'
                       for item, pct, amount in budget_plan(search["budget"]))
        st.markdown(f'<div class="plan">{rows}</div>', unsafe_allow_html=True)


def render() -> None:
    _header()
    origin, origin_label = _search_form()
    search = st.session_state["last_search"]
    if search is not None:
        _results(search, origin, origin_label)
    st.markdown(FOOTER_HTML, unsafe_allow_html=True)
