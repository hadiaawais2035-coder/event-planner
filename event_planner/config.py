"""Central configuration: paths, credentials, and business constants."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("EVENT_PLANNER_DATA_DIR", PROJECT_ROOT / "data"))
STYLES_DIR = PROJECT_ROOT / "assets" / "styles"
DEFAULT_PHOTOS_DIR = PROJECT_ROOT / "assets" / "hall_images"

BOOKINGS_FILE = DATA_DIR / "bookings.json"
REVIEWS_FILE = DATA_DIR / "reviews.json"
PHOTOS_DIR = DATA_DIR / "hall_photos"

# Admin login. Set ADMIN_ID / ADMIN_PASSWORD environment variables to override
# the local-testing defaults before deploying anywhere public.
ADMIN_ID = os.environ.get("ADMIN_ID", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
USING_DEFAULT_ADMIN_PASSWORD = "ADMIN_PASSWORD" not in os.environ

# Reference point used only when the user has not shared a location.
LAHORE_CENTER = (31.5497, 74.3436)

# Each hall can be booked once per date per shift.
SHIFTS = ("Day (12 PM - 4 PM)", "Night (7 PM - 11 PM)")
EVENT_TYPES = ("Wedding", "Engagement", "Mehndi", "Walima", "Reception", "Other")
STATUSES = ("Pending", "Confirmed", "Rejected")
# Bookings with these statuses hold the slot; a rejected booking frees it.
SLOT_HOLDING_STATUSES = ("Pending", "Confirmed")

STATUS_POLL_SECONDS = 5
MAX_PHOTO_BYTES = 5 * 1024 * 1024
ALLOWED_PHOTO_TYPES = ("jpg", "jpeg", "png", "webp")
MIN_PHONE_DIGITS = 10
MAX_REVIEW_CHARS = 600
