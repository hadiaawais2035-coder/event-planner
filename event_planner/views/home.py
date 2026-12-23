"""Landing page."""

import streamlit as st

FEATURES = (
    ("▦", "Find Marriage Halls", "Discover top venues<br>near you in Lahore"),
    ("▣", "Book Your Event", "Pick a free date<br>and shift"),
    ("★", "Verified Reviews", "Reviews only from<br>confirmed bookings"),
    ("⌖", "Map & Distance", "See every hall<br>on the map"),
    ("☏", "Admin Support", "Quick assistance<br>through admin"),
)

HERO_HTML = """
<div class="mock-hero">
  <div class="mock-ornament">─────　♕ ♡ ♕　─────</div>
  <div class="mock-title">Smart AI Event Planner</div>
  <div class="mock-tagline">Plan Your Perfect Event</div>
  <div class="mock-description">Find the best marriage halls near you, estimate your budget,<br>
  and book your dream event — all with the power of AI.</div>
</div>
"""

FOOTER_HTML = """
<div class="mock-footer">
  <div style="flex:1.15;min-width:170px">
    <div class="mock-footer-brand">♕ Smart AI<br>　 Event Planner</div>
    <div class="mock-footer-tag">Elegant Events, Smarter Planning.</div>
  </div>
  <div class="mock-footer-col" style="flex:2.3">
    <div class="mock-footer-heading">About Smart AI Event Planner</div>
    <div class="mock-footer-copy">Smart AI Event Planner is your trusted partner for finding the best marriage halls
    in Lahore, planning your event budget and managing bookings — all in one place.<br>
    Experience a smarter and easier way to plan your special moments.</div>
  </div>
  <div class="mock-footer-col" style="flex:.75">
    <div class="mock-footer-heading">Quick Links</div>
    <div class="mock-footer-links">›　Home<br>›　My Bookings</div>
  </div>
  <div class="mock-footer-col" style="flex:1">
    <div class="mock-footer-heading">Contact Us</div>
    <div class="mock-footer-links">☎　Lahore, Pakistan<br>✉　Contact via Admin Portal<br>⌖　Lahore</div>
  </div>
</div>
<div class="mock-copyright">© 2026 Smart AI Event Planner. All rights reserved.　 |　 Plan Smart. Celebrate Better. ♥</div>
"""


def render() -> None:
    st.markdown(HERO_HTML, unsafe_allow_html=True)
    _, middle, _ = st.columns([1, 1, 1])
    with middle:
        if st.button("▦  Explore Halls  →", key="mock_explore", width="stretch"):
            st.session_state["planner_open"] = True
            st.rerun()
    for col, (icon, title, copy) in zip(st.columns(5, gap="small"), FEATURES):
        col.markdown(f'<div class="mock-feature"><div class="mock-feature-icon">{icon}</div>'
                     f'<div class="mock-feature-title">{title}</div>'
                     f'<div class="mock-feature-copy">{copy}</div></div>', unsafe_allow_html=True)
    st.markdown(FOOTER_HTML, unsafe_allow_html=True)
