"""Every test uses its own temporary SQLite file, never db/ckd_dashboard.db."""

from pathlib import Path

import pytest
import streamlit as st

from db.database import DATABASE_URL_ENV, make_engine
from services.auth import create_user

TEST_DOCTOR = "dr.test"
TEST_PASSWORD = "fictional-pass-123"  # Test-only account in a temporary database.


@pytest.fixture
def database_url(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    monkeypatch.setenv(DATABASE_URL_ENV, url)
    st.cache_resource.clear()
    yield url
    st.cache_resource.clear()


@pytest.fixture
def engine(database_url):
    engine = make_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def doctor(engine):
    create_user(engine, TEST_DOCTOR, TEST_PASSWORD)
    return TEST_DOCTOR


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def app_path(relative: str) -> str:
    """Absolute path for AppTest, which resolves relative paths from the test file."""

    return str(PROJECT_ROOT / relative)
