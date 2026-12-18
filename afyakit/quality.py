"""Data-quality scoring: completeness, validity, uniqueness, consistency.

Modelled on the dimensions used in routine health-information data-quality
reviews (completeness, accuracy/validity, consistency, uniqueness), reduced
to checks that can run offline on a single register export.
"""
from __future__ import annotations

from dataclasses import dataclass

from .cleaning import find_exact_duplicates
from .validation import DEFAULT_REQUIRED, validate_records


@dataclass
class QualityScore:
    completeness: float   # 0-100
    validity: float
    uniqueness: float
    consistency: float
    overall: float
    grade: str
    total: int

    def as_dict(self) -> dict:
        return {k: (round(v, 1) if isinstance(v, float) else v)
                for k, v in self.__dict__.items()}

    def render(self) -> str:
        bar = lambda v: "█" * int(v // 5) + "░" * (20 - int(v // 5))  # noqa: E731
        lines = [f"Data quality — {self.total} records",
                 f"  completeness  {bar(self.completeness)} {self.completeness:5.1f}",
                 f"  validity      {bar(self.validity)} {self.validity:5.1f}",
                 f"  uniqueness    {bar(self.uniqueness)} {self.uniqueness:5.1f}",
                 f"  consistency   {bar(self.consistency)} {self.consistency:5.1f}",
                 f"  OVERALL       {bar(self.overall)} {self.overall:5.1f}  (grade {self.grade})"]
        return "\n".join(lines)


def _grade(score: float) -> str:
    return ("A" if score >= 90 else "B" if score >= 80 else
            "C" if score >= 70 else "D" if score >= 60 else "E")


def score_records(records: list[dict],
                  required: tuple[str, ...] = DEFAULT_REQUIRED) -> QualityScore:
    total = len(records)
    if total == 0:
        return QualityScore(0, 0, 0, 0, 0, "E", 0)

    filled = cells = 0
    for r in records:
        keys = {str(k).strip().lower().replace(" ", "_") for k in r}
        for name in required:
            cells += 1
            aliases = {"patient_name": ("patient_name", "name"),
                       "diagnosis": ("diagnosis", "diagnosis_code", "icd10"),
                       "visit_date": ("visit_date", "date")}.get(name, (name,))
            if any(a in keys and r.get(a) not in (None, "") or
                   any(str(k).strip().lower().replace(" ", "_") == a and v not in (None, "")
                       for k, v in r.items()) for a in aliases):
                filled += 1
    completeness = 100 * filled / cells if cells else 100.0

    report = validate_records(records, required=required)
    validity = 100 * report.valid_rows / total
    # Consistency: rows free of warnings (cross-field / plausibility flags).
    warned = {i.row for i in report.warnings}
    consistency = 100 * (total - len(warned)) / total

    dup_rows = sum(len(g) - 1 for g in find_exact_duplicates(
        [{str(k).strip().lower().replace(" ", "_"): v for k, v in r.items()}
         for r in records]))
    uniqueness = 100 * (total - dup_rows) / total

    overall = (0.35 * completeness + 0.35 * validity +
               0.15 * uniqueness + 0.15 * consistency)
    return QualityScore(completeness, validity, uniqueness, consistency,
                        overall, _grade(overall), total)
