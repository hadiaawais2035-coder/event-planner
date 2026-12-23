"""Customer reviews. Only customers with a confirmed booking may review a hall,
so every review shown is from a real (verified) booking - no seeded/fake reviews."""

from datetime import datetime
from pathlib import Path

from event_planner import config
from event_planner.models import RatingSummary
from event_planner.services import booking_service, json_store


class ReviewError(ValueError):
    """Raised with a message that is safe to show to the user."""


def load_reviews(path: Path | None = None) -> list[dict]:
    return json_store.read_list(path or config.REVIEWS_FILE)


def reviews_for_hall(reviews: list[dict], hall_name: str) -> list[dict]:
    return sorted((r for r in reviews if r.get("hall") == hall_name),
                  key=lambda r: r.get("created", ""), reverse=True)


def rating_summaries(reviews: list[dict]) -> dict[str, RatingSummary]:
    totals: dict[str, list[int]] = {}
    for r in reviews:
        totals.setdefault(r["hall"], []).append(int(r["rating"]))
    return {hall: RatingSummary(average=round(sum(v) / len(v), 1), count=len(v))
            for hall, v in totals.items()}


def reviewable_bookings(bookings: list[dict], reviews: list[dict], phone: str) -> list[dict]:
    """Confirmed bookings for this phone that have not been reviewed yet."""
    reviewed = {r.get("booking_id") for r in reviews}
    return [b for b in bookings
            if b.get("status") == "Confirmed" and b.get("id") not in reviewed
            and booking_service.same_phone(phone, b.get("phone", ""))]


def add_review(booking_id: str, phone: str, rating: int, text: str,
               bookings_path: Path | None = None, reviews_path: Path | None = None) -> dict:
    if not 1 <= int(rating) <= 5:
        raise ReviewError("Rating must be between 1 and 5 stars.")
    text = text.strip()
    if len(text) < 10:
        raise ReviewError("Please write at least a short sentence (10+ characters).")
    if len(text) > config.MAX_REVIEW_CHARS:
        raise ReviewError(f"Please keep the review under {config.MAX_REVIEW_CHARS} characters.")

    booking = next((b for b in booking_service.load_bookings(bookings_path)
                    if b.get("id") == booking_id), None)
    if booking is None or not booking_service.same_phone(phone, booking.get("phone", "")):
        raise ReviewError("We could not find that booking for this phone number.")
    if booking.get("status") != "Confirmed":
        raise ReviewError("Only confirmed bookings can be reviewed.")

    path = reviews_path or config.REVIEWS_FILE
    with json_store.locked(path):
        reviews = json_store.read_list(path)
        if any(r.get("booking_id") == booking_id for r in reviews):
            raise ReviewError("You have already reviewed this booking.")
        review = {
            "booking_id": booking_id,
            "hall": booking["hall"],
            "customer": booking["customer"].split()[0],
            "rating": int(rating),
            "text": text,
            "event_type": booking.get("event_type", ""),
            "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        json_store.write_list(path, reviews + [review])
    return review


def delete_review(booking_id: str, reviews_path: Path | None = None) -> None:
    path = reviews_path or config.REVIEWS_FILE
    with json_store.locked(path):
        reviews = json_store.read_list(path)
        json_store.write_list(path, [r for r in reviews if r.get("booking_id") != booking_id])
