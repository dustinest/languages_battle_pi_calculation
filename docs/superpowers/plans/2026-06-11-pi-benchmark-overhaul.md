# Pi Benchmark Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** TDD-first overhaul of the seven-language π benchmark: committed reference digits, native unit tests per language, bug fixes (PHP units + asort, Node lexicographic sort, shared remainder-array off-by-one), a uniform CLI contract (`--mode verify|bench`) with JSON bench output and digit checksums, a cross-platform Python harness + runner with a comparison table, and a rewritten README.

**Architecture:** Each language project exposes a pure `calculatePiDigits(n)` function (idiomatic casing) plus a hand-rolled CLI; native tests call the function directly against reference digits; a pytest harness runs the built binaries in verify/bench mode; `harness/run_benchmarks.py` builds everything, validates checksums across languages, and renders the results table. Spec: `docs/superpowers/specs/2026-06-11-pi-benchmark-overhaul-design.md`.

**Tech Stack:** Python 3.8+ (reference generator, harness, pytest), CMake ≥3.16 (C++), .NET 8 + xUnit (C#), Gradle 8.7 + JUnit 5 (Java), Node 18+ (`node:test`), PHP 7.3+ (plain assert script), Go 1.21+ (`go test`).

**Commit policy (overrides the usual "just commit" steps):** Margus's global rules require his explicit approval before ANY `git commit`. At each commit step: stage the files, then STOP and ask for approval — unless he has granted blanket approval for this plan's execution in the current session. Every commit message must end with exactly one line chosen uniformly at random from `~/.claude/claude-signatures.txt` (fresh random line each time, never reuse the previous one). NEVER add `Co-Authored-By: Claude` or a "Generated with Claude Code" footer.

**Conventions used throughout:**
- All commands run from the repo root `/Users/margus/Git/languages_battle_pi_calculation` unless stated otherwise.
- "Reference file" = `reference/pi_100001.txt`: the character `3` followed by 100,000 decimals of π (100,001 digit characters) plus a trailing newline. `REFERENCE[:n]` (trimmed) is the expected verify output for `--digits n`.
- The 50-digit literal used in many tests is `31415926535897932384626433832795028841971693993751` — digit index 49 is the regression witness for the remainder-array off-by-one.
- JSON bench line shape (one per digit size, doubles formatted with exactly 3 decimals, locale-independent decimal point):
  `{"language":"<name>","digits":100,"checksum":463,"best_ms":0.412,"median_ms":0.433,"worst_ms":1.020}`
  Language names: `cpp`, `csharp`, `java`, `node`, `php`, `go`, `python`.

---

## File Structure

```
reference/
  generate.py                  # NEW: two-formula integer Machin generator
  pi_100001.txt                # NEW: generated reference digits (committed)
harness/
  languages.py                 # NEW: registry (build cmds, run cmds, availability)
  test_reference.py            # NEW: sanity checks on the reference file
  test_verify.py               # NEW: binaries in verify mode vs reference
  test_bench_format.py         # NEW: bench JSON schema + checksum checks
  test_runner.py               # NEW: unit tests for table/validation helpers
  run_benchmarks.py            # NEW: build + bench + validate + table
python1/pi_calculator.py       # REWRITE: function + CLI + JSON bench
python1/test_pi_calculator.py  # NEW: pytest
node1/pi_calculator.js         # REWRITE
node1/pi_calculator.test.js    # NEW: node:test
node1/package.json             # MODIFY: test script
php_1/pi_functions.php         # NEW: all functions (includable)
php_1/pi_calculator.php        # REWRITE: thin CLI entry
php_1/test_pi_calculator.php   # NEW: plain assert script
golang1/go.mod                 # NEW
golang1/pi_calculation.go      # REWRITE
golang1/pi_calculation_test.go # NEW: go test
golang1/MakeFile               # DELETE
java1/src/main/java/ee/fj/picalc/PiCalculator.java        # REWRITE
java1/src/test/java/ee/fj/picalc/PiCalculatorTest.java    # NEW: JUnit 5
java1/build.gradle             # MODIFY: junit dep, drop broken Class-Path
java1/gradle/wrapper/gradle-wrapper.properties             # MODIFY: 6.7 → 8.7
c_sharp_1/PiCalculator.cs      # REWRITE
c_sharp_1/PiCalculator.csproj  # MODIFY: net8.0
c_sharp_1/PiCalculator.Tests/PiCalculator.Tests.csproj     # NEW: xUnit
c_sharp_1/PiCalculator.Tests/PiCalculatorTests.cs          # NEW
cplusplus_1/pi_algorithm.h     # NEW
cplusplus_1/pi_algorithm.cpp   # NEW
cplusplus_1/pi_calculator_main.cpp                         # NEW
cplusplus_1/test_pi_algorithm.cpp                          # NEW: plain asserts
cplusplus_1/CMakeLists.txt     # NEW
cplusplus_1/PiCalculator.cpp / .sln / .vcxproj / .vcxproj.filters  # DELETE
run_all.py                     # DELETE (replaced by harness/run_benchmarks.py)
configuration.json             # DELETE
.gitignore                     # MODIFY: results/, build dirs
README.md                      # REWRITE
results/                       # generated, gitignored
```

---

### Task 1: Reference digits — generator, file, sanity tests

**Files:**
- Create: `reference/generate.py`
- Create: `reference/pi_100001.txt` (generated)
- Test: `harness/test_reference.py`

- [ ] **Step 1: Write the failing sanity test**

Create `harness/test_reference.py`:

```python
"""Sanity checks on the committed reference digits of pi."""
import os

REF_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "reference", "pi_100001.txt",
)


def load_reference():
    with open(REF_PATH) as f:
        return f.read().strip()


def test_reference_length():
    assert len(load_reference()) == 100_001  # "3" + 100,000 decimals


def test_reference_known_50_digit_prefix():
    # Digit index 49 is the witness for the remainder-array off-by-one bug.
    assert load_reference().startswith(
        "31415926535897932384626433832795028841971693993751"
    )


def test_reference_is_all_digits():
    assert load_reference().isdigit()
```

- [ ] **Step 2: Run it to make sure it fails**

Run: `python3 -m pytest harness/test_reference.py -v`
Expected: 3 ERRORS — `FileNotFoundError: ... reference/pi_100001.txt`

- [ ] **Step 3: Write the generator**

Create `reference/generate.py`:

```python
"""Generate reference digits of pi with two independent Machin-like formulas.

Pure integer arithmetic, no dependencies. The two formulas must agree on
every digit or the script aborts, so a bug in one cannot slip through.
Writes "3" + 100,000 decimals (100,001 chars) + newline to pi_100001.txt.
Takes a few minutes in CPython.
"""
import os

N_DECIMALS = 100_000
GUARD = 25  # extra decimals computed to absorb truncation error


def arctan_inv(x, scale):
    """arctan(1/x) * scale using the Taylor series, integer arithmetic."""
    total = term = scale // x
    x_squared = x * x
    k = 3
    while term:
        term //= x_squared
        if (k // 2) % 2 == 1:
            total -= term // k
        else:
            total += term // k
        k += 2
    return total


def pi_digits(n_decimals):
    scale = 10 ** (n_decimals + GUARD)
    # Machin (1706): pi/4 = 4*arctan(1/5) - arctan(1/239)
    machin = 4 * (4 * arctan_inv(5, scale) - arctan_inv(239, scale))
    # Hutton (1776): pi/4 = 2*arctan(1/3) + arctan(1/7)
    hutton = 4 * (2 * arctan_inv(3, scale) + arctan_inv(7, scale))
    machin_digits = str(machin)[: n_decimals + 1]
    hutton_digits = str(hutton)[: n_decimals + 1]
    if machin_digits != hutton_digits:
        raise AssertionError("formulas disagree — increase GUARD")
    return machin_digits


def main():
    digits = pi_digits(N_DECIMALS)
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "pi_100001.txt")
    with open(out_path, "w") as f:
        f.write(digits + "\n")
    print("wrote %d digits to %s" % (len(digits), out_path))


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Generate the file**

Run: `python3 reference/generate.py`
Expected: `wrote 100001 digits to .../reference/pi_100001.txt` (allow a few minutes)

- [ ] **Step 5: Run the sanity tests — must pass**

Run: `python3 -m pytest harness/test_reference.py -v`
Expected: 3 passed

- [ ] **Step 6: Commit** (per commit policy in header)

```bash
git add reference/generate.py reference/pi_100001.txt harness/test_reference.py
git commit -m "feat: add two-formula pi reference digits and sanity tests"
```

---

### Task 2: Harness scaffolding — registry + verify/bench tests (all red)

These tests define the cross-language contract. They will FAIL for every language until Tasks 3–9 land — that is the intended TDD red state. Each language task turns its own slice green via `-k <name>`.

**Files:**
- Create: `harness/languages.py`
- Test: `harness/test_verify.py`
- Test: `harness/test_bench_format.py`

- [ ] **Step 1: Write the registry**

Create `harness/languages.py`:

```python
"""Registry of language implementations: how to build and run each one."""
import os
import platform
import shutil
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IS_WINDOWS = platform.system() == "Windows"
EXE = ".exe" if IS_WINDOWS else ""
GRADLEW = os.path.join(REPO_ROOT, "java1",
                       "gradlew.bat" if IS_WINDOWS else "gradlew")
REFERENCE_PATH = os.path.join(REPO_ROOT, "reference", "pi_100001.txt")


def _cpp_binary():
    # single-config generators put it in build/, multi-config (MSVC) in build/Release/
    for candidate in (
        os.path.join(REPO_ROOT, "cplusplus_1", "build", "pi_calculator" + EXE),
        os.path.join(REPO_ROOT, "cplusplus_1", "build", "Release", "pi_calculator.exe"),
    ):
        if os.path.exists(candidate):
            return candidate
    return os.path.join(REPO_ROOT, "cplusplus_1", "build", "pi_calculator" + EXE)


LANGUAGES = [
    {
        "name": "cpp",
        "required_tool": "cmake",
        "build": [
            ["cmake", "-S", "cplusplus_1", "-B", "cplusplus_1/build",
             "-DCMAKE_BUILD_TYPE=Release"],
            ["cmake", "--build", "cplusplus_1/build", "--config", "Release"],
        ],
        "command": lambda: [_cpp_binary()],
    },
    {
        "name": "csharp",
        "required_tool": "dotnet",
        "build": [["dotnet", "build", "c_sharp_1/PiCalculator.csproj",
                   "-c", "Release"]],
        "command": lambda: ["dotnet", os.path.join(
            REPO_ROOT, "c_sharp_1", "bin", "Release", "net8.0",
            "PiCalculator.dll")],
    },
    {
        "name": "java",
        "required_tool": "java",
        "build": [[GRADLEW, "-p", "java1", "jar"]],
        "command": lambda: ["java", "-jar", os.path.join(
            REPO_ROOT, "java1", "build", "libs",
            "PiCalculatorJava1-1.0-SNAPSHOT.jar")],
    },
    {
        "name": "node",
        "required_tool": "node",
        "build": [],
        "command": lambda: ["node", os.path.join(
            REPO_ROOT, "node1", "pi_calculator.js")],
    },
    {
        "name": "php",
        "required_tool": "php",
        "build": [],
        "command": lambda: ["php", os.path.join(
            REPO_ROOT, "php_1", "pi_calculator.php")],
    },
    {
        "name": "go",
        "required_tool": "go",
        # -C requires Go 1.20+; builds inside the golang1 module
        "build": [["go", "build", "-C", "golang1", "-o",
                   os.path.join("bin", "pi_calculation" + EXE), "."]],
        "command": lambda: [os.path.join(
            REPO_ROOT, "golang1", "bin", "pi_calculation" + EXE)],
    },
    {
        "name": "python",
        "required_tool": None,  # we are already running Python
        "build": [],
        "command": lambda: [sys.executable, os.path.join(
            REPO_ROOT, "python1", "pi_calculator.py")],
    },
]

_built = set()


def is_available(lang):
    if lang["required_tool"] is None:
        return True
    return shutil.which(lang["required_tool"]) is not None


def ensure_built(lang):
    """Build a language's binary once per process; raise with stderr on failure."""
    if lang["name"] in _built:
        return
    for cmd in lang["build"]:
        proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError("%s build failed (%s):\n%s\n%s" % (
                lang["name"], " ".join(cmd), proc.stdout, proc.stderr))
    _built.add(lang["name"])
```

- [ ] **Step 2: Write the verify-mode tests**

Create `harness/test_verify.py`:

```python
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
```

- [ ] **Step 3: Write the bench-format tests**

Create `harness/test_bench_format.py`:

```python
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
```

- [ ] **Step 4: Confirm the tests collect, and prove the red state on a fast case**

Do NOT run the full suite yet: the legacy programs ignore argv, so invoking them would run their old full-size benchmark for minutes/hours before failing. Instead:

Run: `python3 -m pytest harness/test_verify.py harness/test_bench_format.py --collect-only -q | tail -2`
Expected: ~35 tests collected, no collection errors.

Run: `python3 -m pytest harness/test_verify.py -k "cpp and bad_args" -v`
Expected: FAILS fast — `RuntimeError: cpp build failed` (no CMakeLists.txt yet). This is the intended red state; Tasks 3–9 turn each language's slice green (each language task first proves red at the native-test level).

- [ ] **Step 5: Commit** (per commit policy)

```bash
git add harness/languages.py harness/test_verify.py harness/test_bench_format.py
git commit -m "test: add cross-language verify/bench contract tests (red)"
```

---

### Task 3: Python — native tests + new implementation

**Files:**
- Test: `python1/test_pi_calculator.py`
- Rewrite: `python1/pi_calculator.py`

- [ ] **Step 1: Write the failing native tests**

Create `python1/test_pi_calculator.py`:

```python
import os

from pi_calculator import calculate_pi_digits

REF_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "reference", "pi_100001.txt",
)

with open(REF_PATH) as f:
    REFERENCE = f.read().strip()


def as_string(digit_list):
    return "".join(str(d) for d in digit_list)


def test_first_digit_is_3():
    assert as_string(calculate_pi_digits(1)) == "3"


def test_first_10_digits():
    assert as_string(calculate_pi_digits(10)) == "3141592653"


def test_first_50_digits_off_by_one_regression():
    # The old remainder array of size 10n/3 (no +1) got digit 50 wrong.
    assert as_string(calculate_pi_digits(50)) == (
        "31415926535897932384626433832795028841971693993751")


def test_first_100_digits():
    assert as_string(calculate_pi_digits(100)) == REFERENCE[:100]


def test_first_1000_digits_match_reference():
    assert as_string(calculate_pi_digits(1000)) == REFERENCE[:1000]


def test_checksum_1000():
    assert sum(calculate_pi_digits(1000)) == sum(
        int(c) for c in REFERENCE[:1000])
```

- [ ] **Step 2: Run them to make sure they fail**

Run: `python3 -m pytest python1/ -v`
Expected: collection ERROR — `ImportError: cannot import name 'calculate_pi_digits'`

- [ ] **Step 3: Rewrite the implementation**

Replace the entire contents of `python1/pi_calculator.py`:

```python
"""Pi digits via the Rabinowitz-Wagon spigot algorithm.
http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml

CLI contract shared by every language in this repo:
    --mode verify --digits N    print the first N digits of pi
    --mode bench [--max-digits M] [--iterations I]
                                print one JSON line of timings per digit size
"""
import sys
import time

DEFAULT_MAX_DIGITS = 100000
DEFAULT_ITERATIONS = 11
USAGE = ("usage: pi_calculator.py [--mode bench|verify] [--digits N] "
         "[--max-digits M] [--iterations I]")


def calculate_pi_digits(digits):
    remainders_length = 10 * digits // 3 + 1
    remainders = [2] * remainders_length
    pi_digits = [0] * digits

    temp_invalid = 0  # digits still provisional: a later carry may bump them
    carry_over = 0
    for i in range(digits):
        for k in range(remainders_length - 1, 0, -1):
            sum_of_carry_over = remainders[k] * 10 + carry_over
            carry_over = sum_of_carry_over // (2 * k + 1) * k
            remainders[k] = sum_of_carry_over % (2 * k + 1)
        sum_of_carry_over = remainders[0] * 10 + carry_over
        next_number = sum_of_carry_over // 10
        remainders[0] = sum_of_carry_over % 10
        if next_number == 9:
            temp_invalid += 1
        elif next_number == 10:
            for h in range(i - temp_invalid, i):
                pi_digits[h] = 0 if pi_digits[h] == 9 else pi_digits[h] + 1
            temp_invalid = 1
            next_number = 0
        else:
            temp_invalid = 1
        pi_digits[i] = next_number
    return pi_digits


def run_benchmark(max_digits, iterations):
    digits = 10
    while digits <= max_digits:
        times = []
        checksum = 0
        for _ in range(iterations):
            start = time.perf_counter_ns()
            result = calculate_pi_digits(digits)
            times.append((time.perf_counter_ns() - start) / 1e6)
            checksum = sum(result)
        times.sort()
        print('{"language":"python","digits":%d,"checksum":%d,'
              '"best_ms":%.3f,"median_ms":%.3f,"worst_ms":%.3f}'
              % (digits, checksum, times[0], times[len(times) // 2],
                 times[-1]), flush=True)
        digits *= 10


def _usage():
    print(USAGE, file=sys.stderr)
    return 2


def main(argv):
    mode = "bench"
    digits = -1
    max_digits = DEFAULT_MAX_DIGITS
    iterations = DEFAULT_ITERATIONS
    i = 0
    while i < len(argv):
        if i + 1 >= len(argv):
            return _usage()
        flag, value = argv[i], argv[i + 1]
        if flag == "--mode":
            if value not in ("bench", "verify"):
                return _usage()
            mode = value
        elif flag in ("--digits", "--max-digits", "--iterations"):
            if not value.isdigit() or int(value) < 1:
                return _usage()
            if flag == "--digits":
                digits = int(value)
            elif flag == "--max-digits":
                max_digits = int(value)
            else:
                iterations = int(value)
        else:
            return _usage()
        i += 2
    if mode == "verify":
        if digits < 1:
            return _usage()
        print("".join(str(d) for d in calculate_pi_digits(digits)))
        return 0
    run_benchmark(max_digits, iterations)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 4: Run native tests — must pass**

Run: `python3 -m pytest python1/ -v`
Expected: 6 passed

- [ ] **Step 5: Run the harness slice for python — must pass**

Run: `python3 -m pytest harness/test_verify.py harness/test_bench_format.py -k python -v`
Expected: 5 passed (3 verify sizes + bad-args + bench format). The 10000-digit verify takes ~1–2 minutes in CPython.

- [ ] **Step 6: Commit** (per commit policy)

```bash
git add python1/pi_calculator.py python1/test_pi_calculator.py
git commit -m "feat(python): spigot fix, perf_counter timing, CLI contract, tests"
```

---

### Task 4: Node — native tests + new implementation

**Files:**
- Test: `node1/pi_calculator.test.js`
- Rewrite: `node1/pi_calculator.js`
- Modify: `node1/package.json`

- [ ] **Step 1: Write the failing native tests**

Create `node1/pi_calculator.test.js`:

```js
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');

const { calculatePiDigits } = require('./pi_calculator.js');

const REFERENCE = fs.readFileSync(
    path.join(__dirname, '..', 'reference', 'pi_100001.txt'), 'utf8').trim();

const asString = (digits) => digits.join('');

test('first digit is 3', () => {
    assert.strictEqual(asString(calculatePiDigits(1)), '3');
});

test('first 10 digits', () => {
    assert.strictEqual(asString(calculatePiDigits(10)), '3141592653');
});

test('first 50 digits (off-by-one regression)', () => {
    assert.strictEqual(asString(calculatePiDigits(50)),
        '31415926535897932384626433832795028841971693993751');
});

test('first 100 digits', () => {
    assert.strictEqual(asString(calculatePiDigits(100)), REFERENCE.slice(0, 100));
});

test('first 1000 digits match reference', () => {
    assert.strictEqual(asString(calculatePiDigits(1000)), REFERENCE.slice(0, 1000));
});

test('checksum of first 1000 digits', () => {
    const expected = REFERENCE.slice(0, 1000).split('')
        .reduce((sum, c) => sum + Number(c), 0);
    assert.strictEqual(
        calculatePiDigits(1000).reduce((sum, d) => sum + d, 0), expected);
});
```

- [ ] **Step 2: Run them to make sure they fail**

Run: `node --test node1/`
Expected: every test fails — `TypeError: calculatePiDigits is not a function` (the current file exports nothing)

- [ ] **Step 3: Rewrite the implementation**

Replace the entire contents of `node1/pi_calculator.js`:

```js
// Pi digits via the Rabinowitz-Wagon spigot algorithm.
// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
//
// CLI contract shared by every language in this repo:
//   --mode verify --digits N    print the first N digits of pi
//   --mode bench [--max-digits M] [--iterations I]
//                               print one JSON line of timings per digit size
'use strict';

const DEFAULT_MAX_DIGITS = 100000;
const DEFAULT_ITERATIONS = 11;
const USAGE = 'usage: node pi_calculator.js [--mode bench|verify] ' +
    '[--digits N] [--max-digits M] [--iterations I]';

function calculatePiDigits(digits) {
    const remaindersLength = Math.floor(10 * digits / 3) + 1;
    const remainders = new Array(remaindersLength).fill(2);
    const piDigits = new Array(digits).fill(0);

    let tempInvalid = 0; // digits still provisional: a later carry may bump them
    let carryOver = 0;
    for (let i = 0; i < digits; i++) {
        for (let k = remaindersLength - 1; k > 0; k--) {
            const sumOfCarryOver = remainders[k] * 10 + carryOver;
            carryOver = Math.floor(sumOfCarryOver / (2 * k + 1)) * k;
            remainders[k] = sumOfCarryOver % (2 * k + 1);
        }
        const sumOfCarryOver = remainders[0] * 10 + carryOver;
        let nextNumber = Math.floor(sumOfCarryOver / 10);
        remainders[0] = sumOfCarryOver % 10;
        if (nextNumber === 9) {
            tempInvalid++;
        } else if (nextNumber === 10) {
            for (let h = i - tempInvalid; h < i; h++) {
                piDigits[h] = piDigits[h] === 9 ? 0 : piDigits[h] + 1;
            }
            tempInvalid = 1;
            nextNumber = 0;
        } else {
            tempInvalid = 1;
        }
        piDigits[i] = nextNumber;
    }
    return piDigits;
}

function runBenchmark(maxDigits, iterations) {
    for (let digits = 10; digits <= maxDigits; digits *= 10) {
        const times = [];
        let checksum = 0;
        for (let i = 0; i < iterations; i++) {
            const start = process.hrtime.bigint();
            const result = calculatePiDigits(digits);
            times.push(Number(process.hrtime.bigint() - start) / 1e6);
            checksum = result.reduce((sum, d) => sum + d, 0);
        }
        times.sort((a, b) => a - b);
        console.log(`{"language":"node","digits":${digits},` +
            `"checksum":${checksum},"best_ms":${times[0].toFixed(3)},` +
            `"median_ms":${times[Math.floor(times.length / 2)].toFixed(3)},` +
            `"worst_ms":${times[times.length - 1].toFixed(3)}}`);
    }
}

function usage() {
    console.error(USAGE);
    return 2;
}

function main(argv) {
    let mode = 'bench';
    let digits = -1;
    let maxDigits = DEFAULT_MAX_DIGITS;
    let iterations = DEFAULT_ITERATIONS;
    for (let i = 0; i < argv.length; i += 2) {
        const flag = argv[i];
        const value = argv[i + 1];
        if (value === undefined) return usage();
        if (flag === '--mode') {
            if (value !== 'bench' && value !== 'verify') return usage();
            mode = value;
        } else if (flag === '--digits' || flag === '--max-digits' ||
                   flag === '--iterations') {
            const n = Number(value);
            if (!Number.isInteger(n) || n < 1) return usage();
            if (flag === '--digits') digits = n;
            else if (flag === '--max-digits') maxDigits = n;
            else iterations = n;
        } else {
            return usage();
        }
    }
    if (mode === 'verify') {
        if (digits < 1) return usage();
        console.log(calculatePiDigits(digits).join(''));
        return 0;
    }
    runBenchmark(maxDigits, iterations);
    return 0;
}

module.exports = { calculatePiDigits };

if (require.main === module) {
    process.exit(main(process.argv.slice(2)));
}
```

- [ ] **Step 4: Update the package test script**

In `node1/package.json`, replace the `scripts` block:

```json
  "scripts": {
    "test": "node --test",
    "start": "node pi_calculator.js"
  },
```

- [ ] **Step 5: Run native tests — must pass**

Run: `node --test node1/`
Expected: 6 pass, 0 fail

- [ ] **Step 6: Run the harness slice for node — must pass**

Run: `python3 -m pytest harness/test_verify.py harness/test_bench_format.py -k node -v`
Expected: 5 passed

- [ ] **Step 7: Commit** (per commit policy)

```bash
git add node1/pi_calculator.js node1/pi_calculator.test.js node1/package.json
git commit -m "feat(node): numeric sort fix, hrtime timing, CLI contract, tests"
```

---

### Task 5: PHP — native tests + new implementation

**Files:**
- Test: `php_1/test_pi_calculator.php`
- Create: `php_1/pi_functions.php`
- Rewrite: `php_1/pi_calculator.php`

- [ ] **Step 1: Write the failing native test script**

Create `php_1/test_pi_calculator.php`:

```php
<?php
require __DIR__ . '/pi_functions.php';

$failures = 0;

function check(string $name, $actual, $expected): void {
    global $failures;
    if ($actual === $expected) {
        echo "ok - $name\n";
    } else {
        $failures++;
        echo "FAIL - $name\n  expected: " . var_export($expected, true)
            . "\n  actual:   " . var_export($actual, true) . "\n";
    }
}

$reference = trim(file_get_contents(__DIR__ . '/../reference/pi_100001.txt'));

check('first digit', implode('', calculatePiDigits(1)), '3');
check('first 10 digits', implode('', calculatePiDigits(10)), '3141592653');
check('first 50 digits (off-by-one regression)',
    implode('', calculatePiDigits(50)),
    '31415926535897932384626433832795028841971693993751');
check('first 100 digits', implode('', calculatePiDigits(100)),
    substr($reference, 0, 100));
check('first 1000 digits', implode('', calculatePiDigits(1000)),
    substr($reference, 0, 1000));
check('checksum 1000', array_sum(calculatePiDigits(1000)),
    array_sum(array_map('intval', str_split(substr($reference, 0, 1000)))));

exit($failures === 0 ? 0 : 1);
```

- [ ] **Step 2: Run it to make sure it fails**

Run: `php php_1/test_pi_calculator.php`
Expected: fatal error — `Failed opening required '.../pi_functions.php'`; exit code non-zero (`echo $?` → 255)

- [ ] **Step 3: Write the functions file**

Create `php_1/pi_functions.php`:

```php
<?php
// Pi digits via the Rabinowitz-Wagon spigot algorithm.
// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
//
// CLI contract shared by every language in this repo:
//   --mode verify --digits N    print the first N digits of pi
//   --mode bench [--max-digits M] [--iterations I]
//                               print one JSON line of timings per digit size

const DEFAULT_MAX_DIGITS = 100000;
const DEFAULT_ITERATIONS = 11;
const USAGE = "usage: php pi_calculator.php [--mode bench|verify] [--digits N] [--max-digits M] [--iterations I]\n";

function calculatePiDigits(int $digits): array {
    $remaindersLength = intdiv(10 * $digits, 3) + 1;
    $remainders = array_fill(0, $remaindersLength, 2);
    $piDigits = array_fill(0, $digits, 0);

    $tempInvalid = 0; // digits still provisional: a later carry may bump them
    $carryOver = 0;
    for ($i = 0; $i < $digits; $i++) {
        for ($k = $remaindersLength - 1; $k > 0; $k--) {
            $sumOfCarryOver = $remainders[$k] * 10 + $carryOver;
            $carryOver = intdiv($sumOfCarryOver, 2 * $k + 1) * $k;
            $remainders[$k] = $sumOfCarryOver % (2 * $k + 1);
        }
        $sumOfCarryOver = $remainders[0] * 10 + $carryOver;
        $nextNumber = intdiv($sumOfCarryOver, 10);
        $remainders[0] = $sumOfCarryOver % 10;
        if ($nextNumber === 9) {
            $tempInvalid++;
        } elseif ($nextNumber === 10) {
            for ($h = $i - $tempInvalid; $h < $i; $h++) {
                $piDigits[$h] = $piDigits[$h] === 9 ? 0 : $piDigits[$h] + 1;
            }
            $tempInvalid = 1;
            $nextNumber = 0;
        } else {
            $tempInvalid = 1;
        }
        $piDigits[$i] = $nextNumber;
    }
    return $piDigits;
}

function runBenchmark(int $maxDigits, int $iterations): void {
    for ($digits = 10; $digits <= $maxDigits; $digits *= 10) {
        $times = [];
        $checksum = 0;
        for ($i = 0; $i < $iterations; $i++) {
            $start = hrtime(true);
            $result = calculatePiDigits($digits);
            $times[] = (hrtime(true) - $start) / 1e6;
            $checksum = array_sum($result);
        }
        sort($times); // sort(), not asort(): we want re-indexed sorted values
        // %.3F (capital F) is locale-independent
        printf('{"language":"php","digits":%d,"checksum":%d,"best_ms":%.3F,"median_ms":%.3F,"worst_ms":%.3F}' . "\n",
            $digits, $checksum, $times[0],
            $times[intdiv(count($times), 2)], $times[count($times) - 1]);
    }
}

function usage(): int {
    fwrite(STDERR, USAGE);
    return 2;
}

function piCalculatorMain(array $args): int {
    $mode = 'bench';
    $digits = -1;
    $maxDigits = DEFAULT_MAX_DIGITS;
    $iterations = DEFAULT_ITERATIONS;
    for ($i = 0; $i < count($args); $i += 2) {
        if (!isset($args[$i + 1])) {
            return usage();
        }
        $flag = $args[$i];
        $value = $args[$i + 1];
        if ($flag === '--mode') {
            if ($value !== 'bench' && $value !== 'verify') {
                return usage();
            }
            $mode = $value;
        } elseif (in_array($flag, ['--digits', '--max-digits', '--iterations'], true)) {
            if (!ctype_digit($value) || (int)$value < 1) {
                return usage();
            }
            if ($flag === '--digits') {
                $digits = (int)$value;
            } elseif ($flag === '--max-digits') {
                $maxDigits = (int)$value;
            } else {
                $iterations = (int)$value;
            }
        } else {
            return usage();
        }
    }
    if ($mode === 'verify') {
        if ($digits < 1) {
            return usage();
        }
        echo implode('', calculatePiDigits($digits)) . "\n";
        return 0;
    }
    runBenchmark($maxDigits, $iterations);
    return 0;
}
```

- [ ] **Step 4: Rewrite the entry point**

Replace the entire contents of `php_1/pi_calculator.php`:

```php
<?php
require __DIR__ . '/pi_functions.php';
exit(piCalculatorMain(array_slice($argv, 1)));
```

- [ ] **Step 5: Run native tests — must pass**

Run: `php php_1/test_pi_calculator.php && echo "EXIT OK"`
Expected: 6 × `ok - ...` lines, then `EXIT OK`

- [ ] **Step 6: Run the harness slice for php — must pass**

Run: `python3 -m pytest harness/test_verify.py harness/test_bench_format.py -k php -v`
Expected: 5 passed

- [ ] **Step 7: Commit** (per commit policy)

```bash
git add php_1/pi_functions.php php_1/pi_calculator.php php_1/test_pi_calculator.php
git commit -m "feat(php): ms units + sort() fixes, hrtime timing, CLI contract, tests"
```

---

### Task 6: Go — module, native tests + new implementation

**Files:**
- Create: `golang1/go.mod`
- Test: `golang1/pi_calculation_test.go`
- Rewrite: `golang1/pi_calculation.go`
- Delete: `golang1/MakeFile`

- [ ] **Step 1: Create the module file**

Create `golang1/go.mod`:

```
module pi_calculation

go 1.21
```

- [ ] **Step 2: Write the failing native tests**

Create `golang1/pi_calculation_test.go`:

```go
package main

import (
	"os"
	"strings"
	"testing"
)

func loadReference(t *testing.T) string {
	t.Helper()
	data, err := os.ReadFile("../reference/pi_100001.txt")
	if err != nil {
		t.Fatalf("cannot read reference file: %v", err)
	}
	return strings.TrimSpace(string(data))
}

// n=50 is the regression witness for the remainder-array off-by-one.
func TestKnownPrefixes(t *testing.T) {
	reference := loadReference(t)
	for _, n := range []int{1, 10, 50, 100, 1000} {
		got := digitsAsString(calculatePiDigits(n))
		if want := reference[:n]; got != want {
			t.Errorf("calculatePiDigits(%d) = %s, want %s", n, got, want)
		}
	}
}

func TestChecksum1000(t *testing.T) {
	reference := loadReference(t)
	want := 0
	for _, c := range reference[:1000] {
		want += int(c - '0')
	}
	if got := checksum(calculatePiDigits(1000)); got != want {
		t.Errorf("checksum = %d, want %d", got, want)
	}
}
```

- [ ] **Step 3: Run them to make sure they fail**

Run: `(cd golang1 && go test ./...)`
Expected: compile FAIL — `undefined: digitsAsString`, `undefined: checksum` (old code has neither)

- [ ] **Step 4: Rewrite the implementation**

Replace the entire contents of `golang1/pi_calculation.go`:

```go
// Pi digits via the Rabinowitz-Wagon spigot algorithm.
// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
//
// CLI contract shared by every language in this repo:
//   --mode verify --digits N    print the first N digits of pi
//   --mode bench [--max-digits M] [--iterations I]
//                               print one JSON line of timings per digit size
package main

import (
	"fmt"
	"os"
	"sort"
	"strconv"
	"strings"
	"time"
)

const defaultMaxDigits = 100000
const defaultIterations = 11

func calculatePiDigits(digits int) []int {
	remaindersLength := 10*digits/3 + 1
	remainders := make([]int, remaindersLength)
	for i := range remainders {
		remainders[i] = 2
	}
	piDigits := make([]int, digits)

	tempInvalid := 0 // digits still provisional: a later carry may bump them
	carryOver := 0
	for i := 0; i < digits; i++ {
		for k := remaindersLength - 1; k > 0; k-- {
			sumOfCarryOver := remainders[k]*10 + carryOver
			carryOver = sumOfCarryOver / (2*k + 1) * k
			remainders[k] = sumOfCarryOver % (2*k + 1)
		}
		sumOfCarryOver := remainders[0]*10 + carryOver
		nextNumber := sumOfCarryOver / 10
		remainders[0] = sumOfCarryOver % 10
		if nextNumber == 9 {
			tempInvalid++
		} else if nextNumber == 10 {
			for h := i - tempInvalid; h < i; h++ {
				if piDigits[h] == 9 {
					piDigits[h] = 0
				} else {
					piDigits[h]++
				}
			}
			tempInvalid = 1
			nextNumber = 0
		} else {
			tempInvalid = 1
		}
		piDigits[i] = nextNumber
	}
	return piDigits
}

func checksum(digits []int) int {
	sum := 0
	for _, d := range digits {
		sum += d
	}
	return sum
}

func digitsAsString(digits []int) string {
	var builder strings.Builder
	builder.Grow(len(digits))
	for _, d := range digits {
		builder.WriteByte(byte('0' + d))
	}
	return builder.String()
}

func runBenchmark(maxDigits, iterations int) {
	for digits := 10; digits <= maxDigits; digits *= 10 {
		times := make([]float64, iterations)
		sum := 0
		for i := 0; i < iterations; i++ {
			start := time.Now()
			result := calculatePiDigits(digits)
			times[i] = float64(time.Since(start).Nanoseconds()) / 1e6
			sum = checksum(result)
		}
		sort.Float64s(times)
		fmt.Printf("{\"language\":\"go\",\"digits\":%d,\"checksum\":%d,\"best_ms\":%.3f,\"median_ms\":%.3f,\"worst_ms\":%.3f}\n",
			digits, sum, times[0], times[len(times)/2], times[len(times)-1])
	}
}

func usage() int {
	fmt.Fprintln(os.Stderr, "usage: pi_calculation [--mode bench|verify] [--digits N] [--max-digits M] [--iterations I]")
	return 2
}

func run(args []string) int {
	mode := "bench"
	digits := -1
	maxDigits := defaultMaxDigits
	iterations := defaultIterations
	for i := 0; i < len(args); i += 2 {
		if i+1 >= len(args) {
			return usage()
		}
		flag, value := args[i], args[i+1]
		switch flag {
		case "--mode":
			if value != "bench" && value != "verify" {
				return usage()
			}
			mode = value
		case "--digits", "--max-digits", "--iterations":
			n, err := strconv.Atoi(value)
			if err != nil || n < 1 {
				return usage()
			}
			switch flag {
			case "--digits":
				digits = n
			case "--max-digits":
				maxDigits = n
			case "--iterations":
				iterations = n
			}
		default:
			return usage()
		}
	}
	if mode == "verify" {
		if digits < 1 {
			return usage()
		}
		fmt.Println(digitsAsString(calculatePiDigits(digits)))
		return 0
	}
	runBenchmark(maxDigits, iterations)
	return 0
}

func main() {
	os.Exit(run(os.Args[1:]))
}
```

- [ ] **Step 5: Delete the stray MakeFile**

Run: `git rm golang1/MakeFile`

- [ ] **Step 6: Run native tests — must pass**

Run: `(cd golang1 && go test ./...)`
Expected: `ok  pi_calculation`

- [ ] **Step 7: Run the harness slice for go — must pass**

Run: `python3 -m pytest harness/test_verify.py harness/test_bench_format.py -k go -v`
(`go` appears in no other language name or test name, so the filter is unambiguous.)
Expected: 5 passed

- [ ] **Step 8: Commit** (per commit policy)

```bash
git add golang1/go.mod golang1/pi_calculation.go golang1/pi_calculation_test.go
git commit -m "feat(go): go.mod, len() idiom, monotonic timing, CLI contract, tests"
```

---

### Task 7: Java — Gradle modernization, native tests + new implementation

**Files:**
- Modify: `java1/gradle/wrapper/gradle-wrapper.properties:3`
- Modify: `java1/build.gradle`
- Test: `java1/src/test/java/ee/fj/picalc/PiCalculatorTest.java`
- Rewrite: `java1/src/main/java/ee/fj/picalc/PiCalculator.java`

- [ ] **Step 1: Bump the Gradle wrapper**

In `java1/gradle/wrapper/gradle-wrapper.properties`, change:

```properties
distributionUrl=https\://services.gradle.org/distributions/gradle-8.7-bin.zip
```

- [ ] **Step 2: Fix build.gradle**

Replace the entire contents of `java1/build.gradle` (the old `configurations.compile` manifest line breaks on Gradle 7+; there are no runtime deps so Class-Path is pointless):

```gradle
plugins {
    id 'java'
}

group 'ee.fj'
version '1.0-SNAPSHOT'

repositories {
    mavenCentral()
}

dependencies {
    testImplementation 'org.junit.jupiter:junit-jupiter:5.10.2'
    testRuntimeOnly 'org.junit.platform:junit-platform-launcher'
}

test {
    useJUnitPlatform()
}

jar {
    manifest {
        attributes('Main-Class': 'ee.fj.picalc.PiCalculator')
    }
}
```

- [ ] **Step 3: Write the failing native tests**

Create `java1/src/test/java/ee/fj/picalc/PiCalculatorTest.java`:

```java
package ee.fj.picalc;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

class PiCalculatorTest {
	// Gradle runs tests with working directory java1/, so the repo root is one up.
	private static String reference() throws IOException {
		return Files.readString(Path.of("..", "reference", "pi_100001.txt")).trim();
	}

	private static String asString(int[] digits) {
		StringBuilder builder = new StringBuilder(digits.length);
		for (int d : digits) builder.append(d);
		return builder.toString();
	}

	@Test
	void firstDigitIs3() {
		assertEquals("3", asString(PiCalculator.calculatePiDigits(1)));
	}

	@Test
	void first50DigitsOffByOneRegression() {
		// The old remainder array of size 10n/3 (no +1) got digit 50 wrong.
		assertEquals("31415926535897932384626433832795028841971693993751",
				asString(PiCalculator.calculatePiDigits(50)));
	}

	@Test
	void knownPrefixesMatchReference() throws IOException {
		String reference = reference();
		for (int n : new int[] {10, 100, 1000}) {
			assertEquals(reference.substring(0, n),
					asString(PiCalculator.calculatePiDigits(n)), "n=" + n);
		}
	}

	@Test
	void checksum1000() throws IOException {
		String reference = reference();
		long expected = 0;
		for (int i = 0; i < 1000; i++) expected += reference.charAt(i) - '0';
		assertEquals(expected,
				PiCalculator.checksum(PiCalculator.calculatePiDigits(1000)));
	}
}
```

- [ ] **Step 4: Run them to make sure they fail**

Run: `./gradlew -p java1 test` (first run downloads Gradle 8.7)
Expected: compilation FAILED — `cannot find symbol: method calculatePiDigits` (old class is package-private with different methods)

- [ ] **Step 5: Rewrite the implementation**

Replace the entire contents of `java1/src/main/java/ee/fj/picalc/PiCalculator.java`:

```java
package ee.fj.picalc;

import java.util.Arrays;
import java.util.Locale;

/**
 * Pi digits via the Rabinowitz-Wagon spigot algorithm.
 * http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
 *
 * CLI contract shared by every language in this repo:
 *   --mode verify --digits N    print the first N digits of pi
 *   --mode bench [--max-digits M] [--iterations I]
 *                               print one JSON line of timings per digit size
 */
public class PiCalculator {
	static final int DEFAULT_MAX_DIGITS = 100000;
	static final int DEFAULT_ITERATIONS = 11;
	private static final String USAGE =
			"usage: java -jar PiCalculatorJava1-1.0-SNAPSHOT.jar [--mode bench|verify] [--digits N] [--max-digits M] [--iterations I]";

	public static int[] calculatePiDigits(int digits) {
		final int remaindersLength = 10 * digits / 3 + 1;
		final int[] remainders = new int[remaindersLength];
		Arrays.fill(remainders, 2);
		final int[] piDigits = new int[digits];

		int tempInvalid = 0; // digits still provisional: a later carry may bump them
		int carryOver = 0;
		for (int i = 0; i < digits; i++) {
			for (int k = remaindersLength - 1; k > 0; k--) {
				int sumOfCarryOver = remainders[k] * 10 + carryOver;
				carryOver = sumOfCarryOver / (2 * k + 1) * k;
				remainders[k] = sumOfCarryOver % (2 * k + 1);
			}
			int sumOfCarryOver = remainders[0] * 10 + carryOver;
			int nextNumber = sumOfCarryOver / 10;
			remainders[0] = sumOfCarryOver % 10;
			if (nextNumber == 9) {
				tempInvalid++;
			} else if (nextNumber == 10) {
				for (int h = i - tempInvalid; h < i; h++) {
					piDigits[h] = piDigits[h] == 9 ? 0 : piDigits[h] + 1;
				}
				tempInvalid = 1;
				nextNumber = 0;
			} else {
				tempInvalid = 1;
			}
			piDigits[i] = nextNumber;
		}
		return piDigits;
	}

	static long checksum(int[] digits) {
		long sum = 0;
		for (int d : digits) sum += d;
		return sum;
	}

	static String asString(int[] digits) {
		StringBuilder builder = new StringBuilder(digits.length);
		for (int d : digits) builder.append(d);
		return builder.toString();
	}

	private static void runBenchmark(int maxDigits, int iterations) {
		for (int digits = 10; digits <= maxDigits; digits *= 10) {
			double[] times = new double[iterations];
			long checksum = 0;
			for (int i = 0; i < iterations; i++) {
				long start = System.nanoTime();
				int[] result = calculatePiDigits(digits);
				times[i] = (System.nanoTime() - start) / 1e6;
				checksum = checksum(result);
			}
			Arrays.sort(times);
			System.out.printf(Locale.ROOT,
					"{\"language\":\"java\",\"digits\":%d,\"checksum\":%d,\"best_ms\":%.3f,\"median_ms\":%.3f,\"worst_ms\":%.3f}%n",
					digits, checksum, times[0], times[times.length / 2],
					times[times.length - 1]);
		}
	}

	private static int usage() {
		System.err.println(USAGE);
		return 2;
	}

	private static int parsePositive(String value) {
		try {
			int n = Integer.parseInt(value);
			return n >= 1 ? n : -1;
		} catch (NumberFormatException e) {
			return -1;
		}
	}

	static int run(String[] args) {
		String mode = "bench";
		int digitsArg = -1;
		int maxDigits = DEFAULT_MAX_DIGITS;
		int iterations = DEFAULT_ITERATIONS;
		for (int i = 0; i < args.length; i += 2) {
			if (i + 1 >= args.length) return usage();
			String flag = args[i];
			String value = args[i + 1];
			switch (flag) {
				case "--mode":
					if (!value.equals("bench") && !value.equals("verify")) return usage();
					mode = value;
					break;
				case "--digits":
					digitsArg = parsePositive(value);
					if (digitsArg < 1) return usage();
					break;
				case "--max-digits":
					maxDigits = parsePositive(value);
					if (maxDigits < 1) return usage();
					break;
				case "--iterations":
					iterations = parsePositive(value);
					if (iterations < 1) return usage();
					break;
				default:
					return usage();
			}
		}
		if (mode.equals("verify")) {
			if (digitsArg < 1) return usage();
			System.out.println(asString(calculatePiDigits(digitsArg)));
			return 0;
		}
		runBenchmark(maxDigits, iterations);
		return 0;
	}

	public static void main(String... args) {
		System.exit(run(args));
	}
}
```

- [ ] **Step 6: Run native tests — must pass**

Run: `./gradlew -p java1 test`
Expected: BUILD SUCCESSFUL, 4 tests passed

- [ ] **Step 7: Run the harness slice for java — must pass**

Run: `python3 -m pytest harness/test_verify.py harness/test_bench_format.py -k java -v`
Expected: 5 passed

- [ ] **Step 8: Commit** (per commit policy)

```bash
git add java1/gradle/wrapper/gradle-wrapper.properties java1/build.gradle \
        java1/src/main/java/ee/fj/picalc/PiCalculator.java \
        java1/src/test/java/ee/fj/picalc/PiCalculatorTest.java
git commit -m "feat(java): gradle 8.7, nanoTime timing, CLI contract, junit tests"
```

---

### Task 8: C# — net8.0, xUnit tests + new implementation

**Files:**
- Modify: `c_sharp_1/PiCalculator.csproj`
- Create: `c_sharp_1/PiCalculator.Tests/PiCalculator.Tests.csproj`
- Test: `c_sharp_1/PiCalculator.Tests/PiCalculatorTests.cs`
- Rewrite: `c_sharp_1/PiCalculator.cs`

- [ ] **Step 1: Retarget the main project**

Replace the entire contents of `c_sharp_1/PiCalculator.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
    <AssemblyName>PiCalculator</AssemblyName>
    <RootNamespace>PiCalculation1</RootNamespace>
  </PropertyGroup>

</Project>
```

- [ ] **Step 2: Create the test project**

Create `c_sharp_1/PiCalculator.Tests/PiCalculator.Tests.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <IsPackable>false</IsPackable>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.9.0" />
    <PackageReference Include="xunit" Version="2.7.0" />
    <PackageReference Include="xunit.runner.visualstudio" Version="2.5.7" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="../PiCalculator.csproj" />
  </ItemGroup>

</Project>
```

- [ ] **Step 3: Write the failing native tests**

Create `c_sharp_1/PiCalculator.Tests/PiCalculatorTests.cs`:

```csharp
using System.IO;
using System.Linq;
using PiCalculation1;
using Xunit;

public class PiCalculatorTests
{
    // Tests execute from PiCalculator.Tests/bin/<config>/net8.0 — repo root is 5 levels up.
    private static string Reference() =>
        File.ReadAllText(Path.Combine("..", "..", "..", "..", "..",
            "reference", "pi_100001.txt")).Trim();

    [Fact]
    public void FirstDigitIs3() =>
        Assert.Equal("3",
            PiCalculator.AsString(PiCalculator.CalculatePiDigits(1)));

    [Fact]
    public void First50DigitsOffByOneRegression() =>
        // The old remainder array of size 10n/3 (no +1) got digit 50 wrong.
        Assert.Equal("31415926535897932384626433832795028841971693993751",
            PiCalculator.AsString(PiCalculator.CalculatePiDigits(50)));

    [Theory]
    [InlineData(10)]
    [InlineData(100)]
    [InlineData(1000)]
    public void KnownPrefixesMatchReference(int n) =>
        Assert.Equal(Reference().Substring(0, n),
            PiCalculator.AsString(PiCalculator.CalculatePiDigits(n)));

    [Fact]
    public void Checksum1000()
    {
        long expected = Reference().Substring(0, 1000).Sum(c => (long)(c - '0'));
        Assert.Equal(expected,
            PiCalculator.Checksum(PiCalculator.CalculatePiDigits(1000)));
    }
}
```

- [ ] **Step 4: Run them to make sure they fail**

Run: `dotnet test c_sharp_1/PiCalculator.Tests`
Expected: build FAILS — `'PiCalculator' does not contain a definition for 'CalculatePiDigits'` (old class is internal with different members)

- [ ] **Step 5: Rewrite the implementation**

Replace the entire contents of `c_sharp_1/PiCalculator.cs`:

```csharp
using System;
using System.Diagnostics;
using System.Globalization;
using System.Text;

namespace PiCalculation1
{
    /// <summary>
    /// Pi digits via the Rabinowitz-Wagon spigot algorithm.
    /// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
    ///
    /// CLI contract shared by every language in this repo:
    ///   --mode verify --digits N    print the first N digits of pi
    ///   --mode bench [--max-digits M] [--iterations I]
    ///                               print one JSON line of timings per digit size
    /// </summary>
    public class PiCalculator
    {
        private const int DefaultMaxDigits = 100000;
        private const int DefaultIterations = 11;
        private const string Usage =
            "usage: PiCalculator [--mode bench|verify] [--digits N] [--max-digits M] [--iterations I]";

        public static int[] CalculatePiDigits(int digits)
        {
            int remaindersLength = 10 * digits / 3 + 1;
            int[] remainders = new int[remaindersLength];
            Array.Fill(remainders, 2);
            int[] piDigits = new int[digits];

            int tempInvalid = 0; // digits still provisional: a later carry may bump them
            int carryOver = 0;
            for (int i = 0; i < digits; i++)
            {
                for (int k = remaindersLength - 1; k > 0; k--)
                {
                    int sumOfCarryOver = remainders[k] * 10 + carryOver;
                    carryOver = sumOfCarryOver / (2 * k + 1) * k;
                    remainders[k] = sumOfCarryOver % (2 * k + 1);
                }
                int sumZero = remainders[0] * 10 + carryOver;
                int nextNumber = sumZero / 10;
                remainders[0] = sumZero % 10;
                if (nextNumber == 9)
                {
                    tempInvalid++;
                }
                else if (nextNumber == 10)
                {
                    for (int h = i - tempInvalid; h < i; h++)
                    {
                        piDigits[h] = piDigits[h] == 9 ? 0 : piDigits[h] + 1;
                    }
                    tempInvalid = 1;
                    nextNumber = 0;
                }
                else
                {
                    tempInvalid = 1;
                }
                piDigits[i] = nextNumber;
            }
            return piDigits;
        }

        public static long Checksum(int[] digits)
        {
            long sum = 0;
            foreach (int d in digits) sum += d;
            return sum;
        }

        public static string AsString(int[] digits)
        {
            var builder = new StringBuilder(digits.Length);
            foreach (int d in digits) builder.Append((char)('0' + d));
            return builder.ToString();
        }

        private static void RunBenchmark(int maxDigits, int iterations)
        {
            for (int digits = 10; digits <= maxDigits; digits *= 10)
            {
                double[] times = new double[iterations];
                long checksum = 0;
                for (int i = 0; i < iterations; i++)
                {
                    var stopwatch = Stopwatch.StartNew();
                    int[] result = CalculatePiDigits(digits);
                    stopwatch.Stop();
                    times[i] = stopwatch.Elapsed.TotalMilliseconds;
                    checksum = Checksum(result);
                }
                Array.Sort(times);
                Console.WriteLine(string.Format(CultureInfo.InvariantCulture,
                    "{{\"language\":\"csharp\",\"digits\":{0},\"checksum\":{1},\"best_ms\":{2:F3},\"median_ms\":{3:F3},\"worst_ms\":{4:F3}}}",
                    digits, checksum, times[0], times[times.Length / 2],
                    times[times.Length - 1]));
            }
        }

        private static int Fail()
        {
            Console.Error.WriteLine(Usage);
            return 2;
        }

        public static int Main(string[] args)
        {
            string mode = "bench";
            int digitsArg = -1;
            int maxDigits = DefaultMaxDigits;
            int iterations = DefaultIterations;
            for (int i = 0; i < args.Length; i += 2)
            {
                if (i + 1 >= args.Length) return Fail();
                string flag = args[i];
                string value = args[i + 1];
                switch (flag)
                {
                    case "--mode":
                        if (value != "bench" && value != "verify") return Fail();
                        mode = value;
                        break;
                    case "--digits":
                    case "--max-digits":
                    case "--iterations":
                        if (!int.TryParse(value, NumberStyles.None,
                                CultureInfo.InvariantCulture, out int n) || n < 1)
                        {
                            return Fail();
                        }
                        if (flag == "--digits") digitsArg = n;
                        else if (flag == "--max-digits") maxDigits = n;
                        else iterations = n;
                        break;
                    default:
                        return Fail();
                }
            }
            if (mode == "verify")
            {
                if (digitsArg < 1) return Fail();
                Console.WriteLine(AsString(CalculatePiDigits(digitsArg)));
                return 0;
            }
            RunBenchmark(maxDigits, iterations);
            return 0;
        }
    }
}
```

- [ ] **Step 6: Run native tests — must pass**

Run: `dotnet test c_sharp_1/PiCalculator.Tests`
Expected: Passed! — 6 tests (2 facts + 3 theory cases + checksum)

- [ ] **Step 7: Run the harness slice for csharp — must pass**

Run: `python3 -m pytest harness/test_verify.py harness/test_bench_format.py -k csharp -v`
Expected: 5 passed

- [ ] **Step 8: Commit** (per commit policy)

```bash
git add c_sharp_1/PiCalculator.csproj c_sharp_1/PiCalculator.cs c_sharp_1/PiCalculator.Tests
git commit -m "feat(csharp): net8.0, Stopwatch timing, CLI contract, xunit tests"
```

---

### Task 9: C++ — CMake, plain-assert tests + new implementation

**Files:**
- Create: `cplusplus_1/pi_algorithm.h`, `cplusplus_1/pi_algorithm.cpp`
- Create: `cplusplus_1/pi_calculator_main.cpp`
- Test: `cplusplus_1/test_pi_algorithm.cpp`
- Create: `cplusplus_1/CMakeLists.txt`
- Delete: `cplusplus_1/PiCalculator.cpp`, `cplusplus_1/PiCalculator.sln`, `cplusplus_1/PiCalculator.vcxproj`, `cplusplus_1/PiCalculator.vcxproj.filters`

- [ ] **Step 1: Write the header**

Create `cplusplus_1/pi_algorithm.h`:

```cpp
#pragma once

#include <vector>

// Returns the first `digits` digits of pi (leading 3 included) via the
// Rabinowitz-Wagon spigot algorithm.
// http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml
std::vector<int> calculatePiDigits(int digits);
```

- [ ] **Step 2: Write the failing test executable**

Create `cplusplus_1/test_pi_algorithm.cpp`:

```cpp
// Plain-assert tests; built in Release too, so keep assert() alive:
#undef NDEBUG
#include "pi_algorithm.h"

#include <cassert>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

static std::string asString(const std::vector<int>& digits) {
	std::string out;
	out.reserve(digits.size());
	for (int d : digits) out.push_back(static_cast<char>('0' + d));
	return out;
}

static std::string loadReference() {
	// ctest runs this with WORKING_DIRECTORY = cplusplus_1/ (see CMakeLists).
	std::ifstream file("../reference/pi_100001.txt");
	assert(file.good() && "reference file not found - run via ctest");
	std::string digits;
	file >> digits;
	return digits;
}

int main() {
	const std::string reference = loadReference();

	assert(asString(calculatePiDigits(1)) == "3");
	assert(asString(calculatePiDigits(10)) == "3141592653");
	// The old remainder array of size 10n/3 (no +1) got digit 50 wrong.
	assert(asString(calculatePiDigits(50)) ==
	       "31415926535897932384626433832795028841971693993751");
	assert(asString(calculatePiDigits(100)) == reference.substr(0, 100));
	assert(asString(calculatePiDigits(1000)) == reference.substr(0, 1000));

	long long expectedChecksum = 0;
	for (int i = 0; i < 1000; i++) expectedChecksum += reference[i] - '0';
	long long actualChecksum = 0;
	for (int d : calculatePiDigits(1000)) actualChecksum += d;
	assert(actualChecksum == expectedChecksum);

	std::cout << "all pi_algorithm tests passed" << std::endl;
	return 0;
}
```

- [ ] **Step 3: Write CMakeLists**

Create `cplusplus_1/CMakeLists.txt`:

```cmake
cmake_minimum_required(VERSION 3.16)
project(PiCalculator CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
	set(CMAKE_BUILD_TYPE Release)
endif()

add_library(pi_algorithm pi_algorithm.cpp)

add_executable(pi_calculator pi_calculator_main.cpp)
target_link_libraries(pi_calculator PRIVATE pi_algorithm)

enable_testing()
add_executable(pi_algorithm_tests test_pi_algorithm.cpp)
target_link_libraries(pi_algorithm_tests PRIVATE pi_algorithm)
add_test(NAME pi_algorithm_tests COMMAND pi_algorithm_tests
         WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR})
```

- [ ] **Step 4: Confirm the red state (link failure)**

Run: `cmake -S cplusplus_1 -B cplusplus_1/build -DCMAKE_BUILD_TYPE=Release && cmake --build cplusplus_1/build`
Expected: FAILS — `pi_algorithm.cpp` does not exist yet (configure or build error). This is the red state.

- [ ] **Step 5: Write the algorithm implementation**

Create `cplusplus_1/pi_algorithm.cpp`:

```cpp
#include "pi_algorithm.h"

std::vector<int> calculatePiDigits(int digits) {
	const int remaindersLength = 10 * digits / 3 + 1;
	std::vector<int> remainders(remaindersLength, 2);
	std::vector<int> piDigits(digits, 0);

	int tempInvalid = 0;  // digits still provisional: a later carry may bump them
	int carryOver = 0;
	for (int i = 0; i < digits; i++) {
		for (int k = remaindersLength - 1; k > 0; k--) {
			const int sumOfCarryOver = remainders[k] * 10 + carryOver;
			carryOver = sumOfCarryOver / (2 * k + 1) * k;
			remainders[k] = sumOfCarryOver % (2 * k + 1);
		}
		const int sumOfCarryOver = remainders[0] * 10 + carryOver;
		int nextNumber = sumOfCarryOver / 10;
		remainders[0] = sumOfCarryOver % 10;
		if (nextNumber == 9) {
			tempInvalid++;
		} else if (nextNumber == 10) {
			for (int h = i - tempInvalid; h < i; h++) {
				piDigits[h] = piDigits[h] == 9 ? 0 : piDigits[h] + 1;
			}
			tempInvalid = 1;
			nextNumber = 0;
		} else {
			tempInvalid = 1;
		}
		piDigits[i] = nextNumber;
	}
	return piDigits;
}
```

- [ ] **Step 6: Write the CLI main**

Create `cplusplus_1/pi_calculator_main.cpp`:

```cpp
// CLI contract shared by every language in this repo:
//   --mode verify --digits N    print the first N digits of pi
//   --mode bench [--max-digits M] [--iterations I]
//                               print one JSON line of timings per digit size
#include "pi_algorithm.h"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

namespace {

constexpr int kDefaultMaxDigits = 100000;
constexpr int kDefaultIterations = 11;
const char* kUsage =
    "usage: pi_calculator [--mode bench|verify] [--digits N] "
    "[--max-digits M] [--iterations I]";

long long checksum(const std::vector<int>& digits) {
	long long sum = 0;
	for (int d : digits) sum += d;
	return sum;
}

void runBenchmark(int maxDigits, int iterations) {
	for (int digits = 10; digits <= maxDigits; digits *= 10) {
		std::vector<double> times;
		times.reserve(iterations);
		long long sum = 0;
		for (int i = 0; i < iterations; i++) {
			const auto start = std::chrono::steady_clock::now();
			const std::vector<int> result = calculatePiDigits(digits);
			const std::chrono::duration<double, std::milli> elapsed =
			    std::chrono::steady_clock::now() - start;
			times.push_back(elapsed.count());
			sum = checksum(result);
		}
		std::sort(times.begin(), times.end());
		std::printf(
		    "{\"language\":\"cpp\",\"digits\":%d,\"checksum\":%lld,"
		    "\"best_ms\":%.3f,\"median_ms\":%.3f,\"worst_ms\":%.3f}\n",
		    digits, sum, times.front(), times[times.size() / 2], times.back());
	}
}

int usage() {
	std::cerr << kUsage << std::endl;
	return 2;
}

bool parsePositive(const char* text, int& out) {
	char* end = nullptr;
	const long value = std::strtol(text, &end, 10);
	if (end == text || *end != '\0' || value < 1 || value > 1000000000L) {
		return false;
	}
	out = static_cast<int>(value);
	return true;
}

}  // namespace

int main(int argc, char** argv) {
	std::string mode = "bench";
	int digitsArg = -1;
	int maxDigits = kDefaultMaxDigits;
	int iterations = kDefaultIterations;
	for (int i = 1; i < argc; i += 2) {
		if (i + 1 >= argc) return usage();
		const std::string flag = argv[i];
		const char* value = argv[i + 1];
		if (flag == "--mode") {
			mode = value;
			if (mode != "bench" && mode != "verify") return usage();
		} else if (flag == "--digits") {
			if (!parsePositive(value, digitsArg)) return usage();
		} else if (flag == "--max-digits") {
			if (!parsePositive(value, maxDigits)) return usage();
		} else if (flag == "--iterations") {
			if (!parsePositive(value, iterations)) return usage();
		} else {
			return usage();
		}
	}
	if (mode == "verify") {
		if (digitsArg < 1) return usage();
		std::string out;
		for (int d : calculatePiDigits(digitsArg)) {
			out.push_back(static_cast<char>('0' + d));
		}
		std::cout << out << std::endl;
		return 0;
	}
	runBenchmark(maxDigits, iterations);
	return 0;
}
```

- [ ] **Step 7: Delete the MSVC project files and old source**

Run: `git rm cplusplus_1/PiCalculator.cpp cplusplus_1/PiCalculator.sln cplusplus_1/PiCalculator.vcxproj cplusplus_1/PiCalculator.vcxproj.filters`

- [ ] **Step 8: Build and run native tests — must pass**

Run:
```bash
cmake -S cplusplus_1 -B cplusplus_1/build -DCMAKE_BUILD_TYPE=Release
cmake --build cplusplus_1/build --config Release
ctest --test-dir cplusplus_1/build --output-on-failure -C Release
```
Expected: `100% tests passed, 0 tests failed out of 1`

- [ ] **Step 9: Run the harness slice for cpp — must pass**

Run: `python3 -m pytest harness/test_verify.py harness/test_bench_format.py -k cpp -v`
Expected: 5 passed

- [ ] **Step 10: Commit** (per commit policy)

```bash
git add cplusplus_1/CMakeLists.txt cplusplus_1/pi_algorithm.h cplusplus_1/pi_algorithm.cpp \
        cplusplus_1/pi_calculator_main.cpp cplusplus_1/test_pi_algorithm.cpp
git commit -m "feat(cpp): cmake build, steady_clock timing, CLI contract, ctest"
```

---

### Task 10: Benchmark runner + retire the legacy runner

**Files:**
- Create: `harness/run_benchmarks.py`
- Test: `harness/test_runner.py`
- Delete: `run_all.py`, `configuration.json`
- Modify: `.gitignore`

- [ ] **Step 1: Write the failing unit tests for the runner helpers**

Create `harness/test_runner.py`:

```python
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
```

- [ ] **Step 2: Run them to make sure they fail**

Run: `python3 -m pytest harness/test_runner.py -v`
Expected: collection ERROR — `ModuleNotFoundError: No module named 'run_benchmarks'`

- [ ] **Step 3: Write the runner**

Create `harness/run_benchmarks.py`:

```python
#!/usr/bin/env python3
"""Build every language, run the pi benchmark, validate checksums,
write results/results.json + results/results.md, print the table."""
import argparse
import json
import os
import subprocess
import sys

from languages import LANGUAGES, REPO_ROOT, ensure_built, is_available

RESULTS_DIR = os.path.join(REPO_ROOT, "results")


def run_language(lang, max_digits, iterations):
    proc = subprocess.run(
        lang["command"]() + ["--mode", "bench",
                             "--max-digits", str(max_digits),
                             "--iterations", str(iterations)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise SystemExit("%s failed (exit %d):\n%s" % (
            lang["name"], proc.returncode, proc.stderr))
    return [json.loads(line)
            for line in proc.stdout.strip().splitlines() if line.strip()]


def validate_checksums(all_results):
    """Every language must report the same digit checksum per size."""
    by_digits = {}
    for language, records in all_results.items():
        for record in records:
            by_digits.setdefault(record["digits"], {})[language] = record["checksum"]
    for digits, checksums in sorted(by_digits.items()):
        if len(set(checksums.values())) > 1:
            raise SystemExit(
                "checksum mismatch at %d digits: %s — at least one "
                "implementation computed wrong digits" % (digits, checksums))


def format_table(all_results):
    """Markdown table: rows = digit sizes, columns = languages ordered by
    the largest size's median."""
    sizes = sorted({record["digits"]
                    for records in all_results.values() for record in records})
    largest = sizes[-1]

    def largest_median(language):
        for record in all_results[language]:
            if record["digits"] == largest:
                return record["median_ms"]
        return float("inf")

    languages = sorted(all_results, key=largest_median)
    medians = {(record["digits"], language): record["median_ms"]
               for language, records in all_results.items()
               for record in records}
    lines = [
        "| digits | " + " | ".join(languages) + " |",
        "| ---: | " + " | ".join("---:" for _ in languages) + " |",
    ]
    for size in sizes:
        cells = ["%.3f" % medians[(size, language)]
                 if (size, language) in medians else "-"
                 for language in languages]
        lines.append("| " + str(size) + " | " + " | ".join(cells) + " |")
    return ("\n".join(lines)
            + "\n\n(median ms per run; columns ordered by "
            + str(largest) + "-digit median)\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-digits", type=int, default=100000)
    parser.add_argument("--iterations", type=int, default=11)
    parser.add_argument("--skip-build", action="store_true",
                        help="reuse existing binaries")
    parser.add_argument("--languages",
                        help="comma-separated subset, e.g. cpp,go")
    args = parser.parse_args(argv)

    selected = [lang for lang in LANGUAGES
                if args.languages is None
                or lang["name"] in args.languages.split(",")]
    all_results = {}
    for lang in selected:
        if not is_available(lang):
            print("skipping %s: %s not installed" % (
                lang["name"], lang["required_tool"]), file=sys.stderr)
            continue
        if not args.skip_build:
            print("building %s..." % lang["name"], file=sys.stderr)
            ensure_built(lang)
        print("running %s..." % lang["name"], file=sys.stderr)
        all_results[lang["name"]] = run_language(
            lang, args.max_digits, args.iterations)

    if not all_results:
        raise SystemExit("no languages were run")
    validate_checksums(all_results)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "results.json"), "w") as f:
        json.dump(all_results, f, indent=2)
    table = format_table(all_results)
    with open(os.path.join(RESULTS_DIR, "results.md"), "w") as f:
        f.write(table)
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run the unit tests — must pass**

Run: `python3 -m pytest harness/test_runner.py -v`
Expected: 4 passed

- [ ] **Step 5: Smoke-run the runner end to end**

Run: `python3 harness/run_benchmarks.py --max-digits 1000 --iterations 3`
Expected: build/run logs on stderr, then a markdown table with rows 10/100/1000 and one column per installed language; `results/results.json` and `results/results.md` created. No checksum error.

- [ ] **Step 6: Retire the legacy runner and ignore generated dirs**

Run: `git rm run_all.py configuration.json`

Replace the entire contents of `.gitignore`:

```
.vs
.idea
*.iml
results/
cplusplus_1/build/
golang1/bin/
```

- [ ] **Step 7: Commit** (per commit policy)

```bash
git add harness/run_benchmarks.py harness/test_runner.py .gitignore
git commit -m "feat(harness): cross-platform benchmark runner with checksum validation"
```

---

### Task 11: README rewrite

**Files:**
- Rewrite: `README.md`

- [ ] **Step 1: Rewrite the README**

Replace the entire contents of `README.md`:

```markdown
# Battle of Languages

Fellow developers keep asking which language is "the best" and proving it
with hello-world examples. Syntax is a matter of taste — but raw CPU
performance on identical logic is measurable. So this repo implements the
**same single-threaded π-digit algorithm in seven languages** and times it.

## The rules

- **Vanilla language only.** The benchmark code has zero runtime
  dependencies, so no community-library bias. (Test tooling — pytest,
  JUnit, xUnit — is dev-only and never measured.)
- **No I/O inside the timed region.** Nothing slows the math down.
- **Single thread.** Otherwise some languages get a huge head start.
- **Identical logic.** Every implementation is a line-for-line port of the
  same algorithm and must produce byte-identical, verified digits.

## The algorithm

All implementations use the [Rabinowitz–Wagon spigot
algorithm](http://cut-the-knot.org/Curriculum/Algorithms/SpigotForPi.shtml):
integer-only arithmetic that streams out digits of π one at a time. It is
CPU-bound, O(n²), and brutal on tight loops — exactly what we want.

Correctness is enforced, not assumed: every program can print its digits
(`--mode verify`), tests compare them against `reference/pi_100001.txt`
(generated by two independent Machin-like formulas that must agree), and
every benchmark line carries a digit checksum that the runner cross-checks
across all languages.

## Quick start

Prerequisites (install whichever you want to race; missing ones are skipped):

| Language | Toolchain |
| --- | --- |
| C++ | CMake ≥ 3.16 + any C++17 compiler |
| C# | .NET SDK 8.0 |
| Java | JDK 17+ (Gradle 8.7 via wrapper) |
| Node.js | Node 18+ |
| PHP | PHP 7.3+ |
| Go | Go 1.21+ |
| Python | Python 3.8+ |

Run the whole battle:

```bash
python3 harness/run_benchmarks.py
```

This builds every available language, runs the benchmark, validates that
all implementations computed identical digits, and prints a comparison
table (also saved to `results/results.md` and `results/results.json`).

Useful flags: `--max-digits 1000` for a quick run, `--iterations 3`,
`--languages cpp,go`, `--skip-build`.

### CLI contract

Every program speaks the same interface:

```
--mode verify --digits N      print the first N digits of pi (incl. the 3)
--mode bench [--max-digits M] [--iterations I]
                              one JSON line of timings per digit size
```

Bench output: `{"language":"go","digits":100,"checksum":463,"best_ms":0.412,"median_ms":0.433,"worst_ms":1.020}`
— best/median/worst over I iterations (default 11), milliseconds, monotonic
high-resolution clocks.

### Tests

```bash
python3 -m pytest harness/          # cross-language: verify + bench format
python3 -m pytest python1/          # plus per-language native suites:
node --test node1/
php php_1/test_pi_calculator.php
(cd golang1 && go test ./...)
./gradlew -p java1 test
dotnet test c_sharp_1/PiCalculator.Tests
ctest --test-dir cplusplus_1/build --output-on-failure -C Release
```

## Results

Current numbers live in [`results/results.md`](results/results.md) after a
run on your machine — publish yours via PR if you like.

**A note on earlier conclusions:** previous versions of this README claimed
PHP was "surprisingly quick" and Node merely decent. Those numbers were
bugs, not benchmarks: PHP reported *seconds* where every other language
reported milliseconds (and computed best/median/worst from an unsorted
array), and Node sorted its timings lexicographically. Both are fixed, all
implementations are now checksum-validated, and numbers should be
re-measured before drawing conclusions.

## Know more optimisation tricks?

Go ahead, do PR! 😍 Just keep the deal: the algorithm must stay logically
identical in all seven languages, and both the native tests and
`python3 -m pytest harness/` must pass.
```

- [ ] **Step 2: Verify the referenced commands exist**

Run: `python3 -m pytest harness/ -q --collect-only | tail -3`
Expected: lists collected tests without errors (all files referenced in the README's test section exist).

- [ ] **Step 3: Commit** (per commit policy)

```bash
git add README.md
git commit -m "docs: rewrite README - rules, quick start, retraction of buggy results"
```

---

### Task 12: Final verification sweep

**Files:** none (verification only)

- [ ] **Step 1: Full harness run**

Run: `python3 -m pytest harness/ -v`
Expected: all collected tests pass (languages without installed toolchains show as SKIPPED, never FAILED). Allow several minutes — the 10000-digit Python verify is the slowest case.

- [ ] **Step 2: All native suites**

Run each (skip any whose toolchain is not installed):
```bash
python3 -m pytest python1/ -v
node --test node1/
php php_1/test_pi_calculator.php
(cd golang1 && go test ./...)
./gradlew -p java1 test
dotnet test c_sharp_1/PiCalculator.Tests
ctest --test-dir cplusplus_1/build --output-on-failure -C Release
```
Expected: every suite green.

- [ ] **Step 3: Real runner smoke test with table**

Run: `python3 harness/run_benchmarks.py --max-digits 10000 --iterations 5`
Expected: table with rows 10–10000, no checksum errors. (The full
100000-digit default run works the same way but takes a long time in
Python — run it separately when publishing real numbers.)

- [ ] **Step 4: Repo hygiene check**

Run: `git status --short`
Expected: clean except `results/` (gitignored) and any uncommitted spec/plan docs. Confirm `run_all.py`, `configuration.json`, `golang1/MakeFile`, and the four old `cplusplus_1/PiCalculator.*` files are gone.

- [ ] **Step 5: Report**

Summarize: bugs fixed (PHP units + asort, Node sort, off-by-one), all
seven languages green on native + harness tests, runner table output.
Recommend re-measuring full benchmarks before publishing numbers in the
README.
```
