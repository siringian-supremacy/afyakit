"""Cleaning and de-duplication for messy facility register exports."""
from __future__ import annotations

import re
from datetime import date, datetime
from difflib import SequenceMatcher

from .icd10 import normalize_code

_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y", "%d.%m.%Y",
                 "%Y/%m/%d", "%d %b %Y", "%d %B %Y", "%Y-%m-%d %H:%M:%S")
_SEX = {"m": "M", "male": "M", "1": "M", "f": "F", "female": "F", "2": "F"}


def parse_date(value) -> date | None:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if not value:
        return None
    s = str(value).strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def normalize_sex(value) -> str:
    return _SEX.get(str(value or "").strip().lower(), "")


def normalize_name(value) -> str:
    s = re.sub(r"[^A-Za-z' -]", " ", str(value or ""))
    return " ".join(w.capitalize() for w in s.split())


def parse_age(value) -> int | None:
    try:
        age = int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None
    return age


def clean_record(record: dict) -> dict:
    """Return a normalised copy; unknown fields pass through trimmed."""
    out = {}
    for key, value in record.items():
        k = str(key).strip().lower().replace(" ", "_")
        v = value.strip() if isinstance(value, str) else value
        out[k] = v
    if "name" in out:
        out["name"] = normalize_name(out["name"])
    if "patient_name" in out:
        out["patient_name"] = normalize_name(out["patient_name"])
    if "sex" in out:
        out["sex"] = normalize_sex(out["sex"])
    if "gender" in out:
        out["gender"] = normalize_sex(out["gender"])
    for field in ("visit_date", "date", "dob", "date_of_birth", "admission_date"):
        if field in out:
            parsed = parse_date(out[field])
            out[field] = parsed.isoformat() if parsed else ""
    if "age" in out:
        age = parse_age(out["age"])
        out["age"] = age if age is not None else ""
    for field in ("diagnosis", "diagnosis_code", "icd10", "icd_10"):
        if field in out and out[field]:
            out[field] = normalize_code(str(out[field]))
    return out


def clean_records(records: list[dict]) -> list[dict]:
    return [clean_record(r) for r in records]


def _key(record: dict) -> tuple:
    name = (record.get("patient_name") or record.get("name") or "").lower()
    return (name, str(record.get("age", "")), record.get("sex", ""),
            str(record.get("visit_date") or record.get("date") or ""))


def find_exact_duplicates(records: list[dict]) -> list[list[int]]:
    """Groups (index lists) of records identical on name/age/sex/visit date."""
    seen: dict[tuple, list[int]] = {}
    for i, r in enumerate(records):
        k = _key(r)
        if k[0]:
            seen.setdefault(k, []).append(i)
    return [idx for idx in seen.values() if len(idx) > 1]


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def find_probable_duplicates(records: list[dict], threshold: float = 0.88) -> list[dict]:
    """Pairs with very similar names and matching age/sex — likely re-entries."""
    pairs = []
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            a, b = records[i], records[j]
            na = a.get("patient_name") or a.get("name") or ""
            nb = b.get("patient_name") or b.get("name") or ""
            if not na or not nb:
                continue
            score = similarity(na, nb)
            if score < threshold:
                continue
            if str(a.get("age", "")) != str(b.get("age", "")):
                continue
            if a.get("sex") and b.get("sex") and a["sex"] != b["sex"]:
                continue
            pairs.append({"first": i, "second": j, "name_a": na, "name_b": nb,
                          "similarity": round(score, 3)})
    return pairs
