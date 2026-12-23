"""Customer view: track bookings and review halls after a confirmed booking."""

import streamlit as st

from event_planner.services import booking_service, review_service
from event_planner.services.review_service import ReviewError
from event_planner.ui.components import booking_card_html


def _review_form(phone: str) -> None:
    open_bookings = review_service.reviewable_bookings(
        booking_service.load_bookings(), review_service.load_reviews(), phone)
    if not open_bookings:
        return
    st.markdown('<div class="section">⭐ Review your hall</div>', unsafe_allow_html=True)
    with st.form("review_form", clear_on_submit=True):
        labels = {b["id"]: f"{b['id']} · {b['hall']} · {b['event_date']}" for b in open_bookings}
        booking_id = st.selectbox("Booking", list(labels), format_func=labels.get)
        rating = st.feedback("stars", key="review_rating")
        text = st.text_area("Your review", max_chars=600,
                            placeholder="How was the food, service, decor and staff?")
        submitted = st.form_submit_button("Post review", width="stretch")
    if not submitted:
        return
    if rating is None:
        st.error("Please choose a star rating.")
        return
    try:
        review_service.add_review(booking_id, phone, rating + 1, text)
    except ReviewError as error:
        st.error(str(error))
        return
    st.session_state["review_flash"] = "Thank you! Your review is now visible on the hall's page."
    st.rerun()


def render() -> None:
    st.markdown('<div class="hero"><div class="hero-title"><span class="float">📦</span> My Bookings</div>'
                '<div class="hero-sub">Track your booking requests and review halls after your booking is '
                'confirmed.</div></div>', unsafe_allow_html=True)
    p1, p2 = st.columns([3, 1])
    phone = p1.text_input("Phone number used for booking", placeholder="03XX XXXXXXX", key="track_phone")
    p2.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    p2.button("🔄 Check Status", width="stretch")

    mine = booking_service.bookings_for(booking_service.load_bookings(), phone, st.session_state["my_ids"])
    if not mine:
        st.info("No bookings found yet. Book a hall from the Hall Finder, or enter your phone number above.")
    for i, booking in enumerate(mine):
        st.markdown(booking_card_html(booking, round(i * 0.1, 1), True), unsafe_allow_html=True)

    if st.session_state.get("review_flash"):
        st.success(st.session_state.pop("review_flash"))
    if len(booking_service.digits_only(phone)) >= 10:
        _review_form(phone)
    elif mine:
        st.caption("Enter your phone number above to review halls from your confirmed bookings.")
