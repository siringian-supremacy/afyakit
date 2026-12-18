"""Monthly aggregate reports (MOH-705-style tallies) from line-list data."""
from __future__ import annotations

from collections import Counter

from .cleaning import parse_age, parse_date
from .icd10 import lookup, normalize_code

AGE_BANDS = [(0, 0, "<1"), (1, 4, "1-4"), (5, 9, "5-9"), (10, 14, "10-14"),
             (15, 19, "15-19"), (20, 24, "20-24"), (25, 49, "25-49"),
             (50, 59, "50-59"), (60, 200, "60+")]


def age_band(age) -> str:
    a = parse_age(age)
    if a is None:
        return "unknown"
    for lo, hi, label in AGE_BANDS:
        if lo <= a <= hi:
            return label
    return "unknown"


def monthly_summary(records: list[dict], period: str | None = None) -> dict:
    """Aggregate counts. ``period`` is ``YYYY-MM``; None means all records."""
    by_diagnosis: Counter = Counter()
    by_sex: Counter = Counter()
    by_band: Counter = Counter()
    by_facility: Counter = Counter()
    total = 0
    for raw in records:
        r = {str(k).strip().lower().replace(" ", "_"): v for k, v in raw.items()}
        if period:
            d = parse_date(r.get("visit_date") or r.get("date"))
            if d is None or d.strftime("%Y-%m") != period:
                continue
        total += 1
        diag = normalize_code(str(r.get("diagnosis") or r.get("diagnosis_code")
                                  or r.get("icd10") or ""))[:3]
        by_diagnosis[diag or "unknown"] += 1
        by_sex[str(r.get("sex") or r.get("gender") or "unknown").upper()[:1] or "unknown"] += 1
        by_band[age_band(r.get("age"))] += 1
        by_facility[str(r.get("facility") or "unknown")] += 1
    return {"period": period or "all", "total": total,
            "by_diagnosis": dict(by_diagnosis.most_common()),
            "by_sex": dict(by_sex), "by_age_band": dict(by_band),
            "by_facility": dict(by_facility)}


def render_markdown(summary: dict, facility: str = "") -> str:
    title = f"# Monthly summary — {summary['period']}"
    if facility:
        title += f" — {facility}"
    lines = [title, "", f"**Total attendances:** {summary['total']}", "",
             "## By diagnosis (ICD-10)", "",
             "| Code | Condition | Cases |", "|---|---|---:|"]
    for code, count in summary["by_diagnosis"].items():
        entry = lookup(code)
        lines.append(f"| {code} | {entry.title if entry else '—'} | {count} |")
    lines += ["", "## By sex", "", "| Sex | Cases |", "|---|---:|"]
    lines += [f"| {k} | {v} |" for k, v in sorted(summary["by_sex"].items())]
    lines += ["", "## By age band", "", "| Age band | Cases |", "|---|---:|"]
    order = [label for _, _, label in AGE_BANDS] + ["unknown"]
    lines += [f"| {b} | {summary['by_age_band'][b]} |"
              for b in order if b in summary["by_age_band"]]
    lines += ["", "_Generated offline by AfyaKit. Verify before submission._", ""]
    return "\n".join(lines)
