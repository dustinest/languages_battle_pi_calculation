"""Unit tests for the runner's pure helpers, using canned data."""
import pytest

from run_benchmarks import format_table, validate_checksums

CANNED = {
    "fast": [
        {"language": "fast", "digits": 10, "checksum": 39,
         "best_ms": 0.1, "median_ms": 0.2, "worst_ms": 0.3},
        {"language": "fast", "digits": 100, "checksum": 463,
         "best_ms": 1.0, "median_ms": 1.5, "worst_ms": 2.0},
    ],
    "slow": [
        {"language": "slow", "digits": 10, "checksum": 39,
         "best_ms": 0.5, "median_ms": 0.9, "worst_ms": 1.1},
        {"language": "slow", "digits": 100, "checksum": 463,
         "best_ms": 9.0, "median_ms": 9.5, "worst_ms": 9.9},
    ],
}


def test_columns_ordered_by_largest_size_median():
    header = format_table(CANNED).splitlines()[0]
    assert header.index("fast") < header.index("slow")


def test_rows_contain_median_values():
    table = format_table(CANNED)
    assert "| 10 | 0.200 | 0.900 |" in table
    assert "| 100 | 1.500 | 9.500 |" in table


def test_matching_checksums_pass():
    validate_checksums(CANNED)  # must not raise


def test_checksum_mismatch_aborts():
    bad = {name: [dict(r) for r in records] for name, records in CANNED.items()}
    bad["slow"][0]["checksum"] = 99
    with pytest.raises(SystemExit, match="checksum mismatch at 10 digits"):
        validate_checksums(bad)
