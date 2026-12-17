"""Phase 5: explanation, PDF report that matches the screen, model page."""

import re
import zlib

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from db.repository import get_assessment
from services import presentation
from services.explanation import Explainer
from services.model_info import load_metric_tables
from services.prediction import load_artifacts, predict_record
from services.report import build_report
from services.workflow import assess_and_save
from tests.conftest import TEST_DOCTOR, TEST_PASSWORD, app_path
from tests.test_prediction import FICTIONAL_RECORD

PARTIAL_RECORD = {"sc": 3.8, "hemo": 9.5, "sg": 1.010, "al": 3}


@pytest.fixture(scope="module")
def model():
    artifacts = load_artifacts()
    return artifacts, Explainer(artifacts)


def test_every_encoded_column_maps_to_a_field(model):
    artifacts, explainer = model
    assert set(explainer.source_fields) == set(artifacts.feature_columns)


@pytest.mark.parametrize("values", [FICTIONAL_RECORD, PARTIAL_RECORD])
def test_contributions_add_up_to_the_probability(model, values):
    artifacts, explainer = model
    base, grouped = explainer.contributions(values)

    assert set(grouped) == set(artifacts.feature_columns)
    probability = predict_record(artifacts, values).probability_ckd
    assert base + sum(grouped.values()) == pytest.approx(probability, abs=1e-6)


def test_top_factors_are_ranked(model):
    _, explainer = model
    factors = explainer.top_factors(PARTIAL_RECORD)
    sizes = [abs(factor.contribution) for factor in factors]
    assert 0 < len(factors) <= 5
    assert sizes == sorted(sizes, reverse=True)


def _pdf_text(pdf: bytes) -> str:
    """Text strings from an uncompressed ReportLab PDF (ASCII content only)."""

    text = pdf.decode("latin-1")
    for stream in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", pdf, re.S):
        try:
            text += zlib.decompress(stream).decode("latin-1")
        except zlib.error:
            pass
    return " ".join(re.findall(r"\((.*?)\) Tj", text))


def test_report_contains_the_screen_summary(engine, doctor, model):
    artifacts, explainer = model
    _, record = assess_and_save(engine, artifacts, explainer, doctor, "DEMO-PDF-7", PARTIAL_RECORD)

    pdf = build_report(record, compress=False)
    text = _pdf_text(pdf)

    assert pdf.startswith(b"%PDF")
    for value in ("DEMO-PDF-7", record.label, record.model_name, TEST_DOCTOR,
                  presentation.format_probability(record.probability_ckd)):
        assert value in text


def test_report_matches_the_screen(engine, doctor):
    """Log in, submit the form, then compare the screen with the stored record and its PDF."""

    app = AppTest.from_file(app_path("app.py"), default_timeout=60).run()
    app.text_input[0].input(TEST_DOCTOR)
    app.text_input[1].input(TEST_PASSWORD)
    app.button[0].click().run()
    app.switch_page("pages/assessment.py").run()

    app.text_input[0].input("DEMO-SCREEN-1")
    numbers = {box.label.split(" (")[0]: box for box in app.number_input}
    numbers["Créatinine sérique"].set_value(3.8)
    numbers["Hémoglobine"].set_value(9.5)
    selects = {box.label.split(" *")[0]: box for box in app.selectbox}
    selects["Densité urinaire"].set_value(1.010)
    selects["Albumine"].set_value(3)
    app.button[0].click().run()

    assert not app.exception
    assert not app.error
    record = get_assessment(engine, app.session_state["last_assessment_id"])
    screen = [block.value for block in app.markdown]
    for label, value in presentation.summary_rows(record):
        assert f"**{label} :** {value}" in screen

    shown_factors = app.dataframe[0].value
    expected = pd.DataFrame(
        presentation.factor_rows(record), columns=["Champ", "Valeur saisie", "Effet", "Contribution"]
    )
    pd.testing.assert_frame_equal(shown_factors.reset_index(drop=True), expected)

    text = _pdf_text(build_report(record, compress=False))
    for value in ("DEMO-SCREEN-1", record.label, record.model_name, TEST_DOCTOR):
        assert value in text


def test_metrics_are_read_from_the_notebook_outputs():
    tables = load_metric_tables()
    test_table = next(table for table in tables if table.source.endswith("final_test_results.csv"))
    assert test_table.frame is not None
    assert "Random Forest" in list(test_table.frame["Model"])


def test_absent_metrics_are_marked_unavailable(tmp_path):
    assert all(table.frame is None for table in load_metric_tables(tmp_path))

