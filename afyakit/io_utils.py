"""Read/write CSV, TSV, JSON and .xlsx — standard library only.

The .xlsx reader parses the Office Open XML zip directly (shared strings +
first worksheet), so a facility can hand AfyaKit the Excel file it already
has, on a laptop with no pip access. It intentionally supports the common
case: one header row, plain cell values, dates as ISO strings or Excel
serials are passed through for the cleaning layer to interpret.
"""
from __future__ import annotations

import csv
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def read_records(path: str | Path) -> list[dict]:
    p = Path(path)
    suffix = p.suffix.lower()
    if suffix in (".csv", ".tsv"):
        dialect = "excel-tab" if suffix == ".tsv" else "excel"
        with p.open(newline="", encoding="utf-8-sig") as fh:
            return [dict(row) for row in csv.DictReader(fh, dialect=dialect)]
    if suffix == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("records", [])
        return list(data)
    if suffix == ".xlsx":
        return _read_xlsx(p)
    raise ValueError(f"unsupported file type: {suffix} (use .csv, .tsv, .json or .xlsx)")


def write_records(records: list[dict], path: str | Path) -> Path:
    p = Path(path)
    if p.suffix.lower() == ".json":
        p.write_text(json.dumps(records, indent=2, default=str), encoding="utf-8")
        return p
    fields: list[str] = []
    for r in records:
        for k in r:
            if k not in fields:
                fields.append(k)
    with p.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    return p


def _col_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref).group(0)  # type: ignore[union-attr]
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def _read_xlsx(path: Path) -> list[dict]:
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", _NS):
                shared.append("".join(t.text or "" for t in si.iter(
                    "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
        sheet_name = next((n for n in names
                           if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)), None)
        if sheet_name is None:
            raise ValueError("no worksheet found in .xlsx file")
        sheet = ET.fromstring(zf.read(sheet_name))

    rows: list[list[str]] = []
    for row in sheet.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
        cells: dict[int, str] = {}
        for c in row.findall("m:c", _NS):
            idx = _col_index(c.get("r", "A1"))
            v = c.find("m:v", _NS)
            inline = c.find("m:is/m:t", _NS)
            if c.get("t") == "s" and v is not None and v.text is not None:
                cells[idx] = shared[int(v.text)]
            elif inline is not None:
                cells[idx] = inline.text or ""
            elif v is not None:
                cells[idx] = v.text or ""
            else:
                cells[idx] = ""
        if cells:
            rows.append([cells.get(i, "") for i in range(max(cells) + 1)])
    if not rows:
        return []
    header = [h.strip() for h in rows[0]]
    return [dict(zip(header, r + [""] * (len(header) - len(r)))) for r in rows[1:]]
