# Contributing to AfyaKit

Thank you for helping improve health data where it is created.

## Ground rules
- **Zero runtime dependencies** is a core feature, not an accident. PRs that
  add a dependency need an exceptional justification.
- **Never include real patient data** in issues, tests or examples. Synthetic
  data only.
- AfyaKit must keep working **fully offline** on low-end hardware.

## Development setup
```bash
git clone https://github.com/siringian-supremacy/afyakit.git
cd afyakit
pip install pytest        # only needed for tests
python -m pytest -q       # 56 tests, <1s
python examples/demo.py
```

## Making changes
1. Open an issue first for anything larger than a bug fix.
2. Add tests for new behaviour (`tests/test_afyakit.py`, `tests/test_cli.py`).
3. Keep modules independent: `icd10`, `cleaning`, `validation`, `quality`,
   `report`, `dhis2`, `io_utils`, `cli`.
4. Update `CHANGELOG.md` under *Unreleased*.

## Especially welcome
- Validation rules from real register workflows (MOH forms, KHIS checks)
- ICD-10 codes your facility records that the bundled subset misses
- Kiswahili translations of CLI messages
- Field feedback from health-records officers (use the issue template)
