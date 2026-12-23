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
