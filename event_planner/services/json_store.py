"""Tiny thread-safe JSON list store with atomic writes."""

import json
import logging
import os
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

logger = logging.getLogger(__name__)

# One lock per file path, shared by every Streamlit session in this process.
_locks: dict[str, threading.RLock] = {}
_locks_guard = threading.Lock()


def _lock_for(path: Path) -> threading.RLock:
    key = str(path.resolve())
    with _locks_guard:
        if key not in _locks:
            _locks[key] = threading.RLock()
        return _locks[key]


def read_list(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (ValueError, OSError) as error:
        logger.error("Could not read %s: %s", path, error)
        return []
    if not isinstance(data, list):
        logger.error("%s does not contain a JSON list; ignoring it", path)
        return []
    return data


def write_list(path: Path, records: list[dict]) -> None:
    """Write via a temp file and rename so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(records, handle, indent=2, ensure_ascii=False)
        os.replace(tmp_name, path)
    except OSError:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


@contextmanager
def locked(path: Path) -> Iterator[None]:
    """Hold this while doing a read-check-write so two users cannot race."""
    with _lock_for(path):
        yield
