"""Record-level validation rules for outpatient/inpatient register rows."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .cleaning import parse_age, parse_date
from .icd10 import is_valid_format, lookup

DEFAULT_REQUIRED = ("patient_name", "age", "sex", "visit_date", "diagnosis")


@dataclass
class Issue:
    row: int                 # 1-based data row number
    field: str
    severity: str            # "error" | "warning"
    message: str

    def __str__(self) -> str:
        return f"row {self.row}: [{self.severity}] {self.field} — {self.message}"


@dataclass
class ValidationReport:
    total: int
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def valid_rows(self) -> int:
        bad = {i.row for i in self.errors}
        return self.total - len(bad)

    @property
    def ok(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        return (f"{self.total} records, {self.valid_rows} valid, "
                f"{len(self.errors)} errors, {len(self.warnings)} warnings")


def _get(record: dict, *names: str):
    for n in names:
        if n in record and record[n] not in (None, ""):
            return record[n]
    return None


def validate_records(records: list[dict],
                     required: tuple[str, ...] = DEFAULT_REQUIRED,
                     today: date | None = None) -> ValidationReport:
    today = today or date.today()
    report = ValidationReport(total=len(records))
    seen_ids: dict[str, int] = {}

    for idx, raw in enumerate(records, start=1):
        r = {str(k).strip().lower().replace(" ", "_"): v for k, v in raw.items()}

        for name in required:
            aliases = {"patient_name": ("patient_name", "name"),
                       "diagnosis": ("diagnosis", "diagnosis_code", "icd10"),
                       "visit_date": ("visit_date", "date")}.get(name, (name,))
            if _get(r, *aliases) is None:
                report.issues.append(Issue(idx, name, "error", "required field is missing"))

        age_raw = _get(r, "age")
        if age_raw is not None:
            age = parse_age(age_raw)
            if age is None:
                report.issues.append(Issue(idx, "age", "error", f"not a number: {age_raw!r}"))
            elif not 0 <= age <= 120:
                report.issues.append(Issue(idx, "age", "error", f"implausible age: {age}"))

        sex = _get(r, "sex", "gender")
        if sex is not None and str(sex).strip().upper() not in ("M", "F", "MALE", "FEMALE"):
            report.issues.append(Issue(idx, "sex", "error", f"expected M/F, got {sex!r}"))

        visit = _get(r, "visit_date", "date")
        if visit is not None:
            parsed = parse_date(visit)
            if parsed is None:
                report.issues.append(Issue(idx, "visit_date", "error",
                                           f"unrecognised date: {visit!r}"))
            elif parsed > today:
                report.issues.append(Issue(idx, "visit_date", "error",
                                           f"visit date is in the future: {parsed}"))
            elif parsed.year < 1990:
                report.issues.append(Issue(idx, "visit_date", "warning",
                                           f"very old visit date: {parsed}"))

        diag = _get(r, "diagnosis", "diagnosis_code", "icd10")
        if diag is not None:
            if not is_valid_format(str(diag)):
                report.issues.append(Issue(idx, "diagnosis", "error",
                                           f"not a valid ICD-10 code: {diag!r}"))
            elif lookup(str(diag)) is None:
                report.issues.append(Issue(idx, "diagnosis", "warning",
                                           f"valid format but not in bundled ICD-10 subset: {diag}"))

        pid = _get(r, "patient_id", "id", "op_number")
        if pid is not None:
            pid = str(pid)
            if pid in seen_ids:
                report.issues.append(Issue(idx, "patient_id", "warning",
                                           f"duplicate patient_id {pid!r} "
                                           f"(first seen row {seen_ids[pid]})"))
            else:
                seen_ids[pid] = idx

        # Cross-field plausibility: pregnancy codes need a female patient.
        if diag and str(diag).upper().startswith("O") and \
                str(sex or "").strip().upper() in ("M", "MALE"):
            report.issues.append(Issue(idx, "diagnosis", "error",
                                       "pregnancy (O-code) recorded for a male patient"))
    return report
