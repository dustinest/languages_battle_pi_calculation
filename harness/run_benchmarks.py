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
