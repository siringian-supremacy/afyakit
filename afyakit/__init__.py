"""AfyaKit — offline health-facility data quality toolkit.

Zero dependencies. Built for clinics and health-records officers who tally
registers on paper or Excel and report into DHIS2/KHIS when connectivity
allows. Works on low-end laptops, fully offline.
"""
from .cleaning import clean_record, clean_records, find_exact_duplicates, \
    find_probable_duplicates
from .dhis2 import build_data_value_set, summary_to_values
from .icd10 import IcdEntry, is_valid_format, lookup, search
from .io_utils import read_records, write_records
from .quality import QualityScore, score_records
from .report import monthly_summary, render_markdown
from .validation import Issue, ValidationReport, validate_records

__version__ = "0.1.0"
__all__ = [
    "__version__", "clean_record", "clean_records", "find_exact_duplicates",
    "find_probable_duplicates", "build_data_value_set", "summary_to_values",
    "IcdEntry", "is_valid_format", "lookup", "search", "read_records",
    "write_records", "QualityScore", "score_records", "monthly_summary",
    "render_markdown", "Issue", "ValidationReport", "validate_records",
]
