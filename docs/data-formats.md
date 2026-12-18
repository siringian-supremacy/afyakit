# Data formats

## Input register (CSV / TSV / JSON / XLSX)
One row per attendance, header row required. Column names are matched
case-insensitively with spaces treated as underscores.

| Column | Aliases | Required | Notes |
|---|---|---|---|
| `patient_name` | `name` | ✅ | Free text; cleaned to title case |
| `age` | | ✅ | Years, 0–120 |
| `sex` | `gender` | ✅ | `M`/`F` (also accepts `male`/`female`/`1`/`2` when cleaning) |
| `visit_date` | `date` | ✅ | ISO preferred; 9 common formats recognised |
| `diagnosis` | `diagnosis_code`, `icd10` | ✅ | ICD-10 code, e.g. `B54`, `B50.9` |
| `patient_id` | `id`, `op_number` | | Used for duplicate-ID warnings |
| `facility` | | | Used in report grouping |

Extra columns pass through cleaning untouched (trimmed).

## XLSX support
The reader parses the first worksheet of an `.xlsx` file using only the
standard library (shared strings + inline values). Formulas are read as
their cached values; merged header cells and multi-sheet workbooks are
out of scope — export the register sheet to CSV if in doubt.

## Outputs
- `clean` → CSV (or JSON if the output name ends in `.json`)
- `report` → Markdown
- `dhis2` → JSON `dataValueSets` payload
- `score --json` → JSON object with the four dimensions, overall, grade
