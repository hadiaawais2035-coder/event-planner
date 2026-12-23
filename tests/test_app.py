"""Smoke tests that run the real Streamlit script headlessly."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT_S = 30


@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):
    from event_planner import config
    monkeypatch.setattr(config, "BOOKINGS_FILE", tmp_path / "bookings.json")
    monkeypatch.setattr(config, "REVIEWS_FILE", tmp_path / "reviews.json")
    monkeypatch.setattr(config, "PHOTOS_DIR", tmp_path / "photos")


def test_home_page_renders():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT_S).run()
    assert not at.exception
    assert any("Explore Halls" in b.label for b in at.button)


def test_search_works_without_a_name():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT_S).run()
    at.button(key="mock_explore").click().run()
    at.button(key="btn_search").click().run()
    assert not at.exception
    assert not at.warning, "searching must not require a name"
    assert any("halls within" in s.value for s in at.success)


def test_admin_login_and_my_bookings_render():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT_S).run()
    at.radio(key="nav").set_value("🛡️ Admin Portal").run()
    assert not at.exception
    at.radio(key="nav").set_value("📅 My Bookings").run()
    assert not at.exception
