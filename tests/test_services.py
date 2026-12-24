from datetime import date, timedelta

import pytest

from event_planner import config
from event_planner.config import LAHORE_CENTER, SHIFTS
from event_planner.data.halls import AREA_COORDINATES, HALLS
from event_planner.services import booking_service, photo_service, review_service
from event_planner.services.booking_service import BookingError
from event_planner.services.geo import haversine_km
from event_planner.services.hall_service import all_halls, get_hall, search_halls
from event_planner.services.review_service import ReviewError

DAY, NIGHT = SHIFTS
FUTURE = date.today() + timedelta(days=30)
PHONE = "0300 1234567"


@pytest.fixture
def paths(tmp_path):
    return {"bookings": tmp_path / "bookings.json", "reviews": tmp_path / "reviews.json"}


@pytest.fixture
def hall():
    return get_hall("Pearl Palace")


def book(hall, paths, shift=DAY, phone=PHONE, when=FUTURE):
    return booking_service.create_booking(hall, "Ali Khan", phone, "Wedding", when, shift, 100,
                                          path=paths["bookings"])


# ---------- geo / halls ----------
def test_haversine_known_distance():
    # Lahore centre to Bahria Town is roughly 25 km
    assert 20 < haversine_km(LAHORE_CENTER, AREA_COORDINATES["Bahria Town"]) < 30


def test_haversine_zero_for_same_point():
    assert haversine_km(LAHORE_CENTER, LAHORE_CENTER) == pytest.approx(0)


def test_every_hall_has_coordinates():
    assert len(all_halls()) == len(HALLS)
    assert all(area in AREA_COORDINATES for _, area in HALLS)


def test_search_sorts_by_distance_from_user():
    bahria = AREA_COORDINATES["Bahria Town"]
    matches = search_halls(10_000_000, 100, bahria, 100)
    distances = [m.distance_km for m in matches]
    assert distances == sorted(distances)
    assert "Bahria" in matches[0].hall.area


def test_search_respects_distance_budget_and_capacity():
    matches = search_halls(400_000, 300, LAHORE_CENTER, 10)
    assert matches
    for m in matches:
        assert m.distance_km <= 10 and m.total_cost <= 400_000 and m.hall.capacity >= 300


def test_search_excludes_unavailable_halls():
    names = {m.hall.name for m in search_halls(10**9, 10, LAHORE_CENTER, 100,
                                               unavailable=frozenset({"Pearl Palace"}))}
    assert "Pearl Palace" not in names


# ---------- bookings ----------
def test_same_slot_cannot_be_booked_twice(hall, paths):
    book(hall, paths)
    with pytest.raises(BookingError, match="already booked"):
        book(hall, paths, phone="0311 7654321")


def test_other_shift_same_day_is_allowed(hall, paths):
    book(hall, paths, DAY)
    assert book(hall, paths, NIGHT)["id"] == "BK002"


def test_rejected_booking_frees_the_slot(hall, paths):
    first = book(hall, paths)
    booking_service.set_status(first["id"], "Rejected", path=paths["bookings"])
    assert book(hall, paths)["status"] == "Pending"


def test_cannot_reconfirm_rejected_booking_once_slot_retaken(hall, paths):
    first = book(hall, paths)
    booking_service.set_status(first["id"], "Rejected", path=paths["bookings"])
    book(hall, paths)
    with pytest.raises(BookingError):
        booking_service.set_status(first["id"], "Confirmed", path=paths["bookings"])


def test_legacy_booking_without_shift_blocks_whole_day(hall):
    legacy = [{"id": "BK001", "hall": hall.name, "event_date": FUTURE.isoformat(), "status": "Pending"}]
    assert booking_service.is_slot_taken(legacy, hall.name, FUTURE.isoformat(), NIGHT)
    assert booking_service.booked_slots(legacy, hall.name)[FUTURE.isoformat()] == set(SHIFTS)


@pytest.mark.parametrize("kwargs, message", [
    ({"customer": " "}, "name"),
    ({"phone": "123"}, "phone"),
    ({"event_date": date.today() - timedelta(days=1)}, "past"),
    ({"shift": "Morning"}, "shift"),
    ({"guests": 5000}, "at most"),
])
def test_invalid_booking_requests_are_rejected(hall, paths, kwargs, message):
    args = {"customer": "Ali", "phone": PHONE, "event_type": "Wedding", "event_date": FUTURE,
            "shift": DAY, "guests": 100, **kwargs}
    with pytest.raises(BookingError, match=message):
        booking_service.create_booking(hall, path=paths["bookings"], **args)


def test_bookings_for_matches_phone_last_ten_digits(hall, paths):
    book(hall, paths, phone="+92 300 1234567")
    found = booking_service.bookings_for(booking_service.load_bookings(paths["bookings"]), "03001234567", [])
    assert len(found) == 1


def test_corrupt_bookings_file_reads_as_empty(paths):
    paths["bookings"].write_text("[]``", encoding="utf-8")
    assert booking_service.load_bookings(paths["bookings"]) == []


# ---------- reviews ----------
def test_review_requires_confirmed_booking(hall, paths):
    first = book(hall, paths)
    with pytest.raises(ReviewError, match="confirmed"):
        review_service.add_review(first["id"], PHONE, 5, "Lovely venue and food.",
                                  paths["bookings"], paths["reviews"])


def test_review_flow_and_summary(hall, paths):
    first = book(hall, paths)
    booking_service.set_status(first["id"], "Confirmed", path=paths["bookings"])
    review_service.add_review(first["id"], PHONE, 4, "Lovely venue and food.", paths["bookings"], paths["reviews"])
    reviews = review_service.load_reviews(paths["reviews"])
    summary = review_service.rating_summaries(reviews)[hall.name]
    assert (summary.average, summary.count) == (4.0, 1)
    with pytest.raises(ReviewError, match="already"):
        review_service.add_review(first["id"], PHONE, 5, "Second review attempt.", paths["bookings"],
                                  paths["reviews"])


def test_review_rejects_wrong_phone(hall, paths):
    first = book(hall, paths)
    booking_service.set_status(first["id"], "Confirmed", path=paths["bookings"])
    with pytest.raises(ReviewError, match="could not find"):
        review_service.add_review(first["id"], "0399 9999999", 5, "Lovely venue and food.",
                                  paths["bookings"], paths["reviews"])


# ---------- photos ----------
def test_photo_save_list_delete(tmp_path):
    saved = photo_service.save_photo("pearl-palace", "../../evil.png", b"\x89PNG data", root=tmp_path)
    assert saved.parent == tmp_path / "pearl-palace"
    assert photo_service.list_photos("pearl-palace", root=tmp_path) == [saved]
    photo_service.delete_photo("pearl-palace", saved.name, root=tmp_path)
    assert photo_service.list_photos("pearl-palace", root=tmp_path) == []


def test_default_photos_are_stable_and_repeated():
    first = photo_service.default_photos("pearl-palace")
    second = photo_service.default_photos("pearl-palace")
    assert first == second
    assert first


def test_bundled_photos_are_distributed_across_halls():
    selected = {photo_service.default_photos(hall.slug)[0].name for hall in all_halls()}
    assert len(selected) >= 8


@pytest.mark.parametrize("slug, filename", [
    ("milano-event-complex", "milano.jpg"),
    ("mughal-e-azam-fort", "Mughal-e-Azam.avif"),
    ("grand-anmol-banquet-hall", "Grand Anmol Banquet Hall.jpg"),
    ("farooq-marquee", "Farooq Marquee.jpg"),
    ("chalet-banquet-hall", "Chalet Banque.jpg"),
    ("mezbaan-marquee", "Mezbaan Marquee.jpg"),
    ("liberty-castle", "Liberty Castle.jpg"),
    ("park-lane-banquets", "Park Lane Banquets.jpg"),
    ("desom-banquet-halls", "DeSOM Banquet Halls.jpg"),
    ("qasr-e-noor", "Qasr-e-Noor.webp"),
    ("elysian-banquet", "Elysian Banquet.jpg"),
    ("mehmaan-khana", "Mehmaan Khana.jpg"),
])
def test_named_hall_photos_are_available(slug, filename):
    photos = photo_service.default_photos(slug)
    assert photos
    assert photos[0].name == filename


@pytest.mark.parametrize("slug, name, content", [
    ("pearl-palace", "x.exe", b"data"),
    ("pearl-palace", "x.png", b""),
    ("pearl-palace", "x.png", b"0" * (config.MAX_PHOTO_BYTES + 1)),
    ("../etc", "x.png", b"data"),
])
def test_photo_validation(tmp_path, slug, name, content):
    with pytest.raises(photo_service.PhotoError):
        photo_service.save_photo(slug, name, content, root=tmp_path)


def test_photo_delete_blocks_path_traversal(tmp_path):
    with pytest.raises(photo_service.PhotoError):
        photo_service.delete_photo("pearl-palace", "../secret.png", root=tmp_path)
