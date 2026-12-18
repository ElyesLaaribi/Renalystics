# CKD Dashboard: instructions for an AI coding agent

## How to use this file (for the team)

1. Create a folder `ckd-dashboard/` and put this file at its root.
2. Add these files:
   - `models/best_ckd_model.joblib` (from Colab)
   - `models/model_metadata.joblib` (from Colab)
   - `reference/CKD_Complete_CRISP_DM_Google_Colab.ipynb`
3. In Colab, print the Python and library versions, and paste them into the "Versions" section below:

```python
import sys, sklearn, xgboost, joblib, numpy, pandas
print(sys.version)
for lib in (sklearn, xgboost, joblib, numpy, pandas):
    print(f"{lib.__name__}=={lib.__version__}")
```

4. Open the folder in Codex or another agent and send the "Master prompt".

## Versions (local run of the notebook, 2026-12-17)

- Python: 3.12.5
- scikit-learn: 1.10.0
- xgboost: 3.4.1
- joblib: 1.6.0
- numpy: 2.5.5
- pandas: 3.1.2

## Master prompt

> Read `AGENTS.md` completely, then inspect the files in `models/` and `reference/`. Build the CKD dashboard it describes, one phase at a time. Before writing code, give me a short plan and list anything missing or contradictory. After each phase, run the tests, show me how to check the result, and wait for my approval. Do not invent results, metrics or medical thresholds.

## Project

An academic decision-support demo where a doctor enters patient data and a trained model predicts `CKD` or `NOT CKD`. It is not a medical device.

- Runs locally on a Windows laptop; use the NVIDIA GPU for XGBoost training when available. The Streamlit UI and database run on the CPU.
- Interface language: French. Code and comments: English.
- Stack: Streamlit (multipage), SQLite with SQLAlchemy, Pydantic, bcrypt, SHAP, Plotly, ReportLab, pytest.
- No React, no separate API, no calls to Colab or any external service.

## Model contract

- `best_ckd_model.joblib` is a complete scikit-learn pipeline (preprocessing and classifier). Pass it raw values in a one-row pandas DataFrame.
- Target: `1 = CKD`, `0 = NOT CKD`.
- `model_metadata.joblib` holds `feature_columns` and `selected_model`. `feature_columns` is the source of truth for names and order.
- Do not retrain, replace, re-scale or re-encode anything.
- Missing values are `numpy.nan`. The pipeline imputes them.
- If the model cannot be loaded, stop and report the error. Do not create a substitute model.
- Load only these two trusted files with joblib. Never let users upload a model.

## Input fields

Confirm the names against `feature_columns` (for example `wbcc`/`rbcc` may appear as `wc`/`rc`).

| Group | Field | French label | Unit or values |
|---|---|---|---|
| General | age | Âge | years |
| General | bp | Pression artérielle (diastolique, à confirmer) | mm Hg |
| Urine | sg | Densité urinaire | 1.005, 1.010, 1.015, 1.020, 1.025 |
| Urine | al | Albumine | 0 to 5 |
| Urine | su | Sucre | 0 to 5 |
| Urine | rbc | Globules rouges | normal, abnormal |
| Urine | pc | Cellules de pus | normal, abnormal |
| Urine | pcc | Amas de cellules de pus | present, notpresent |
| Urine | ba | Bactéries | present, notpresent |
| Blood | bgr | Glycémie aléatoire | mg/dL |
| Blood | bu | Urée sanguine | mg/dL |
| Blood | sc | Créatinine sérique | mg/dL |
| Blood | sod | Sodium | mEq/L |
| Blood | pot | Potassium | mEq/L |
| Blood | hemo | Hémoglobine | g/dL |
| Blood | pcv | Hématocrite | % |
| Blood | wbcc | Globules blancs | cells/mm³ |
| Blood | rbcc | Numération des globules rouges | millions/mm³ |
| History | htn | Hypertension | yes, no |
| History | dm | Diabète | yes, no |
| History | cad | Maladie coronarienne | yes, no |
| Symptoms | appet | Appétit | good, poor |
| Symptoms | pe | Œdème des pieds | yes, no |
| Symptoms | ane | Anémie | yes, no |

Show French choices in the interface, but send the English values above to the model.

## Features

1. **Login:** doctor accounts with hashed passwords, created by a command-line script. No default password in the code.
2. **New assessment:** pseudonymous patient ID and the fields above, grouped. All fields start empty.
3. **Validation:** reject negative and non-numeric values. Keep range limits in one config file, marked for review by a qualified person.
4. **Minimum data:** require `sc`, `hemo`, `sg` and `al` before predicting. This is a project choice, not a clinical rule. Warn about every other missing field.
5. **Result:** predicted class, model probability if available, list of missing fields, main factors.
6. **Explanation:** use SHAP and group encoded columns back to the original fields. Say that factors describe the model, not the cause of disease.
7. **History:** past assessments per patient, with creatinine and hemoglobin charts.
8. **PDF report:** inputs, result, date, doctor, model name and disclaimer.
9. **About the model:** dataset (UCI, 400 records), limitations, and metrics copied from the notebook outputs. If outputs are absent, show "non disponible".

Branding: the app is named **Renalystics** and uses `static/logo.png`. Colors and fonts follow the project presentation (see `.streamlit/config.toml` and `static/style.css`). The former disclaimer banner was removed at the team's request on 2026-12-17, and the "À propos du modèle" page (feature 9) on 2026-12-18; the PDF report keeps the disclaimer.

## Structure

```
ckd-dashboard/
├── AGENTS.md
├── README.md
├── requirements.txt      # pinned versions
├── app.py                # entry point and login
├── pages/
├── services/             # model, validation, explanation, report
├── db/
├── config/
├── scripts/              # create_user.py
├── models/
├── reference/
└── tests/
```

Keep model and database logic out of the Streamlit pages.

## Phases and acceptance checks

| Phase | Work | Done when |
|---|---|---|
| 1 | Environment, model loading, prediction service | A test record returns a class and probability |
| 2 | Form, validation, result screen | Invalid input is refused and empty fields reach the model as missing |
| 3 | Database and history | An assessment is still there after restart |
| 4 | Login | Pages are inaccessible when logged out |
| 5 | Explanation, PDF, model page | Report matches the screen |
| 6 | Tests, README | All tests pass and a fresh setup works from the README |

## Rules

- Use fictional patient data only.
- Do not commit the database, passwords or patient data to Git.
- Ask before adding a dependency or changing the stack.
- Report failures honestly; do not skip or weaken tests to make them pass.
