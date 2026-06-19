# Pi Benchmark Overhaul — Design

**Date:** 2026-06-11
**Status:** Approved by Margus (sections reviewed incrementally)

## Background

The repo benchmarks the same Rabinowitz–Wagon spigot π algorithm across seven
languages (C++, C#, Java, Node.js, PHP, Go, Python). A code review found:

1. **PHP reports seconds, not milliseconds** (`microtime` difference rounded
   without ×1000) — invalidates the README's "PHP is surprisingly quick"
   conclusion.
2. **PHP `asort()` preserves keys**, so best/median/worst index the 1st, 6th,
   and 11th *runs*, not the sorted values.
3. **Node `sort()` without comparator** sorts timings lexicographically.
4. **Shared off-by-one**: all seven size the remainder array as `⌊10n/3⌋`;
   the correct bound is `⌊10n/3⌋ + 1`. Verified empirically: at n=50 the last
   digit is wrong (…93750 instead of …93751).
5. No implementation ever prints or checks the computed digits (which is how
   1–4 survived, and leaves the C++ build open to dead-code elimination).
6. Wall-clock millisecond timers make the 10/100/1000-digit rows read 0.
7. Builds and runner are Windows-only; toolchains are outdated
   (netcoreapp3.1, no go.mod).

## Goal

Full overhaul, TDD-first: correctness tests must exist and fail before any
fix lands. Both native per-language unit tests and a central cross-language
harness. Cross-platform (macOS, Linux, Windows). Machine-readable benchmark
output aggregated into a comparison table.

**Invariant:** the benchmarked inner spigot loop stays logically identical
across all seven languages, and the benchmark application code stays vanilla —
no runtime dependencies. Test tooling is dev-only.

## Architecture

Repo keeps one directory per language and gains:

```
reference/
  generate.py          # Machin-formula integer-arithmetic generator (committed)
  pi_100001.txt        # "3" + 100,000 decimals (committed)
harness/
  run_benchmarks.py    # builds, runs bench mode, validates, renders table
  test_verify.py       # pytest: binaries in verify mode vs reference file
  test_bench_format.py # pytest: JSON line schema + cross-language checksums
results/               # gitignored output: results.json, results.md
docs/superpowers/specs # this document
```

Each language project is restructured identically:

- **Pure algorithm function** `calculatePiDigits(n)` (idiomatic casing per
  language) returning the digit array; first digit is the leading `3`.
- **CLI contract**, hand-rolled parsing, identical in all seven:
  - `--mode verify --digits N` → print the first N digits of π as one line
    (e.g. `3141592653`), exit 0.
  - `--mode bench [--max-digits M] [--iterations I]` (default mode; defaults
    M=100000, I=11) → for each size 10, 100, …, M print one JSON line:
    `{"language":"java","digits":100,"checksum":463,"best_ms":0.412,"median_ms":0.433,"worst_ms":1.020}`
    JSON is emitted via string formatting (flat object, no library).
  - Unknown/malformed args → usage on stderr, exit 2.
- **`checksum`** = sum of all computed digits. Forces the result to be used
  (prevents dead-code elimination) and lets the harness cross-check all
  languages agree on every benchmark run.

Data flow: native tests call `calculatePiDigits` directly; harness verify
tests run the built binaries and diff against the reference file (failure
message names the language and first mismatching digit index); the runner
parses bench-mode JSON, cross-checks checksums, renders the table.

## Algorithm fixes (uniform)

- Remainder array length: `⌊10·n/3⌋ + 1`.
- PHP: `sort()` instead of `asort()`; report milliseconds.
- Node: numeric comparator `(a, b) => a - b`.
- The inner spigot loop is otherwise unchanged.

## Timing

Monotonic, high-resolution, reported as float milliseconds (~3 decimals):

| Language | Timer |
|---|---|
| C++ | `std::chrono::steady_clock` |
| Java | `System.nanoTime()` |
| C# | `System.Diagnostics.Stopwatch` |
| Node | `process.hrtime.bigint()` |
| PHP | `hrtime(true)` |
| Go | `time.Since(start)` |
| Python | `time.perf_counter_ns()` |

Timed region is unchanged (allocation + initialization + computation).
Statistics stay best/median/worst over 11 iterations (odd count → true
median), from a numerically sorted list.

## Test strategy

**Native unit tests** (call the algorithm function directly):

| Project | Framework | Dependency cost |
|---|---|---|
| golang1 | `go test` | none |
| node1 | `node:test` + `assert` | none |
| python1 | `pytest` | dev-only (needed by harness anyway) |
| cplusplus_1 | plain `assert` test executable via CMake/CTest | none |
| php_1 | plain PHP assert script, exit 1 on failure | none |
| java1 | JUnit 5 via Gradle | dev-only |
| c_sharp_1 | xUnit via `dotnet test` | dev-only |

Shared cases in every suite: n = 1 (`"3"`), 10, **50** (off-by-one
regression), 100, 1000 — against expected digits loaded from `reference/`
(tiny cases may be inline literals). Plus a checksum test at n = 1000.

**Central harness** (pytest):
- `test_verify.py`: every built binary, verify mode, n = 50 / 1000 / 10000,
  diffed against the reference file.
- `test_bench_format.py`: bench mode with small `--max-digits`; JSON lines
  parse, carry all required fields, and checksums match the reference across
  languages.

**TDD ordering** (red → green per step):
1. Reference generator + file, validated against two independent formulas.
2. Native unit tests written against the not-yet-existing function → red.
3. Per language: extract function, fix bugs, upgrade timer → green.
   (For compiled languages the initial red may be a compile failure; the bug
   fixes themselves get genuine failing-then-passing tests.)
4. Harness verify tests → red → implement CLI contract → green.
5. Bench-format tests → red → implement JSON bench output → green.
6. Runner and table on top.

## Builds and runner

- **C++**: CMake (Release, `-O2`/`/O2`) replaces `.sln`/`.vcxproj`; delete
  the commented-out dead argument-parsing block in `main`.
- **C#**: retarget net8.0; build/run via `dotnet`.
- **Java**: keep Gradle (bump wrapper if needed); runnable jar.
- **Go**: add `go.mod`; drop the stray `MakeFile`; fix `cap()` → `len()`.
- **Node / PHP / Python**: no build; minimum versions documented
  (Node 18+, PHP 7.3+, Python 3.8+).

**Runner** `harness/run_benchmarks.py` (replaces `run_all.py` and
`configuration.json`):
- Internal language registry: build command, run command, binary path;
  platform differences (`.exe`, `python` vs `python3`) resolved via
  `platform.system()`.
- Flow: build all (`--skip-build` to reuse) → bench each → parse JSON →
  **abort if checksums disagree** → write `results/results.json` → print
  table, also saved as `results/results.md`.
- Missing toolchains → skip that language with a warning.
- Runner failures surface the language name and captured stderr.

**Table**: rows = digit sizes, columns = languages ordered by 100k median,
cells = median ms.

## README rewrite

The README gets a full editing pass, not just a patch. New structure:

1. **Intro** — what the project is (same single-threaded spigot π algorithm
   in seven languages, timed), in clean English; keep the original's friendly
   tone but fix grammar throughout.
2. **The rules** — vanilla language only, no I/O during timing, single
   thread; clarified that the no-dependency rule applies to benchmark code
   and that test tooling is dev-only.
3. **The algorithm** — one short paragraph on the Rabinowitz–Wagon spigot
   with the existing cut-the-knot link (currently buried in a Java comment),
   and why every implementation must produce verifiably identical digits.
4. **Quick start** — prerequisites table (toolchain + minimum version per
   language), then: `python harness/run_benchmarks.py` for the full battle,
   per-language build/run/test commands, and the CLI contract
   (`--mode verify|bench`, flags) documented once.
5. **Results** — table generated by the runner (`results/results.md`)
   pasted/linked here. Old conclusions are replaced: an honest note explains
   that previous numbers were invalid (PHP reported seconds and unsorted
   stats; Node sorted timings as strings) and that current numbers come from
   the checksum-validated runner.
6. **Contributing** — keep the "know more optimisation tricks? Do a PR! 😍"
   spirit, plus: any PR must keep the algorithm logically identical across
   languages and pass both native tests and the harness.

## Out of scope

- Multi-threading, alternative π algorithms, new languages.
- CI setup (can be a follow-up).
- Re-running the full 100k benchmark suite on all platforms (the runner
  enables it; publishing new numbers is a separate exercise).
