# Renalystics (CKD dashboard)

Academic decision-support project. A doctor enters pseudonymous patient data and a
pre-trained scikit-learn pipeline predicts `CKD` or `NOT CKD`.

This is not a medical device; the limitations are listed on the "À propos du modèle" page.

Use fictional patient data only.

## Requirements

- Windows, Python 3.12 (the model was saved with Python 3.12.5)
- The trusted model files in `models/`:
  - `best_ckd_model.joblib`
  - `model_metadata.joblib`

No GPU, internet connection or external service is needed to run the app.

## Setup

From the project folder, in PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The versions in `requirements.txt` are pinned to the ones that saved the model.
Do not upgrade scikit-learn, numpy or pandas without retraining: the pipeline may
fail to load or behave differently.

## Create a doctor account

There is no default account. Create one (the password is typed at the prompt,
at least 12 characters):

```powershell
.venv\Scripts\python.exe scripts\create_user.py dr.martin
```

## Run

```powershell
.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

Open http://localhost:8501 and log in. `--server.address localhost` keeps the app
off your local network.

Pages:

- **Nouvelle évaluation**: grouped form, all fields empty at the start. Serum
  creatinine, hemoglobin, urine specific gravity and albumin are required (a
  project choice, not a clinical rule). The result shows the predicted class,
  the model probability, missing fields, the main SHAP factors and a PDF report.
- **Historique**: past assessments per patient, with creatinine and hemoglobin charts.
- **À propos du modèle**: dataset, limitations and the metrics exported by the notebook.

## Tests

```powershell
.venv\Scripts\python.exe -m pytest
```

Tests use a temporary database and never touch `db/ckd_dashboard.db`.

## Data and configuration

- Database: `db/ckd_dashboard.db` (SQLite, created on first run, ignored by Git).
  Set `CKD_DATABASE_URL` to use another file, for example
  `sqlite:///C:/path/to/other.db`.
- Field labels and choices: `config/fields.py`.
- Input limits: `config/limits.py`. **These must be reviewed by a qualified
  person.** They are the observed extremes of the UCI dataset, not clinical ranges.
- Model metrics: `reference/notebook_outputs/*.csv`, shown as exported, never recomputed.
- Look: `.streamlit/config.toml` (colors, fonts) and `static/style.css`, taken from the
  project presentation. Logo and fonts (Playfair Display, Open Sans, OFL licence) are in
  `static/` and served locally.

## Project layout

```
app.py            entry point, navigation, logout
pages/            Streamlit pages; _common.py holds the login guard and result display
services/         prediction, validation, explanation (SHAP), report (PDF), auth, workflow
db/               SQLAlchemy tables and repository
config/           fields, French labels, input limits
scripts/          create_user.py
models/           trusted model files (never uploaded by users)
reference/        notebook, dataset and notebook outputs
tests/            pytest suite
```

## Limits

- 400 records from a single UCI source; the 80-record test set gives perfect
  scores, which is probably optimistic.
- SHAP factors describe how the model reached its output, not the cause of disease.
- Whether `bp` is diastolic pressure is still to be confirmed.
