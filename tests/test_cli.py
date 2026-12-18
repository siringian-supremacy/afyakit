import json
from pathlib import Path

from afyakit.cli import main

SAMPLE = Path(__file__).parent.parent / "examples" / "data" / "sample_register.csv"


def test_cli_validate_sample(capsys):
    code = main(["validate", str(SAMPLE)])
    out = capsys.readouterr().out
    assert "124 records" in out
    assert code == 1  # sample deliberately contains errors


def test_cli_score_json(capsys):
    assert main(["score", str(SAMPLE), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert 0 <= data["overall"] <= 100 and data["total"] == 124


def test_cli_clean(tmp_path, capsys):
    out_file = tmp_path / "clean.csv"
    assert main(["clean", str(SAMPLE), "-o", str(out_file)]) == 0
    assert out_file.exists() and "Amina Mwangi" in out_file.read_text()


def test_cli_dedupe(capsys):
    assert main(["dedupe", str(SAMPLE)]) == 0
    assert "duplicate" in capsys.readouterr().out


def test_cli_report(capsys):
    assert main(["report", str(SAMPLE), "--period", "2026-11"]) == 0
    out = capsys.readouterr().out
    assert "Monthly summary — 2026-11" in out


def test_cli_icd10_lookup_and_search(capsys):
    assert main(["icd10", "lookup", "B54"]) == 0
    assert "Unspecified malaria" in capsys.readouterr().out
    assert main(["icd10", "search", "malaria"]) == 0
    assert "B50" in capsys.readouterr().out
    assert main(["icd10", "lookup", "Q99"]) == 1


def test_cli_dhis2(tmp_path, capsys):
    mapping = tmp_path / "map.json"
    # Map every indicator the sample produces to a placeholder UID.
    from afyakit import clean_records, monthly_summary, read_records
    from afyakit.dhis2 import summary_to_values
    summary = monthly_summary(clean_records(read_records(SAMPLE)), period="2026-11")
    mapping.write_text(json.dumps(
        {name: f"DE{i:09d}" for i, name in enumerate(summary_to_values(summary))}))
    out_file = tmp_path / "payload.json"
    code = main(["dhis2", str(SAMPLE), "--org-unit", "JujaHC00001",
                 "--period", "2026-11", "--map", str(mapping),
                 "-o", str(out_file)])
    assert code == 0
    payload = json.loads(out_file.read_text())
    assert payload["period"] == "202611" and payload["dataValues"]
