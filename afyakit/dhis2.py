"""Build DHIS2 ``dataValueSets`` payloads from aggregate counts — offline.

DHIS2 is the health-information platform used by Kenya's Ministry of Health
(KHIS) and many other countries. Facilities with poor connectivity often
tally on paper/Excel and upload later; AfyaKit prepares a standards-shaped
JSON payload that can be POSTed to ``/api/dataValueSets`` when a connection
(or a trip to the sub-county office) is available. AfyaKit itself never
makes network calls.
"""
from __future__ import annotations

import re

_PERIOD_RE = re.compile(r"^\d{4}(0[1-9]|1[0-2])$")       # YYYYMM monthly
_UID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{10}$")        # DHIS2 11-char UID


def validate_period(period: str) -> bool:
    return bool(_PERIOD_RE.match(str(period)))


def is_uid(value: str) -> bool:
    return bool(_UID_RE.match(str(value)))


def build_data_value_set(org_unit: str, period: str,
                         values: dict[str, int | float],
                         data_element_map: dict[str, str] | None = None,
                         complete_date: str | None = None) -> dict:
    """Return a DHIS2 dataValueSets dict.

    ``values`` maps a local indicator name (or a DHIS2 dataElement UID) to a
    count. ``data_element_map`` translates local names to UIDs; unmapped
    names that are not valid UIDs raise ``ValueError`` so nothing silently
    uploads to the wrong element.
    """
    if not validate_period(period):
        raise ValueError(f"period must be YYYYMM, got {period!r}")
    if not org_unit:
        raise ValueError("org_unit is required")
    mapping = data_element_map or {}
    data_values = []
    for name, value in sorted(values.items()):
        uid = mapping.get(name, name)
        if not is_uid(uid):
            raise ValueError(
                f"no DHIS2 dataElement UID for {name!r}; "
                "supply data_element_map with your instance's UIDs")
        if value is None or float(value) < 0:
            raise ValueError(f"invalid value for {name!r}: {value!r}")
        data_values.append({"dataElement": uid, "value": value})
    payload: dict = {"orgUnit": org_unit, "period": period,
                     "dataValues": data_values}
    if complete_date:
        payload["completeDate"] = complete_date
    return payload


def summary_to_values(summary: dict) -> dict[str, int]:
    """Flatten a monthly_summary into indicator-name -> count pairs."""
    values: dict[str, int] = {"total_attendances": summary["total"]}
    for code, count in summary["by_diagnosis"].items():
        values[f"diagnosis_{code}"] = count
    for sex, count in summary["by_sex"].items():
        values[f"sex_{sex}"] = count
    return values
