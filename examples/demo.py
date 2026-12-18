"""AfyaKit demo on synthetic data. Run:  python examples/demo.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from afyakit import (clean_records, find_probable_duplicates, monthly_summary,
                     read_records, render_markdown, score_records,
                     validate_records)
from afyakit.dhis2 import build_data_value_set, summary_to_values

DATA = Path(__file__).parent / "data" / "sample_register.csv"


def main() -> None:
    records = read_records(DATA)
    print(f"Loaded {len(records)} synthetic register rows\n")

    report = validate_records(records)
    print("== Validation ==")
    for issue in report.issues:
        print(" ", issue)
    print(" ", report.summary(), "\n")

    print("== Data quality ==")
    print(score_records(records).render(), "\n")

    cleaned = clean_records(records)
    print("== Probable duplicates (after cleaning) ==")
    for pair in find_probable_duplicates(cleaned):
        print(f"  rows {pair['first'] + 1} & {pair['second'] + 1}: "
              f"{pair['name_a']} ~ {pair['name_b']} ({pair['similarity']})")
    print()

    summary = monthly_summary(cleaned, period="2026-11")
    print(render_markdown(summary, facility="Juja Health Centre (synthetic)"))

    print("== DHIS2 payload (placeholder UIDs) ==")
    values = {"total_attendances": summary["total"]}
    payload = build_data_value_set(
        org_unit="JujaHC00001", period="202611", values=values,
        data_element_map={"total_attendances": "TotAttend01"})
    print(json.dumps(payload, indent=2))
    print("\nIndicators available for mapping:", sorted(summary_to_values(summary)))


if __name__ == "__main__":
    main()
