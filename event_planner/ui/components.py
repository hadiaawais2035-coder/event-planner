"""Pure functions that build small HTML snippets (all user data is escaped)."""

import calendar
import random
from datetime import date
from html import escape
from urllib.parse import quote_plus

from event_planner import config
from event_planner.models import HallMatch, RatingSummary

STATUS_MESSAGES = {
    "Pending": "⏳ Your request has been received. Waiting for the admin to review it.",
    "Confirmed": "🎉 Great news! The admin has CONFIRMED your booking. The hall is reserved for you.",
    "Rejected": "😔 Sorry, the admin could not accept this booking. Please choose another hall or date.",
}
CONFETTI_COLORS = ("#c9a227", "#0b1f3a", "#1d6a8f", "#10b981", "#e8c766", "#d6e2ef")
CONFETTI_PIECES = 46


def money(amount: float) -> str:
    return f"Rs. {int(amount):,}"


def maps_link(name: str, area: str) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{name}, {area}, Lahore")


def stars(rating: float) -> str:
    full = int(round(rating))
    return "★" * full + "☆" * (5 - full)


def rating_html(summary: RatingSummary | None) -> str:
    if summary is None:
        return '<span class="rating rating-none">No reviews yet</span>'
    return (f'<span class="rating">{stars(summary.average)} {summary.average:.1f} '
            f'<small>({summary.count} review{"s" if summary.count != 1 else ""})</small></span>')


def hall_card_html(match: HallMatch, rank: int, budget: int, summary: RatingSummary | None,
                   distance_label: str) -> str:
    hall = match.hall
    tags = "".join(f'<span class="tag">{escape(f)}</span>' for f in hall.facilities)
    badge = '<span class="badge">⭐ Top Pick</span>' if rank == 0 else ""
    note = ' <span class="est">estimated</span>' if hall.estimated else ""
    left = budget - match.total_cost
    return (
        f'<div class="card hall-card" style="animation-delay:{round(min(rank, 8) * 0.08, 2)}s">'
        f'<div class="hall">{escape(hall.name)}{badge}</div>'
        f'<div class="meta">{rating_html(summary)}</div>'
        f'<div class="meta">📍 {escape(hall.area)} &nbsp;|&nbsp; 🚗 {match.distance_km} km {distance_label}'
        f' &nbsp;|&nbsp; 👥 Capacity: {hall.capacity}'
        f' &nbsp;|&nbsp; <a href="{maps_link(hall.name, hall.area)}" target="_blank">Open in Google Maps ↗</a></div>'
        f'<div class="price">{money(hall.price_per_head)} per head{note}'
        f' &nbsp;|&nbsp; Total: {money(match.total_cost)} &nbsp;|&nbsp; Remaining: {money(left)}</div>'
        f'{tags}</div>'
    )


def photo_placeholder_html(name: str) -> str:
    initials = "".join(word[0] for word in name.split() if word[0].isalnum())[:2].upper()
    return (f'<div class="photo-placeholder"><span>{escape(initials)}</span>'
            f'<small>Photos coming soon</small></div>')


def tile_html(number: object, label: str, delay: float) -> str:
    return (f'<div class="tile" style="animation-delay:{delay}s"><div class="tile-num">{escape(str(number))}</div>'
            f'<div class="tile-label">{escape(label)}</div></div>')


def stepper_html(status: str) -> str:
    """Booking progress: Request Sent -> Admin Review -> Decision."""
    second = "active" if status == "Pending" else "done"
    third = {"Confirmed": ("done", "✓", "Confirmed"),
             "Rejected": ("rejected", "✕", "Rejected")}.get(status, ("todo", "3", "Decision"))
    steps = [("done", "✓", "Request Sent"), (second, "✓" if second == "done" else "2", "Admin Review"), third]
    inner = "".join(f'<div class="step {state}"><div class="dot">{symbol}</div>{label}</div>'
                    for state, symbol, label in steps)
    return f'<div class="steps">{inner}</div>'


def booking_card_html(b: dict, delay: float, show_steps: bool) -> str:
    status = b.get("status", "Pending")
    shift = b.get("shift", "Whole day")
    card = (f'<div class="card" style="animation-delay:{delay}s">'
            f'<div class="hall">{escape(b["id"])} &nbsp;·&nbsp; {escape(b["hall"])}'
            f'<span class="pill pill-{escape(status)}">{escape(status)}</span></div>'
            f'<div class="meta">👤 {escape(b["customer"])} &nbsp;|&nbsp; 📞 {escape(b["phone"])}'
            f' &nbsp;|&nbsp; 🎉 {escape(b["event_type"])} on {escape(b["event_date"])} · {escape(shift)}</div>'
            f'<div class="meta">📍 {escape(b["area"])} &nbsp;|&nbsp; 👥 {int(b["guests"])} guests'
            f' &nbsp;|&nbsp; Booked on {escape(b["created"])}</div>'
            f'<div class="price">Total: {money(b["total_cost"])} ({money(b["price_per_head"])} per head)</div>')
    if b.get("notes"):
        card += f'<div class="meta">📝 {escape(b["notes"])}</div>'
    if show_steps:
        card += stepper_html(status)
        card += f'<div class="note note-{escape(status)}">{STATUS_MESSAGES.get(status, "")}</div>'
    return card + "</div>"


def review_html(review: dict) -> str:
    return (f'<div class="review"><div class="review-head">{stars(review["rating"])} '
            f'<b>{escape(review["customer"])}</b> · {escape(review.get("event_type", ""))} · '
            f'{escape(review["created"][:10])} <span class="verified">✔ Verified booking</span></div>'
            f'<div class="review-text">{escape(review["text"])}</div></div>')


def availability_calendar_html(year: int, month: int, slots: dict[str, set[str]]) -> str:
    """Month grid. Each day shows one bar per shift: green = free, red = booked."""
    today = date.today()
    head = "".join(f"<th>{d}</th>" for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"))
    rows = ""
    for week in calendar.Calendar().monthdatescalendar(year, month):
        cells = ""
        for day in week:
            if day.month != month:
                cells += '<td class="cal-out"></td>'
                continue
            taken = slots.get(day.isoformat(), set())
            past = day < today
            bars = "".join(
                f'<span class="cal-shift {"past" if past else ("booked" if s in taken else "free")}" '
                f'title="{escape(s)}">{s.split()[0]}</span>' for s in config.SHIFTS)
            cells += f'<td class="{"cal-past" if past else ""}"><div class="cal-day">{day.day}</div>{bars}</td>'
        rows += f"<tr>{cells}</tr>"
    legend = ('<div class="cal-legend"><span class="cal-shift free">Free</span>'
              '<span class="cal-shift booked">Booked</span><span class="cal-shift past">Past</span></div>')
    return (f'<div class="cal"><div class="cal-title">{calendar.month_name[month]} {year}</div>'
            f'<table><tr>{head}</tr>{rows}</table>{legend}</div>')


def confetti_html() -> str:
    pieces = []
    for i in range(CONFETTI_PIECES):
        rnd = random.Random(i)
        pieces.append(f'<span class="confetti" style="left:{rnd.randint(0, 100)}%;'
                      f'background:{rnd.choice(CONFETTI_COLORS)};'
                      f'animation-delay:{round(rnd.random() * 1.4, 2)}s;'
                      f'animation-duration:{round(2.6 + rnd.random() * 2.4, 2)}s"></span>')
    return "".join(pieces)


def success_html(booking_id: str) -> str:
    check = ('<svg width="84" height="84" viewBox="0 0 84 84"><path d="M24 44 L37 57 L61 29" fill="none" '
             'stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" '
             'stroke-dasharray="70" stroke-dashoffset="70" style="animation: draw 0.8s ease 0.5s forwards"/></svg>')
    return (confetti_html() + f'<div class="success"><div class="check-circle">{check}</div>'
            '<div class="success-title">Booking Request Sent!</div>'
            f'<div class="success-text">Your booking ID is <b>{escape(booking_id)}</b>. Status: <b>Pending</b>.<br>'
            'Open <b>📅 My Bookings</b> from the top menu to see when the admin confirms it.</div></div>')
