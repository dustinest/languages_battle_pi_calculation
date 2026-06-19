"""Every built binary must print correct pi digits in verify mode."""
import subprocess

import pytest

from languages import LANGUAGES, REFERENCE_PATH, ensure_built, is_available

with open(REFERENCE_PATH) as f:
    REFERENCE = f.read().strip()


def _skip_or_build(lang):
    if not is_available(lang):
        pytest.skip("%s not installed" % lang["required_tool"])
    ensure_built(lang)


@pytest.mark.parametrize("lang", LANGUAGES, ids=lambda lang: lang["name"])
@pytest.mark.parametrize("digits", [50, 1000, 10000])
def test_verify_digits(lang, digits):
    _skip_or_build(lang)
    proc = subprocess.run(
        lang["command"]() + ["--mode", "verify", "--digits", str(digits)],
        capture_output=True, text=True, timeout=600,
    )
    assert proc.returncode == 0, "%s exited %d: %s" % (
        lang["name"], proc.returncode, proc.stderr)
    got = proc.stdout.strip()
    expected = REFERENCE[:digits]
    if got != expected:
        limit = min(len(got), len(expected))
        mismatch = next(
            (i for i in range(limit) if got[i] != expected[i]), limit)
        pytest.fail(
            "%s: first mismatch at digit index %d "
            "(got ...%s..., expected ...%s...; lengths %d vs %d)" % (
                lang["name"], mismatch,
                got[max(0, mismatch - 5):mismatch + 5],
                expected[max(0, mismatch - 5):mismatch + 5],
                len(got), len(expected)))


@pytest.mark.parametrize("lang", LANGUAGES, ids=lambda lang: lang["name"])
def test_bad_args_exit_code_2(lang):
    _skip_or_build(lang)
    proc = subprocess.run(
        lang["command"]() + ["--mode", "nonsense"],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 2, "%s exited %d, expected 2" % (
        lang["name"], proc.returncode)
    assert "usage" in proc.stderr.lower()
