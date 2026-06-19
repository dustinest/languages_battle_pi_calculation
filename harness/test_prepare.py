"""Unit tests for prepare.py's pure decision logic."""
from prepare import decide_action


def test_interpreted_language_is_run_only():
    # No build step: nothing to compile regardless of other flags.
    assert decide_action(has_build_step=False, build_tools_ok=True,
                         artifact_present=False, force=False,
                         check_only=False) == "run-only"


def test_compiled_without_build_tools_is_blocked():
    assert decide_action(has_build_step=True, build_tools_ok=False,
                         artifact_present=False, force=False,
                         check_only=False) == "blocked"


def test_compiled_missing_artifact_triggers_build():
    assert decide_action(has_build_step=True, build_tools_ok=True,
                         artifact_present=False, force=False,
                         check_only=False) == "build"


def test_compiled_with_artifact_is_up_to_date():
    assert decide_action(has_build_step=True, build_tools_ok=True,
                         artifact_present=True, force=False,
                         check_only=False) == "up-to-date"


def test_force_rebuilds_even_with_artifact():
    assert decide_action(has_build_step=True, build_tools_ok=True,
                         artifact_present=True, force=True,
                         check_only=False) == "build"


def test_check_only_reports_would_build_instead_of_building():
    assert decide_action(has_build_step=True, build_tools_ok=True,
                         artifact_present=False, force=False,
                         check_only=True) == "would-build"


def test_check_only_still_up_to_date_when_artifact_present():
    assert decide_action(has_build_step=True, build_tools_ok=True,
                         artifact_present=True, force=False,
                         check_only=True) == "up-to-date"
