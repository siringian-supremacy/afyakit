import json
import zipfile
from datetime import date

import pytest

from afyakit import (clean_record, clean_records, find_exact_duplicates,
                     find_probable_duplicates, lookup, monthly_summary,
                     read_records, render_markdown, score_records, search,
                     validate_records, write_records)
from afyakit.cleaning import normalize_name, normalize_sex, parse_age, parse_date
from afyakit.dhis2 import build_data_value_set, is_uid, summary_to_values, validate_period
from afyakit.icd10 import chapter_for, is_valid_format, normalize_code
from afyakit.report import age_band

GOOD = {"patient_id": "OP-1", "patient_name": "Amina Mwangi", "age": 29,
        "sex": "F", "visit_date": "2026-11-03", "diagnosis": "B54"}


# ---------- ICD-10 ----------
def test_lookup_known_code():
    e = lookup("B54")
    assert e.title == "Unspecified malaria"
    assert "infectious" in e.chapter


def test_lookup_subcode_falls_back_to_block():
    assert lookup("B50.9").title.startswith("Plasmodium falciparum")


def test_lookup_unknown_returns_none():
    assert lookup("Q99") is None


def test_normalize_code_inserts_dot():
    assert normalize_code("b509") == "B50.9"
    assert normalize_code(" j06 ") == "J06"


@pytest.mark.parametrize("code,ok", [("B54", True), ("B50.9", True), ("XYZ", False),
                                     ("54B", False), ("", False), ("B5", False)])
def test_code_format(code, ok):
    assert is_valid_format(code) is ok


def test_search_malaria():
    codes = [e.code for e in search("malaria")]
    assert "B54" in codes and "B50" in codes


def test_search_empty():
    assert search("") == []


def test_chapter_for_pregnancy():
    assert chapter_for("O80").startswith("XV")


# ---------- cleaning ----------
def test_parse_date_formats():
    assert parse_date("03/11/2026") == date(2026, 11, 3)
    assert parse_date("2026-11-03") == date(2026, 11, 3)
    assert parse_date("3 Nov 2026") == date(2026, 11, 3)
    assert parse_date("not a date") is None
    assert parse_date("") is None


@pytest.mark.parametrize("raw,expected", [("male", "M"), ("F", "F"), ("female", "F"),
                                          ("1", "M"), ("?", "")])
def test_normalize_sex(raw, expected):
    assert normalize_sex(raw) == expected


def test_normalize_name():
    assert normalize_name("  amina   MWANGI ") == "Amina Mwangi"
    assert normalize_name("mary-jane o'brien") == "Mary-jane O'brien"


def test_parse_age():
    assert parse_age("29") == 29
    assert parse_age("29.0") == 29
    assert parse_age("abc") is None


def test_clean_record_normalises_everything():
    out = clean_record({"Patient Name": "amina mwangi", "Sex": "female",
                        "Visit Date": "03/11/2026", "Age": "29", "Diagnosis": "b54"})
    assert out == {"patient_name": "Amina Mwangi", "sex": "F",
                   "visit_date": "2026-11-03", "age": 29, "diagnosis": "B54"}


def test_exact_duplicates():
    rows = clean_records([GOOD, dict(GOOD), {**GOOD, "patient_name": "Other Person"}])
    assert find_exact_duplicates(rows) == [[0, 1]]


def test_probable_duplicates_name_variants():
    rows = clean_records([GOOD, {**GOOD, "patient_id": "OP-2",
                                 "patient_name": "Amina Mwangii"}])
    pairs = find_probable_duplicates(rows)
    assert len(pairs) == 1 and pairs[0]["similarity"] > 0.88


def test_probable_duplicates_respect_age():
    rows = clean_records([GOOD, {**GOOD, "age": 64, "patient_name": "Amina Mwangii"}])
    assert find_probable_duplicates(rows) == []


# ---------- validation ----------
def test_valid_record_passes():
    report = validate_records([GOOD], today=date(2026, 12, 1))
    assert report.ok and report.valid_rows == 1


def test_missing_required_field_is_error():
    report = validate_records([{**GOOD, "patient_name": ""}])
    assert any(i.field == "patient_name" and i.severity == "error" for i in report.issues)


def test_implausible_age_and_bad_sex_and_bad_code():
    bad = {**GOOD, "age": 250, "sex": "X", "diagnosis": "XYZ"}
    fields = {i.field for i in validate_records([bad]).errors}
    assert {"age", "sex", "diagnosis"} <= fields


def test_future_visit_date_is_error():
    report = validate_records([{**GOOD, "visit_date": "2027-01-01"}],
                              today=date(2026, 12, 1))
    assert any("future" in i.message for i in report.errors)


def test_pregnancy_code_for_male_is_error():
    report = validate_records([{**GOOD, "sex": "M", "diagnosis": "O80"}])
    assert any("pregnancy" in i.message for i in report.errors)


def test_duplicate_patient_id_warns():
    report = validate_records([GOOD, dict(GOOD)])
    assert any("duplicate patient_id" in i.message for i in report.warnings)


def test_unknown_but_wellformed_code_warns_not_errors():
    report = validate_records([{**GOOD, "diagnosis": "Q99"}])
    assert report.ok and report.warnings


# ---------- quality ----------
def test_perfect_data_scores_high():
    score = score_records([GOOD, {**GOOD, "patient_id": "OP-2",
                                  "patient_name": "Brian Otieno"}])
    assert score.overall >= 90 and score.grade == "A"


def test_empty_data_scores_zero():
    assert score_records([]).overall == 0


def test_messy_data_scores_lower():
    messy = [{**GOOD, "age": "", "sex": "", "diagnosis": "??"}]
    assert score_records(messy).overall < score_records([GOOD]).overall


def test_score_render_contains_grade():
    assert "OVERALL" in score_records([GOOD]).render()


# ---------- report ----------
def test_age_bands():
    assert age_band(0) == "<1"
    assert age_band(3) == "1-4"
    assert age_band(29) == "25-49"
    assert age_band("x") == "unknown"


def test_monthly_summary_filters_period():
    rows = clean_records([GOOD, {**GOOD, "patient_id": "OP-2",
                                 "visit_date": "2026-10-03", "diagnosis": "J06"}])
    s = monthly_summary(rows, period="2026-11")
    assert s["total"] == 1 and s["by_diagnosis"] == {"B54": 1}
    assert monthly_summary(rows)["total"] == 2


def test_render_markdown_has_condition_names():
    md = render_markdown(monthly_summary([GOOD], period="2026-11"))
    assert "Unspecified malaria" in md and "Total attendances:** 1" in md


# ---------- DHIS2 ----------
def test_period_validation():
    assert validate_period("202611")
    assert not validate_period("202613")
    assert not validate_period("2026-11")


def test_uid_validation():
    assert is_uid("TotAttend01")
    assert not is_uid("short")
    assert not is_uid("1TotAttend0")


def test_build_payload_with_mapping():
    payload = build_data_value_set("OrgUnit0001", "202611",
                                   {"total_attendances": 42},
                                   {"total_attendances": "TotAttend01"})
    assert payload["dataValues"] == [{"dataElement": "TotAttend01", "value": 42}]


def test_build_payload_rejects_unmapped():
    with pytest.raises(ValueError, match="no DHIS2 dataElement UID"):
        build_data_value_set("OrgUnit0001", "202611", {"mystery": 1})


def test_build_payload_rejects_bad_period_and_negative():
    with pytest.raises(ValueError):
        build_data_value_set("OrgUnit0001", "2026-11", {"TotAttend01": 1})
    with pytest.raises(ValueError):
        build_data_value_set("OrgUnit0001", "202611", {"TotAttend01": -1})


def test_summary_to_values():
    values = summary_to_values(monthly_summary([GOOD], period="2026-11"))
    assert values["total_attendances"] == 1
    assert values["diagnosis_B54"] == 1


# ---------- IO ----------
def test_csv_roundtrip(tmp_path):
    path = tmp_path / "r.csv"
    write_records([GOOD], path)
    rows = read_records(path)
    assert rows[0]["patient_name"] == "Amina Mwangi"


def test_json_roundtrip(tmp_path):
    path = tmp_path / "r.json"
    write_records([GOOD], path)
    assert read_records(path)[0]["age"] == 29


def test_unsupported_extension(tmp_path):
    path = tmp_path / "r.parquet"
    path.write_text("x")
    with pytest.raises(ValueError):
        read_records(path)


def test_xlsx_reader(tmp_path):
    """Build a minimal .xlsx by hand and read it back — no openpyxl needed."""
    shared = ('<?xml version="1.0"?><sst xmlns="http://schemas.openxmlformats.org/'
              'spreadsheetml/2006/main" count="4" uniqueCount="4">'
              "<si><t>patient_name</t></si><si><t>age</t></si>"
              "<si><t>Amina Mwangi</t></si><si><t>29</t></si></sst>")
    sheet = ('<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/'
             'spreadsheetml/2006/main"><sheetData>'
             '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
             '<row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2"><v>29</v></c></row>'
             "</sheetData></worksheet>")
    path = tmp_path / "register.xlsx"
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("xl/sharedStrings.xml", shared)
        zf.writestr("xl/worksheets/sheet1.xml", sheet)
    rows = read_records(path)
    assert rows == [{"patient_name": "Amina Mwangi", "age": "29"}]
