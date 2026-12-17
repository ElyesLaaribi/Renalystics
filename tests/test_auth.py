"""Phase 4: pages are inaccessible when logged out."""

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from streamlit.testing.v1 import AppTest

from db.database import User
from db.repository import UserExistsError
from services.auth import authenticate, create_user
from tests.conftest import TEST_DOCTOR, TEST_PASSWORD, app_path

PROTECTED_PAGES = ("pages/home.py", "pages/assessment.py", "pages/history.py", "pages/about.py")


def test_fresh_database_has_no_accounts(engine):
    with Session(engine) as session:
        assert session.scalars(select(User)).all() == []
    assert not authenticate(engine, "admin", "admin")


def test_password_is_stored_hashed(engine, doctor):
    with Session(engine) as session:
        stored = session.scalar(select(User.password_hash).where(User.username == doctor))
    assert TEST_PASSWORD not in stored
    assert stored.startswith("$2")


def test_authenticate(engine, doctor):
    assert authenticate(engine, doctor, TEST_PASSWORD)
    assert not authenticate(engine, doctor, "wrong-password-123")
    assert not authenticate(engine, "unknown", TEST_PASSWORD)
    assert not authenticate(engine, doctor, "")


@pytest.mark.parametrize(
    "username, password",
    [("dr.short", "short"), ("a", "long-enough-password"), ("bad name", "long-enough-password"),
     ("dr.long", "x" * 73)],
)
def test_weak_accounts_are_refused(engine, username, password):
    with pytest.raises(ValidationError):
        create_user(engine, username, password)


def test_duplicate_account_is_refused(engine, doctor):
    with pytest.raises(UserExistsError):
        create_user(engine, doctor, "another-password-456")


def test_logged_out_visitor_only_gets_login(database_url, doctor):
    app = AppTest.from_file(app_path("app.py"), default_timeout=30).run()

    assert not app.exception
    assert [title.value for title in app.title] == ["Connexion"]
    with pytest.raises(Exception):
        app.switch_page("pages/assessment.py").run()


@pytest.mark.parametrize("page", PROTECTED_PAGES)
def test_protected_page_stops_without_login(database_url, page):
    app = AppTest.from_file(app_path(page), default_timeout=30).run()

    assert not app.exception
    assert [error.value for error in app.error] == ["Connexion requise."]
    assert [title.value for title in app.title] == ["Connexion"]
    assert len(app.dataframe) == 0 and len(app.selectbox) == 0


def test_wrong_password_keeps_login(database_url, doctor):
    app = AppTest.from_file(app_path("app.py"), default_timeout=30).run()
    app.text_input[0].input(TEST_DOCTOR)
    app.text_input[1].input("wrong-password-123")
    app.button[0].click().run()

    assert "Identifiant ou mot de passe incorrect." in [error.value for error in app.error]
    assert [title.value for title in app.title] == ["Connexion"]


def test_login_then_logout(database_url, doctor):
    app = AppTest.from_file(app_path("app.py"), default_timeout=30).run()
    app.text_input[0].input(TEST_DOCTOR)
    app.text_input[1].input(TEST_PASSWORD)
    app.button[0].click().run()

    assert not app.exception
    assert app.session_state["doctor"] == TEST_DOCTOR
    assert [title.value for title in app.title] == ["Renalystics"]

    app.sidebar.button[0].click().run()
    assert "doctor" not in app.session_state
    assert [title.value for title in app.title] == ["Connexion"]
    assert len(app.sidebar.button) == 0
