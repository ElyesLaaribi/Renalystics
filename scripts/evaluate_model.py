"""Evaluate the deployed CKD pipeline. Prints a report; changes nothing.

Usage:  .venv\\Scripts\\python scripts\\evaluate_model.py [--noise 0.05] [--repeats 50]

Read the warnings in the output. The deployed model was refit on all labelled
records, so figures computed on the UCI file are NOT test-set performance.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config.fields import FIELDS, REQUIRED_FIELDS  # noqa: E402
from services.evaluation import classification_metrics, flip_rate, load_uci_arff  # noqa: E402
from services.model_info import load_metric_tables  # noqa: E402
from services.prediction import load_artifacts  # noqa: E402
from services.validation import validate_assessment  # noqa: E402


def section(title: str) -> None:
    print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--noise", type=float, nargs="+", default=[0.01, 0.05, 0.10])
    parser.add_argument("--repeats", type=int, default=50)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    artifacts = load_artifacts()
    pipeline = artifacts.pipeline
    data = load_uci_arff(columns=artifacts.feature_columns)
    X, y = data.features, data.target

    section("1. Performance on the held-out test set (copied from notebook outputs)")
    tables = {table.source: table for table in load_metric_tables()}
    test_table = tables["reference/notebook_outputs/final_test_results.csv"].frame
    if test_table is None:
        print("non disponible")
    else:
        print(test_table.to_string(index=False))
    print(
        "\nThese are the only unbiased figures available. They come from the model\n"
        "trained on the notebook's 80% split, before it was refit on all records."
    )

    section("2. Resubstitution on the UCI file (records SEEN in training)")
    print(f"Parsed records: {len(X)}  (skipped malformed lines: {data.skipped_lines})")
    proba = pipeline.predict_proba(X)[:, list(pipeline.classes_).index(1)]
    predicted = pipeline.predict(X)
    metrics = classification_metrics(y, predicted, proba)
    for name, value in metrics.items():
        print(f"  {name:<18} {value:.4f}" if isinstance(value, float) else f"  {name:<18} {value}")
    print("\nWARNING: optimistic by construction. Do not report as model performance.")

    section("3. Medical errors on the UCI file (seen records)")
    errors = X.assign(true=y, predicted=predicted, probability_ckd=proba.round(3))
    false_negatives = errors[(errors.true == 1) & (errors.predicted == 0)]
    false_positives = errors[(errors.true == 0) & (errors.predicted == 1)]
    print(f"False negatives (CKD predicted NOT CKD): {len(false_negatives)}")
    print(f"False positives (NOT CKD predicted CKD): {len(false_positives)}")
    columns = ["sc", "hemo", "sg", "al", "probability_ckd"]
    if len(false_negatives):
        print(false_negatives[columns].to_string())
    if len(false_positives):
        print(false_positives[columns].to_string())
    borderline = errors[(errors.probability_ckd > 0.3) & (errors.probability_ckd < 0.7)]
    print(f"Records with probability between 0.3 and 0.7: {len(borderline)}")

    section("4. Robustness to small numeric perturbations (continuous fields only)")
    print(f"{args.repeats} random draws per record, uniform factor in [1-noise, 1+noise].")
    rows = []
    for noise in args.noise:
        result = flip_rate(pipeline, X, noise, args.repeats, seed=args.seed)
        rows.append({
            "noise": f"+/-{noise:.0%}",
            "flip rate": f"{result['flip_rate']:.4f}",
            "records ever flipped": f"{result['records_ever_flipped']}/{result['records']}",
            "max probability shift": f"{result['max_probability_shift']:.3f}",
        })
    print(pd.DataFrame(rows).to_string(index=False))
    print("No pass/fail threshold is set: what counts as stable is a team decision.")

    section("5. How the app's minimum-data rule treats the UCI records")
    refused = 0
    for _, row in X.iterrows():
        raw = {name: ("" if pd.isna(row[name]) else row[name]) for name in FIELDS}
        if validate_assessment("EVAL", raw).errors:
            refused += 1
    print(f"Records the form would refuse (missing one of {', '.join(REQUIRED_FIELDS)} "
          f"or outside limits): {refused}/{len(X)}")

    section("6. Generalisation on an external dataset")
    print("non disponible (no external dataset in the project)")


if __name__ == "__main__":
    main()
