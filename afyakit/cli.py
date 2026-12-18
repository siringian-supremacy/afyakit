"""AfyaKit command-line interface: ``afyakit <command> ...``"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .cleaning import clean_records, find_exact_duplicates, find_probable_duplicates
from .dhis2 import build_data_value_set, summary_to_values
from .icd10 import lookup, search
from .io_utils import read_records, write_records
from .quality import score_records
from .report import monthly_summary, render_markdown
from .validation import validate_records


def _load(path: str) -> list[dict]:
    try:
        return read_records(path)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc


def cmd_validate(args) -> int:
    records = _load(args.file)
    report = validate_records(records)
    for issue in report.issues[: args.limit]:
        print(issue)
    if len(report.issues) > args.limit:
        print(f"... and {len(report.issues) - args.limit} more")
    print(report.summary())
    return 0 if report.ok else 1


def cmd_score(args) -> int:
    records = _load(args.file)
    score = score_records(records)
    print(json.dumps(score.as_dict(), indent=2) if args.json else score.render())
    return 0


def cmd_clean(args) -> int:
    records = clean_records(_load(args.file))
    out = args.output or str(Path(args.file).with_suffix(".clean.csv"))
    write_records(records, out)
    print(f"cleaned {len(records)} records -> {out}")
    return 0


def cmd_dedupe(args) -> int:
    records = clean_records(_load(args.file))
    exact = find_exact_duplicates(records)
    probable = find_probable_duplicates(records, threshold=args.threshold)
    print(f"exact duplicate groups: {len(exact)}")
    for group in exact:
        print(f"  rows {[i + 1 for i in group]}")
    print(f"probable duplicate pairs: {len(probable)}")
    for pair in probable:
        print(f"  rows {pair['first'] + 1} & {pair['second'] + 1}: "
              f"{pair['name_a']!r} ~ {pair['name_b']!r} ({pair['similarity']})")
    return 0


def cmd_report(args) -> int:
    records = clean_records(_load(args.file))
    summary = monthly_summary(records, period=args.period)
    text = render_markdown(summary, facility=args.facility or "")
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"report -> {args.output} ({summary['total']} attendances)")
    else:
        print(text)
    return 0


def cmd_icd10(args) -> int:
    if args.action == "lookup":
        entry = lookup(args.term)
        if entry is None:
            print(f"no bundled ICD-10 entry for {args.term!r}")
            return 1
        print(f"{entry.code}  {entry.title}\n  chapter: {entry.chapter}")
        return 0
    results = search(args.term)
    for entry in results:
        print(f"{entry.code}  {entry.title}")
    print(f"{len(results)} result(s)")
    return 0 if results else 1


def cmd_dhis2(args) -> int:
    records = clean_records(_load(args.file))
    summary = monthly_summary(records, period=args.period)
    mapping = json.loads(Path(args.map).read_text()) if args.map else None
    try:
        payload = build_data_value_set(args.org_unit, args.period.replace("-", ""),
                                       summary_to_values(summary),
                                       data_element_map=mapping)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(payload, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"DHIS2 payload -> {args.output} "
              f"({len(payload['dataValues'])} data values)")
    else:
        print(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="afyakit",
        description="Offline health-facility data quality toolkit "
                    "(validation, ICD-10, scoring, reports, DHIS2 payloads).")
    p.add_argument("--version", action="version", version=f"afyakit {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    v = sub.add_parser("validate", help="check records against quality rules")
    v.add_argument("file"); v.add_argument("--limit", type=int, default=50)
    v.set_defaults(func=cmd_validate)

    s = sub.add_parser("score", help="data-quality score (0-100)")
    s.add_argument("file"); s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_score)

    c = sub.add_parser("clean", help="normalise names/dates/sex/codes to a new CSV")
    c.add_argument("file"); c.add_argument("-o", "--output")
    c.set_defaults(func=cmd_clean)

    d = sub.add_parser("dedupe", help="find exact and probable duplicate rows")
    d.add_argument("file"); d.add_argument("--threshold", type=float, default=0.88)
    d.set_defaults(func=cmd_dedupe)

    r = sub.add_parser("report", help="monthly aggregate report (Markdown)")
    r.add_argument("file"); r.add_argument("--period", help="YYYY-MM")
    r.add_argument("--facility"); r.add_argument("-o", "--output")
    r.set_defaults(func=cmd_report)

    i = sub.add_parser("icd10", help="ICD-10 lookup / search (offline subset)")
    i.add_argument("action", choices=["lookup", "search"]); i.add_argument("term")
    i.set_defaults(func=cmd_icd10)

    h = sub.add_parser("dhis2", help="build a DHIS2 dataValueSets JSON payload")
    h.add_argument("file"); h.add_argument("--org-unit", required=True)
    h.add_argument("--period", required=True, help="YYYY-MM")
    h.add_argument("--map", help="JSON file: indicator name -> dataElement UID")
    h.add_argument("-o", "--output")
    h.set_defaults(func=cmd_dhis2)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
