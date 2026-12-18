# Usage guide

AfyaKit works on one file at a time: a register export with one row per
attendance. Install with `pip install .`, or run from the repo root with
`python -m afyakit ...` (no installation, no dependencies).

## Commands

### `validate` — find errors before they reach DHIS2
```bash
afyakit validate register.csv
afyakit validate register.xlsx --limit 100
```
Exit code is `1` if any errors are found, so it can gate a script.

### `score` — one number for the data-review meeting
```bash
afyakit score register.csv          # human-readable bars
afyakit score register.csv --json   # machine-readable
```

### `clean` — normalise a messy export
```bash
afyakit clean register.xlsx -o register.clean.csv
```
Names are title-cased, `female`→`F`, dates→ISO, `b509`→`B50.9`.

### `dedupe` — duplicate attendances
```bash
afyakit dedupe register.csv --threshold 0.9
```

### `report` — monthly tally
```bash
afyakit report register.csv --period 2026-11 --facility "Juja Health Centre" -o nov.md
```

### `icd10` — offline code lookup
```bash
afyakit icd10 lookup B54
afyakit icd10 search pneumonia
```

### `dhis2` — build an upload-ready payload
See [dhis2-mapping.md](dhis2-mapping.md).

## Library use
Every command is a thin wrapper over the library; see the README's
Library API section and module docstrings.
