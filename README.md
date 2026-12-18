# AfyaKit 🩺

**Offline health-facility data quality toolkit for low-resource settings.**
Zero dependencies. Runs on the laptop a clinic already has. No internet required — ever.

[![CI](https://github.com/siringian-supremacy/afyakit/actions/workflows/ci.yml/badge.svg)](https://github.com/siringian-supremacy/afyakit/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen.svg)](pyproject.toml)

> *Afya* is Kiswahili for "health". AfyaKit helps health-records officers and
> clinic staff turn messy paper-register transcriptions and Excel files into
> clean, validated, report-ready data — before it reaches DHIS2/KHIS.

---

## The problem

Kenya's health system, like many in sub-Saharan Africa, reports routine
facility data into **DHIS2** (locally KHIS — the Kenya Health Information
System). DHIS2 itself is excellent software. The weak link is upstream:

- Many dispensaries and health centres still tally outpatient registers on
  paper, then transcribe into Excel on a shared, ageing laptop.
- Connectivity is intermittent and power is not guaranteed, so
  cloud-dependent validation tools simply don't run where the data is born.
- Transcription errors — implausible ages, free-text diagnoses instead of
  ICD-10 codes, mixed date formats (`03/11/2026` vs `2026-11-03`),
  duplicate rows, pregnancy codes recorded for male patients — are usually
  discovered weeks later at sub-county data-review meetings, if at all.
- Existing data-quality tooling assumes a server, a database, pip access,
  and a data engineer. A health-records officer with a register book has
  none of those.

AfyaKit is the missing first mile: a single zero-dependency Python package
that validates, cleans, scores, de-duplicates and aggregates a register
export **entirely offline**, then prepares a standards-shaped DHIS2
`dataValueSets` payload ready to upload when connectivity allows.

## What it does

| Capability | Detail |
|---|---|
| ✅ **Validation** | Required fields, plausible ages, sex values, real/non-future dates, ICD-10 format, cross-field rules (e.g. O-codes only for female patients), duplicate patient IDs |
| 🧹 **Cleaning** | Normalises names, sex (`female`→`F`), 9 date formats → ISO, ages, ICD-10 codes (`b509`→`B50.9`) |
| 📊 **Data-quality score** | Completeness / validity / uniqueness / consistency → 0–100 with grade A–E, modelled on routine-HIS data-quality review dimensions |
| 🔁 **De-duplication** | Exact duplicate groups + probable duplicates (fuzzy name match with age/sex agreement) |
| 🔎 **ICD-10 lookup** | Bundled offline subset (~150 codes common in East African outpatient registers), chapter resolution, title search |
| 🗓️ **Monthly reports** | MOH-style tallies by diagnosis, sex and age band, rendered as Markdown |
| 🌐 **DHIS2 payloads** | Builds validated `dataValueSets` JSON (period/org-unit/UID checks) for later upload — AfyaKit itself makes **no network calls** |
| 📂 **Formats** | CSV, TSV, JSON and **.xlsx** (parsed with the standard library — no openpyxl needed) |

## Quickstart

```bash
git clone https://github.com/siringian-supremacy/afyakit.git
cd afyakit
python -m afyakit validate examples/data/sample_register.csv
python -m afyakit score    examples/data/sample_register.csv
python examples/demo.py
```

No `pip install` needed to try it — AfyaKit has **zero runtime
dependencies** and needs only Python 3.10+. To install the `afyakit`
command: `pip install .`

## Example output (real, from the bundled synthetic register)

```text
$ python -m afyakit validate examples/data/sample_register.csv
row 121: [warning] patient_id — duplicate patient_id 'OP-1001' (first seen row 1)
row 122: [error] age — implausible age: 250
row 122: [error] sex — expected M/F, got 'X'
row 122: [error] visit_date — unrecognised date: '2026-13-40'
row 122: [error] diagnosis — not a valid ICD-10 code: 'XYZ'
row 123: [error] patient_name — required field is missing
row 123: [error] age — required field is missing
row 123: [error] diagnosis — pregnancy (O-code) recorded for a male patient
124 records, 122 valid, 7 errors, 1 warnings

$ python -m afyakit score examples/data/sample_register.csv
Data quality — 124 records
  completeness  ███████████████████░  99.7
  validity      ███████████████████░  98.4
  uniqueness    ████████████████████ 100.0
  consistency   ███████████████████░  99.2
  OVERALL       ███████████████████░  99.2  (grade A)

$ python -m afyakit icd10 search malaria
B50  Plasmodium falciparum malaria
B51  Plasmodium vivax malaria
B52  Plasmodium malariae malaria
B53  Other parasitologically confirmed malaria
B54  Unspecified malaria
5 result(s)
```

More commands:

```bash
afyakit clean  register.xlsx -o register.clean.csv
afyakit dedupe register.csv
afyakit report register.csv --period 2026-11 --facility "Juja Health Centre"
afyakit dhis2  register.csv --org-unit JujaHC00001 --period 2026-11 \
               --map mapping.json -o payload.json
```

## Library API

```python
from afyakit import read_records, clean_records, validate_records, score_records

records = clean_records(read_records("register.xlsx"))
report = validate_records(records)
print(report.summary())            # 124 records, 122 valid, 7 errors, 1 warnings
print(score_records(records).render())
```

## Architecture

```mermaid
flowchart LR
    A[Paper register / Excel / CSV] --> B[io_utils<br/>CSV · TSV · JSON · XLSX]
    B --> C[cleaning<br/>normalise]
    C --> D[validation<br/>rules + cross-field]
    C --> E[quality<br/>DQ score]
    C --> F[report<br/>monthly tallies]
    F --> G[dhis2<br/>dataValueSets JSON]
    H[icd10<br/>offline subset] --> D
    H --> F
    G -. upload when online .-> I[(DHIS2 / KHIS)]
```

Each module is independent and importable on its own; the CLI is a thin
argparse layer over the library. See [docs/](docs/) for usage, data
formats and the DHIS2 mapping guide.

## Why this matters / ecosystem fit

- **DHIS2 is deployed in dozens of countries** and is the backbone of
  routine health reporting across much of Africa and Asia — but its
  data-quality tooling lives server-side. The transcription step at
  facility level, where most errors originate, has almost no open-source
  tooling designed for offline, low-end hardware.
- AfyaKit is deliberately boring technology: standard-library Python, one
  package, no build step, works from a USB stick. That is the point — it
  must run where the registers are.
- It is built and maintained by a health-records student in Kenya who is
  training for exactly the role that does this work, so the workflow
  assumptions (MOH-style tallies, ICD-10 coding, KHIS reporting periods)
  come from the domain, not from a generic CSV linter.

AfyaKit is a **new project** (v0.1.0). It does not yet claim users or
deployments; the roadmap below is how it earns them.

## Roadmap

- [ ] KHIS/MOH data-element mapping pack for common Kenyan aggregate forms
- [ ] Kiswahili CLI messages (`--lang sw`)
- [ ] Full WHO ICD-10 table as an optional data file
- [ ] Register-template generator (printable tally sheets that match the schema)
- [ ] DHIS2 validation-rule import (run server rules offline)
- [ ] PyPI release + single-file zipapp for USB distribution
- [ ] Pilot feedback loop with health-records officers (issues labelled `field-feedback`)

## Contributing

Contributions are welcome — especially from health-records officers,
DHIS2 implementers and anyone who has tallied a register by hand.
See [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md). Good first issues are labelled
`good first issue`.

## Privacy & safety

AfyaKit processes data **locally only** and never transmits anything.
Patient-level data is sensitive: never commit real register exports to a
repository, and follow your facility/county data-protection procedures
(in Kenya, the Data Protection Act, 2019). All bundled sample data is
synthetic. See [SECURITY.md](SECURITY.md).

## Licence

MIT — see [LICENSE](LICENSE). ICD-10 code titles are short factual labels
from the WHO classification; the bundled subset is a curated extract, not
the full WHO product.
