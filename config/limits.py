"""Data-entry bounds for numeric fields.

REVIEW REQUIRED BY A QUALIFIED PERSON.
These are not clinical reference ranges and must not be shown as medical thresholds.

Source: minimum and maximum observed in
reference/chronic_kidney_disease.arff after numeric conversion.
397 of 400 data rows were parsed. Three rows contained an extra comma and were
skipped, so an extreme on those rows would not appear here.
Some observed extremes (for example sodium and potassium) may be errors in the
source file. Do not interpret them as acceptable clinical values.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class NumericLimit:
    minimum: float
    maximum: float


# Inclusive bounds. Pending qualified review.
LIMITS: dict[str, NumericLimit] = {
    "age": NumericLimit(2.0, 90.0),
    "bp": NumericLimit(50.0, 180.0),
    "bgr": NumericLimit(22.0, 490.0),
    "bu": NumericLimit(1.5, 391.0),
    "sc": NumericLimit(0.4, 76.0),
    "sod": NumericLimit(4.5, 163.0),
    "pot": NumericLimit(2.5, 47.0),
    "hemo": NumericLimit(3.1, 17.8),
    "pcv": NumericLimit(9.0, 54.0),
    "wbcc": NumericLimit(2200.0, 26400.0),
    "rbcc": NumericLimit(2.1, 8.0),
}
