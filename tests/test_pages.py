"""Logged-in pages render, and the account script works without a default password."""

import importlib.util

import pytest
from streamlit.testing.v1 import AppTest

from db.database import make_engine
from services.auth import authenticate
from services.explanation import Explainer
from services.prediction import load_artifacts
from services.workflow import assess_and_save
from tests.conftest import TEST_DOCTOR, app_path
from tests.test_prediction import FICTIONAL_RECORD


def _logged_in(page: str) -> AppTest:
    app = AppTest.from_file(app_path(page), default_timeout=60)
    app.session_state["doctor"] = TEST_DOCTOR
    return app.run()


def test_history_page_shows_patient_records(engine, doctor):
    artifacts = load_artifacts()
    explainer = Explainer(artifacts)
    assess_and_save(engine, artifacts, explainer, doctor, "DEMO-HIST", dict(FICTIONAL_RECORD, sc=1.0))
    assess_and_save(engine, artifacts, explainer, doctor, "DEMO-HIST", dict(FICTIONAL_RECORD, sc=1.6))

    app = _logged_in("pages/history.py")

    assert not app.exception
    assert app.selectbox[0].value == "DEMO-HIST"
    assert len(app.dataframe[0].value) == 2
    assert len(app.get("plotly_chart")) == 2


def test_history_page_without_records(database_url):
    app = _logged_in("pages/history.py")
    assert not app.exception
    assert "Aucune évaluation enregistrée." in [block.value for block in app.markdown]


def test_about_page_shows_notebook_metrics(database_url):
    app = _logged_in("pages/about.py")
    assert not app.exception
    assert len(app.dataframe) == 3


def _load_script():
    spec = importlib.util.spec_from_file_location("create_user", app_path("scripts/create_user.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_create_user_script(database_url, monkeypatch):
    script = _load_script()
    typed = iter(["script-pass-789xyz", "script-pass-789xyz"])
    monkeypatch.setattr(script.getpass, "getpass", lambda _prompt: next(typed))
    monkeypatch.setattr("sys.argv", ["create_user.py", "dr.script"])

    assert script.main() == 0
    engine = make_engine(database_url)
    try:
        assert authenticate(engine, "dr.script", "script-pass-789xyz")
    finally:
        engine.dispose()


@pytest.mark.parametrize("passwords", [["short", "short"], ["long-enough-pass-1", "different-pass-2"]])
def test_create_user_script_refuses_bad_passwords(database_url, monkeypatch, passwords):
    script = _load_script()
    typed = iter(passwords)
    monkeypatch.setattr(script.getpass, "getpass", lambda _prompt: next(typed))
    monkeypatch.setattr("sys.argv", ["create_user.py", "dr.script"])
    assert script.main() == 1
