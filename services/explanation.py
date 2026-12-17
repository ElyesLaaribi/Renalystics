"""SHAP contributions grouped back to the original input fields.

They describe how the model reached its output, not the cause of disease.
"""

import numpy as np
import shap

from services.prediction import ModelArtifacts, build_input_frame
from services.records import Factor

TOP_FACTORS = 5


class Explainer:
    """TreeExplainer on the fitted classifier, applied after the fitted preprocessing."""

    def __init__(self, artifacts: ModelArtifacts):
        self.artifacts = artifacts
        self.preprocessor = artifacts.pipeline[:-1]
        classifier = artifacts.pipeline[-1]
        self.tree_explainer = shap.TreeExplainer(classifier)
        self.class_index = [int(item) for item in classifier.classes_].index(1)
        self.source_fields = encoded_source_fields(self.preprocessor[-1])

    def contributions(self, values: dict) -> tuple[float, dict[str, float]]:
        """Base value and per-field contributions to the CKD probability."""

        frame = build_input_frame(self.artifacts, values)
        encoded = np.asarray(self.preprocessor.transform(frame), dtype=float)
        if encoded.shape[1] != len(self.source_fields):
            raise RuntimeError("Encoded column count does not match the preprocessing map.")

        raw = self.tree_explainer.shap_values(encoded)
        per_column = raw[self.class_index][0] if isinstance(raw, list) else raw[0, :, self.class_index]
        expected = np.atleast_1d(self.tree_explainer.expected_value)
        base = float(expected[self.class_index]) if expected.size > 1 else float(expected[0])

        grouped = {name: 0.0 for name in self.artifacts.feature_columns}
        for source, value in zip(self.source_fields, per_column):
            grouped[source] += float(value)
        return base, grouped

    def top_factors(self, values: dict, limit: int = TOP_FACTORS) -> list[Factor]:
        _, grouped = self.contributions(values)
        ranked = sorted(grouped.items(), key=lambda item: abs(item[1]), reverse=True)
        return [Factor(field=name, contribution=value) for name, value in ranked[:limit] if value != 0]


def encoded_source_fields(column_transformer) -> list[str]:
    """Original field name for every column the ColumnTransformer outputs."""

    sources: list[str] = []
    for _name, transformer, columns in column_transformer.transformers_:
        if transformer == "drop" or len(columns) == 0:
            continue
        if transformer == "passthrough":
            sources.extend(columns)
            continue
        last_step = transformer[-1] if hasattr(transformer, "steps") else transformer
        categories = getattr(last_step, "categories_", None)
        if categories is None:
            sources.extend(columns)
        else:
            if getattr(last_step, "drop_idx_", None) is not None:
                raise RuntimeError("OneHotEncoder with drop is not supported by this mapping.")
            for column, values in zip(columns, categories):
                sources.extend([column] * len(values))
    return sources
