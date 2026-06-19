"""Bench mode must emit one valid JSON line per digit size with a correct checksum."""
import json
import subprocess

import pytest

from languages import LANGUAGES, REFERENCE_PATH, ensure_built, is_available

with open(REFERENCE_PATH) as f:
    REFERENCE = f.read().strip()

REQUIRED_FIELDS = {
    "language": str, "digits": int, "checksum": int,
    "best_ms": float, "median_ms": float, "worst_ms": float,
}


@pytest.mark.parametrize("lang", LANGUAGES, ids=lambda lang: lang["name"])
def test_bench_output_format(lang):
    if not is_available(lang):
        pytest.skip("%s not installed" % lang["required_tool"])
    ensure_built(lang)
    proc = subprocess.run(
        lang["command"]() + ["--mode", "bench",
                             "--max-digits", "100", "--iterations", "3"],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, "%s exited %d: %s" % (
        lang["name"], proc.returncode, proc.stderr)
    lines = [l for l in proc.stdout.strip().splitlines() if l.strip()]
    assert len(lines) == 2, "expected lines for sizes 10 and 100, got: %r" % lines
    for line, digits in zip(lines, (10, 100)):
        record = json.loads(line)
        assert set(record) == set(REQUIRED_FIELDS), record
        for field, ftype in REQUIRED_FIELDS.items():
            assert isinstance(record[field], ftype), (
                "%s should be %s, got %r" % (field, ftype.__name__, record[field]))
        assert record["language"] == lang["name"]
        assert record["digits"] == digits
        assert record["checksum"] == sum(int(c) for c in REFERENCE[:digits])
        assert record["best_ms"] <= record["median_ms"] <= record["worst_ms"]
