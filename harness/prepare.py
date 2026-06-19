#!/usr/bin/env python3
"""Preflight + build-all for the pi benchmark.

For every language this reports the tools needed to BUILD and to RUN it,
whether those tools are installed, and — when a build is needed and the
build tools exist — compiles it. Interpreted languages (Node, PHP, Python)
have nothing to compile and are simply checked for their run tool.

Run this once before `run_benchmarks.py` or `pytest harness/`:

    python3 harness/prepare.py            # check tools and build what's needed
    python3 harness/prepare.py --check    # report only, never build
    python3 harness/prepare.py --force     # rebuild even if up to date
    python3 harness/prepare.py --languages cpp,go
    python3 harness/prepare.py --strict    # exit non-zero unless ALL are ready

Exit codes: non-zero if any build was attempted and failed, or (with
--strict) if any selected language is not ready to run. Missing toolchains
are reported as warnings, not errors, so the script is useful on machines
that only have some languages installed.
"""
import argparse
import subprocess
import sys

from languages import (LANGUAGES, REPO_ROOT, artifact_exists, resolve_tool,
                       tool_label)


def decide_action(has_build_step, build_tools_ok, artifact_present, force,
                  check_only):
    """Decide what to do for one language. Pure function (no side effects).

    Returns one of:
      "run-only"    - interpreted; nothing to compile
      "blocked"     - needs compiling but the build tools are missing
      "build"       - compile now
      "would-build" - check-only: a build is needed but won't be run
      "up-to-date"  - already compiled and not forced
    """
    if not has_build_step:
        return "run-only"
    if not build_tools_ok:
        return "blocked"
    if force or not artifact_present:
        return "would-build" if check_only else "build"
    return "up-to-date"


def _tool_report(specs):
    """Resolve every tool spec; return (all_present, missing_labels)."""
    missing = [tool_label(spec) for spec in specs if resolve_tool(spec) is None]
    return (not missing, missing)


def _run_build(lang):
    """Run a language's build commands; return (ok, output)."""
    for cmd in lang["build"]:
        proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True,
                              text=True)
        if proc.returncode != 0:
            return False, "$ %s\n%s%s" % (" ".join(cmd), proc.stdout,
                                          proc.stderr)
    return True, ""


def prepare_language(lang, force, check_only):
    """Check tools and (re)build one language. Returns a result dict."""
    build_ok, build_missing = _tool_report(lang["build_tools"])
    run_ok, run_missing = _tool_report(lang["run_tools"])
    has_build_step = bool(lang["build"])

    action = decide_action(has_build_step, build_ok, artifact_exists(lang),
                           force, check_only)

    status = action
    detail = ""
    if action == "build":
        ok, output = _run_build(lang)
        if ok:
            status = "built"
        else:
            status = "build-failed"
            detail = output

    built_now_or_before = artifact_exists(lang) or not has_build_step
    ready = run_ok and built_now_or_before and status not in (
        "blocked", "build-failed")

    return {
        "name": lang["name"],
        "build_tools": [tool_label(s) for s in lang["build_tools"]] or ["-"],
        "run_tools": [tool_label(s) for s in lang["run_tools"]] or ["-"],
        "build_missing": build_missing,
        "run_missing": run_missing,
        "status": status,
        "ready": ready,
        "detail": detail,
    }


def _summary_label(result):
    status = result["status"]
    if status == "built":
        return "BUILT"
    if status == "build-failed":
        return "BUILD FAILED"
    if status == "blocked":
        return "MISSING BUILD TOOLS (%s)" % ", ".join(result["build_missing"])
    if not result["ready"]:
        return "MISSING RUN TOOLS (%s)" % ", ".join(result["run_missing"])
    if status == "would-build":
        return "NEEDS BUILD"
    if status == "up-to-date":
        return "READY (already built)"
    return "READY"  # run-only


def print_summary(results):
    name_w = max(len(r["name"]) for r in results)
    build_w = max(len(", ".join(r["build_tools"])) for r in results)
    run_w = max(len(", ".join(r["run_tools"])) for r in results)
    header = "%-*s  %-*s  %-*s  %s" % (
        name_w, "language", build_w, "build tools", run_w, "run tools",
        "status")
    print(header)
    print("-" * len(header))
    for r in results:
        print("%-*s  %-*s  %-*s  %s" % (
            name_w, r["name"], build_w, ", ".join(r["build_tools"]),
            run_w, ", ".join(r["run_tools"]), _summary_label(r)))
    for r in results:
        if r["detail"]:
            print("\n--- %s build output ---\n%s" % (r["name"], r["detail"]))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check toolchains and compile the pi benchmark languages.")
    parser.add_argument("--check", action="store_true",
                        help="report only; never build")
    parser.add_argument("--force", action="store_true",
                        help="rebuild even if already compiled")
    parser.add_argument("--languages",
                        help="comma-separated subset, e.g. cpp,go")
    parser.add_argument("--strict", action="store_true",
                        help="exit non-zero unless every selected language is ready")
    args = parser.parse_args(argv)

    selected = [lang for lang in LANGUAGES
                if args.languages is None
                or lang["name"] in args.languages.split(",")]
    if not selected:
        print("no matching languages for --languages %s" % args.languages,
              file=sys.stderr)
        return 2

    results = []
    for lang in selected:
        print("checking %s..." % lang["name"], file=sys.stderr)
        results.append(prepare_language(lang, args.force, args.check))

    print()
    print_summary(results)

    failed = [r for r in results if r["status"] == "build-failed"]
    not_ready = [r for r in results if not r["ready"]]
    ready = [r for r in results if r["ready"]]

    print()
    print("%d ready, %d not ready, %d build failure(s)" % (
        len(ready), len(not_ready) - len(failed), len(failed)))
    if ready and not args.check:
        print("Next: python3 harness/run_benchmarks.py")

    if failed:
        return 1
    if args.strict and not_ready:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
