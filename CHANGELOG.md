# Changelog

All notable changes to AfyaKit are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/);
versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-18
### Added
- Validation engine: required fields, age/sex/date checks, ICD-10 format,
  cross-field rules, duplicate patient-ID detection.
- Cleaning: name/sex/date/age/ICD-10 normalisation (9 date formats).
- Data-quality scoring (completeness, validity, uniqueness, consistency).
- Exact + probable (fuzzy) duplicate detection.
- Bundled offline ICD-10 subset (~150 codes) with lookup, search, chapters.
- Monthly aggregate reports (diagnosis / sex / age band) as Markdown.
- DHIS2 `dataValueSets` payload builder with period/UID validation.
- CSV, TSV, JSON and dependency-free .xlsx reading.
- CLI (`validate`, `score`, `clean`, `dedupe`, `report`, `icd10`, `dhis2`)
  plus a documented library API.
- Synthetic sample register, runnable demo, 56 tests, CI on Python 3.10–3.12.
