"""Bookings: creation with double-booking protection, status changes, lookups."""

import re
from datetime import date, datetime
from pathlib import Path

from event_planner import config
from event_planner.models import Hall
from event_planner.services import json_store

# Older bookings were saved before shifts existed; they block the whole day.
WHOLE_DAY = "Whole day"


class BookingError(ValueError):
    """Raised with a message that is safe to show to the user."""


def digits_only(text: str) -> str:
    return re.sub(r"\D", "", text or "")


def same_phone(a: str, b: str) -> bool:
    da, db = digits_only(a), digits_only(b)
    return len(da) >= config.MIN_PHONE_DIGITS and da[-10:] == db[-10:]


def load_bookings(path: Path | None = None) -> list[dict]:
    return json_store.read_list(path or config.BOOKINGS_FILE)


def _next_id(bookings: list[dict]) -> str:
    numbers = [int(digits_only(b.get("id", "")) or 0) for b in bookings]
    return "BK" + str(max(numbers, default=0) + 1).zfill(3)


def _shifts_overlap(a: str, b: str) -> bool:
    return a == b or WHOLE_DAY in (a, b)


def _holds_slot(booking: dict, hall_name: str, event_date: str, shift: str) -> bool:
    return (booking.get("hall") == hall_name
            and booking.get("event_date") == event_date
            and booking.get("status") in config.SLOT_HOLDING_STATUSES
            and _shifts_overlap(booking.get("shift", WHOLE_DAY), shift))


def is_slot_taken(bookings: list[dict], hall_name: str, event_date: str, shift: str,
                  exclude_id: str | None = None) -> bool:
    return any(_holds_slot(b, hall_name, event_date, shift)
               for b in bookings if b.get("id") != exclude_id)


def booked_slots(bookings: list[dict], hall_name: str) -> dict[str, set[str]]:
    """{'2026-12-30': {'Night (7 PM - 11 PM)'}, ...} for slots held at this hall."""
    slots: dict[str, set[str]] = {}
    for b in bookings:
        if b.get("hall") != hall_name or b.get("status") not in config.SLOT_HOLDING_STATUSES:
            continue
        shift = b.get("shift", WHOLE_DAY)
        taken = set(config.SHIFTS) if shift == WHOLE_DAY else {shift}
        slots[b["event_date"]] = slots.get(b["event_date"], set()) | taken
    return slots


def halls_unavailable_on(bookings: list[dict], event_date: str, shift: str) -> frozenset[str]:
    return frozenset(b["hall"] for b in bookings if _holds_slot(b, b.get("hall"), event_date, shift))


def _validate_request(customer: str, phone: str, event_date: date, shift: str,
                      event_type: str, guests: int) -> None:
    if not customer.strip():
        raise BookingError("Please enter your full name.")
    if len(digits_only(phone)) < config.MIN_PHONE_DIGITS:
        raise BookingError("Please enter a valid phone number (at least 10 digits).")
    if event_date < date.today():
        raise BookingError("The event date cannot be in the past.")
    if shift not in config.SHIFTS:
        raise BookingError("Please choose a valid shift.")
    if event_type not in config.EVENT_TYPES:
        raise BookingError("Please choose a valid event type.")
    if guests <= 0:
        raise BookingError("Number of guests must be positive.")


def create_booking(hall: Hall, customer: str, phone: str, event_type: str, event_date: date,
                   shift: str, guests: int, notes: str = "", path: Path | None = None) -> dict:
    """Save a Pending booking, refusing it if the hall's date+shift is already held."""
    _validate_request(customer, phone, event_date, shift, event_type, guests)
    if guests > hall.capacity:
        raise BookingError(f"{hall.name} holds at most {hall.capacity} guests.")
    path = path or config.BOOKINGS_FILE
    with json_store.locked(path):
        bookings = json_store.read_list(path)
        if is_slot_taken(bookings, hall.name, event_date.isoformat(), shift):
            raise BookingError(f"Sorry, {hall.name} is already booked on {event_date:%d %b %Y} "
                               f"({shift}). Please pick another date or shift.")
        booking = {
            "id": _next_id(bookings),
            "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "customer": customer.strip(),
            "phone": phone.strip(),
            "event_type": event_type,
            "event_date": event_date.isoformat(),
            "shift": shift,
            "hall": hall.name,
            "area": hall.area,
            "guests": int(guests),
            "price_per_head": hall.price_per_head,
            "total_cost": hall.price_per_head * int(guests),
            "notes": notes.strip(),
            "status": "Pending",
        }
        json_store.write_list(path, bookings + [booking])
    return booking


def set_status(booking_id: str, new_status: str, path: Path | None = None) -> dict:
    if new_status not in config.STATUSES:
        raise BookingError("Unknown status.")
    path = path or config.BOOKINGS_FILE
    with json_store.locked(path):
        bookings = json_store.read_list(path)
        target = next((b for b in bookings if b.get("id") == booking_id), None)
        if target is None:
            raise BookingError("Booking not found; it may have been deleted.")
        if new_status in config.SLOT_HOLDING_STATUSES and is_slot_taken(
                bookings, target["hall"], target["event_date"], target.get("shift", WHOLE_DAY),
                exclude_id=booking_id):
            raise BookingError("Another booking already holds this hall on that date and shift.")
        updated = {**target, "status": new_status}
        json_store.write_list(path, [updated if b is target else b for b in bookings])
    return updated


def delete_booking(booking_id: str, path: Path | None = None) -> None:
    path = path or config.BOOKINGS_FILE
    with json_store.locked(path):
        bookings = json_store.read_list(path)
        json_store.write_list(path, [b for b in bookings if b.get("id") != booking_id])


def bookings_for(bookings: list[dict], phone: str, session_ids: list[str]) -> list[dict]:
    return [b for b in reversed(bookings)
            if b.get("id") in session_ids or same_phone(phone, b.get("phone", ""))]
