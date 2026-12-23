"""Admin portal: login, booking decisions, hall photos, review moderation."""

import hmac

import streamlit as st

from event_planner import config
from event_planner.services import booking_service, photo_service, review_service
from event_planner.services.booking_service import BookingError
from event_planner.services.hall_service import all_halls
from event_planner.services.photo_service import PhotoError
from event_planner.ui.components import booking_card_html, money, review_html, tile_html


def _credentials_ok(admin_id: str, password: str) -> bool:
    return (hmac.compare_digest(admin_id.encode(), config.ADMIN_ID.encode())
            and hmac.compare_digest(password.encode(), config.ADMIN_PASSWORD.encode()))


def _login() -> None:
    _, middle, _ = st.columns([1, 2, 1])
    with middle, st.container(key="admin_login_card"):
        st.markdown('<div class="admin-login-heading">Admin Login</div>', unsafe_allow_html=True)
        with st.form("login_form"):
            admin_id = st.text_input("Admin ID")
            password = st.text_input("Password", type="password")
            login = st.form_submit_button("Login", width="stretch")
        if login:
            if _credentials_ok(admin_id, password):
                st.session_state["admin_logged_in"] = True
                st.rerun()
            st.error("Wrong ID or password.")


def _apply(action, *args) -> None:
    try:
        action(*args)
    except BookingError as error:
        st.session_state["admin_error"] = str(error)
    st.rerun()


def _bookings_tab() -> None:
    if st.session_state.get("admin_error"):
        st.error(st.session_state.pop("admin_error"))
    bookings = booking_service.load_bookings()
    count = {s: sum(1 for b in bookings if b["status"] == s) for s in config.STATUSES}
    revenue = sum(b["total_cost"] for b in bookings if b["status"] == "Confirmed")
    tiles = ((len(bookings), "Total Orders"), (count["Pending"], "Pending"), (count["Confirmed"], "Confirmed"),
             (count["Rejected"], "Rejected"), (money(revenue), "Confirmed Value"))
    for i, (col, (number, label)) in enumerate(zip(st.columns(5), tiles)):
        col.markdown(tile_html(number, label, round(i * 0.1, 1)), unsafe_allow_html=True)

    status_filter = st.selectbox("Show", ("All",) + config.STATUSES)
    if not bookings:
        st.info("No booking orders yet. Book a hall from the Hall Finder and it will appear here.")
    shown = [b for b in reversed(bookings) if status_filter in ("All", b["status"])]
    for i, b in enumerate(shown):
        st.markdown(booking_card_html(b, round(i * 0.05, 2), False), unsafe_allow_html=True)
        a1, a2, a3, _ = st.columns([1, 1, 1, 4])
        if b["status"] != "Confirmed" and a1.button("✅ Confirm", key="ok_" + b["id"], width="stretch"):
            _apply(booking_service.set_status, b["id"], "Confirmed")
        if b["status"] != "Rejected" and a2.button("❌ Reject", key="no_" + b["id"], width="stretch"):
            _apply(booking_service.set_status, b["id"], "Rejected")
        if a3.button("🗑️ Delete", key="del_" + b["id"], width="stretch"):
            _apply(booking_service.delete_booking, b["id"])


def _photos_tab() -> None:
    halls = {h.name: h for h in all_halls()}
    hall = halls[st.selectbox("Hall", sorted(halls), key="photo_hall")]
    st.caption("Upload the hall's own photos (JPG/PNG/WEBP, up to 5 MB each). "
               "Only use photos you have permission to publish.")
    uploads = st.file_uploader("Add photos", type=list(config.ALLOWED_PHOTO_TYPES),
                               accept_multiple_files=True, key=f"upload_{hall.slug}")
    if uploads and st.button("⬆️ Save photos", key="save_photos"):
        for upload in uploads:
            try:
                photo_service.save_photo(hall.slug, upload.name, upload.getvalue())
            except PhotoError as error:
                st.error(f"{upload.name}: {error}")
        st.success("Photos saved.")
    photos = photo_service.list_photos(hall.slug)
    if not photos:
        st.info("No photos for this hall yet.")
    cols = st.columns(3)
    for i, photo in enumerate(photos):
        with cols[i % 3]:
            st.image(str(photo), width="stretch")
            if st.button("🗑️ Remove", key=f"rm_{hall.slug}_{photo.name}"):
                photo_service.delete_photo(hall.slug, photo.name)
                st.rerun()


def _reviews_tab() -> None:
    reviews = review_service.load_reviews()
    if not reviews:
        st.info("No reviews yet. Customers can review a hall once their booking is confirmed.")
    for i, review in enumerate(sorted(reviews, key=lambda r: r["created"], reverse=True)):
        st.markdown(f"**{review['hall']}** · booking {review['booking_id']}")
        st.markdown(review_html(review), unsafe_allow_html=True)
        if st.button("🗑️ Remove review", key=f"rmrev_{review['booking_id']}_{i}"):
            review_service.delete_review(review["booking_id"])
            st.rerun()


def render() -> None:
    st.markdown('<div class="hero"><div class="hero-title"><span class="float">🔐</span> Admin Portal</div>'
                '<div class="hero-sub">Review booking requests, manage hall photos and moderate reviews.</div></div>',
                unsafe_allow_html=True)
    if not st.session_state["admin_logged_in"]:
        _login()
        return
    top1, top2 = st.columns([5, 1])
    top1.markdown('<div class="section">📋 Admin Dashboard</div>', unsafe_allow_html=True)
    if top2.button("🚪 Logout", width="stretch"):
        st.session_state["admin_logged_in"] = False
        st.rerun()
    bookings_tab, photos_tab, reviews_tab = st.tabs(["📋 Booking Orders", "📷 Hall Photos", "⭐ Reviews"])
    with bookings_tab:
        _bookings_tab()
    with photos_tab:
        _photos_tab()
    with reviews_tab:
        _reviews_tab()
