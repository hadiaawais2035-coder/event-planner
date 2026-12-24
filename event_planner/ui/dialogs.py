"""Modal dialogs: hall details (photos, reviews, calendar, map) and booking."""

from datetime import date

import streamlit as st

from event_planner import config
from event_planner.models import HallMatch
from event_planner.services import booking_service, photo_service, review_service
from event_planner.services.booking_service import BookingError
from event_planner.ui.components import (availability_calendar_html, money, photo_placeholder_html,
                                         rating_html, review_html)
from event_planner.ui.map_view import single_hall_map

MONTHS_AHEAD = 12


def _upcoming_months(count: int) -> list[tuple[int, int]]:
    today = date.today()
    return [((today.month - 1 + i) // 12 + today.year, (today.month - 1 + i) % 12 + 1) for i in range(count)]


def availability_section(hall_name: str, key: str) -> None:
    months = _upcoming_months(MONTHS_AHEAD)
    year, month = st.selectbox("Month", months, key=f"cal_{key}",
                               format_func=lambda ym: date(ym[0], ym[1], 1).strftime("%B %Y"))
    slots = booking_service.booked_slots(booking_service.load_bookings(), hall_name)
    st.markdown(availability_calendar_html(year, month, slots), unsafe_allow_html=True)


def _photos_section(slug: str, name: str) -> None:
    photos = photo_service.list_photos(slug)
    if not photos:
        photos = list(photo_service.default_photos(slug))
    if not photos:
        st.markdown(photo_placeholder_html(name), unsafe_allow_html=True)
        st.caption("No photos uploaded for this hall yet.")
        return
    cols = st.columns(min(3, len(photos)))
    for i, photo in enumerate(photos):
        cols[i % len(cols)].image(str(photo), width="stretch")


@st.dialog("🏛️ Hall Details", width="large")
def hall_details_dialog(match: HallMatch) -> None:
    hall = match.hall
    reviews = review_service.reviews_for_hall(review_service.load_reviews(), hall.name)
    summary = review_service.rating_summaries(reviews).get(hall.name)
    st.markdown(f"### {hall.name}")
    st.markdown(f"📍 {hall.area} · 🚗 {match.distance_km} km · 👥 up to {hall.capacity} guests · "
                f"{money(hall.price_per_head)} per head &nbsp; {rating_html(summary)}", unsafe_allow_html=True)
    # Toggle instead of st.tabs so the Leaflet map is never drawn while hidden.
    sections = ["📷 Photos", f"⭐ Reviews ({len(reviews)})", "📅 Availability", "🗺️ Location"]
    section = st.segmented_control("Section", sections, default=sections[0], key=f"sec_{hall.slug}",
                                   label_visibility="collapsed") or sections[0]
    if section == sections[0]:
        _photos_section(hall.slug, hall.name)
    elif section == sections[1]:
        if not reviews:
            st.info("No reviews yet. Reviews can only be written by customers whose booking "
                    "was confirmed, so every review here is from a real booking.")
        for review in reviews:
            st.markdown(review_html(review), unsafe_allow_html=True)
    elif section == sections[2]:
        availability_section(hall.name, hall.slug)
    else:
        single_hall_map(hall)
        st.caption("Pin shows the approximate area. Use 'Open in Google Maps' on the card for the exact venue.")


@st.dialog("📅 Book Your Hall", width="large")
def booking_dialog(match: HallMatch, guests: int, default_name: str,
                   default_date: date | None, default_shift: str | None) -> None:
    hall = match.hall
    st.markdown(f"**{hall.name}** · {hall.area} · {match.distance_km} km away")
    left, right = st.columns([1, 1.1])
    with left:
        event_date = st.date_input("Event Date", value=default_date or date.today(), min_value=date.today(),
                                   key="bk_date")
        shift_index = config.SHIFTS.index(default_shift) if default_shift in config.SHIFTS else 0
        shift = st.radio("Shift", config.SHIFTS, index=shift_index, horizontal=True, key="bk_shift")
        taken = booking_service.is_slot_taken(booking_service.load_bookings(), hall.name,
                                              event_date.isoformat(), shift)
        if taken:
            st.error("❌ This date and shift is already booked. Please pick another one (see the calendar).")
        else:
            st.success("✅ This date and shift is available.")
        name = st.text_input("Full Name", value=default_name, key="bk_name")
        phone = st.text_input("Phone Number", placeholder="03XX XXXXXXX", key="bk_phone")
        event_type = st.selectbox("Event Type", config.EVENT_TYPES, key="bk_type")
        notes = st.text_area("Special Requests (optional)", key="bk_notes", max_chars=500)
        st.write(f"Estimated total: **{money(match.total_cost)}** for {guests} guests")
        submit = st.button("✅ Confirm Booking Request", width="stretch", disabled=taken,
                           type="primary", key="bk_submit")
    with right:
        st.markdown("**Availability**")
        availability_section(hall.name, "booking_" + hall.slug)

    if not submit:
        return
    try:
        booking = booking_service.create_booking(hall, name, phone, event_type, event_date, shift,
                                                 guests, notes)
    except BookingError as error:
        st.error(str(error))
        return
    st.session_state["my_ids"] = st.session_state["my_ids"] + [booking["id"]]
    st.session_state["seen_status"] = {**st.session_state["seen_status"], booking["id"]: "Pending"}
    st.session_state["success_id"] = booking["id"]
    st.rerun()
