"""Hall photos uploaded by the admin, stored under data/hall_photos/<hall-slug>/."""

import re
import uuid
from pathlib import Path

from event_planner import config


class PhotoError(ValueError):
    """Raised with a message that is safe to show to the user."""


def _hall_dir(slug: str, root: Path | None = None) -> Path:
    if not re.fullmatch(r"[a-z0-9-]+", slug):
        raise PhotoError("Invalid hall identifier.")
    return (root or config.PHOTOS_DIR) / slug


def list_photos(slug: str, root: Path | None = None) -> list[Path]:
    folder = _hall_dir(slug, root)
    if not folder.exists():
        return []
    return sorted(p for p in folder.iterdir()
                  if p.suffix.lower().lstrip(".") in config.ALLOWED_PHOTO_TYPES)


def default_photos(slug: str) -> tuple[Path, ...]:
    """Return a stable set of bundled demo images for halls without uploads."""
    folder = config.DEFAULT_PHOTOS_DIR
    if not folder.exists():
        return ()

    hall_photos = {
        "couples-banquet-hall": "Couples Banquet Hall.webp",
        "muskan-fort": "muskan-fort.jpg",
        "mughal-e-azam-fort": "Mughal-e-Azam.avif",
        "milano-event-complex": "milano.jpg",
        "grand-anmol-banquet-hall": "Grand Anmol Banquet Hall.jpg",
        "taj-mahal-banquet-hall": "Taj Mahal Banquet Hall.jpg",
        "gourmet-marquee": "Gourmet Marquee.jpg",
        "ritz-marriage-garden": "Ritz Marriage Garden.jpg",
        "shab-deg-marquee": "Shab Deg Marquee.jpg",
        "farooq-marquee": "Farooq Marquee.jpg",
        "chalet-banquet-hall": "Chalet Banque.jpg",
        "mezbaan-marquee": "Mezbaan Marquee.jpg",
        "liberty-castle": "Liberty Castle.jpg",
        "park-lane-banquets": "Park Lane Banquets.jpg",
        "desom-banquet-halls": "DeSOM Banquet Halls.jpg",
        "qasr-e-noor": "Qasr-e-Noor.webp",
        "elysian-banquet": "Elysian Banquet.jpg",
        "mehmaan-khana": "Mehmaan Khana.jpg",
    }
    named_photo = hall_photos.get(slug)
    if named_photo:
        photo = folder / named_photo
        if photo.exists():
            return (photo,)

    image_pool = (
        "Chalet Banque.jpg",
        "Couples Banquet Hall.jpg",
        "DeSOM Banquet Halls.jpg",
        "Elysian Banquet.jpg",
        "Farooq Marquee.jpg",
        "Gourmet Marquee.jpg",
        "Grand Anmol Banquet Hall.jpg",
        "Liberty Castle.jpg",
        "Mehmaan Khana.jpg",
        "Mezbaan Marquee.jpg",
        "Park Lane Banquets.jpg",
        "Ritz Marriage Garden.jpg",
        "Shab Deg Marquee.jpg",
        "Taj Mahal Banquet Hall.jpg",
        "milano.jpg",
        "muskan-fort.jpg",
    )
    available = tuple(folder / filename for filename in image_pool if (folder / filename).is_file())
    if not available:
        return ()
    start = sum(ord(char) for char in slug) % len(available)
    return tuple(available[(start + offset) % len(available)] for offset in range(len(available)))


def save_photo(slug: str, filename: str, content: bytes, root: Path | None = None) -> Path:
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in config.ALLOWED_PHOTO_TYPES:
        raise PhotoError("Only JPG, PNG or WEBP images are allowed.")
    if len(content) > config.MAX_PHOTO_BYTES:
        raise PhotoError("Each photo must be smaller than 5 MB.")
    if not content:
        raise PhotoError("The uploaded file is empty.")
    folder = _hall_dir(slug, root)
    folder.mkdir(parents=True, exist_ok=True)
    # Never trust the uploaded name: generate our own.
    target = folder / f"{uuid.uuid4().hex[:12]}.{extension}"
    target.write_bytes(content)
    return target


def delete_photo(slug: str, photo_name: str, root: Path | None = None) -> None:
    folder = _hall_dir(slug, root)
    target = (folder / photo_name).resolve()
    if target.parent != folder.resolve():
        raise PhotoError("Invalid photo.")
    if target.exists():
        target.unlink()
