#!/usr/bin/env python3
"""Priority 34 automated preflight for public-launch validation.

Runs construction contracts that must be green before independent human sessions.
Does not contact Discord or the AI provider, and does not mark the 90% human bar.
"""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

PREFLIGHT_TESTS = (
    "tests.test_release_stability",
    "tests.test_scale_reliability",
    "tests.test_community_safety",
    "tests.test_global_identity",
    "tests.test_privacy_communication",
    "tests.test_data_recovery",
    "tests.test_accessibility_journey",
    "tests.test_learning_home",
    "tests.test_user_journeys",
    "tests.test_bilingual_rag",
    "tests.test_personalization",
    "tests.test_public_launch_validation",
)

MANUAL_ROWS = (
    "English beginner core journey (≥90%)",
    "Thai beginner core journey (≥90%)",
    "Experienced learner personalization matrix",
    "Android Discord client",
    "iOS Discord client",
    "TalkBack session (if available)",
    "VoiceOver session (if available)",
    "Live AI-outage drill on disposable config",
    "Live expired-control recovery in Discord",
    "Live multi-user concurrency smoke",
    "Live database restore drill",
    "Live export / leave-server / delete",
    "Live cross-server account behavior",
)


def _run(command: list[str], *, label: str) -> int:
    print(f"\n==> {label}")
    print(" ".join(command))
    completed = subprocess.run(command, cwd=PROJECT_ROOT)
    return int(completed.returncode)


def _run_unittest_modules(modules: tuple[str, ...]) -> int:
    print("\n==> Targeted Priority 34 unit tests")
    suite = unittest.defaultTestLoader.loadTestsFromNames(list(modules))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if result.wasSuccessful() else 1


def main() -> int:
    failures = 0
    print("Priority 34 public-launch preflight")
    print(f"project_root={PROJECT_ROOT}")

    failures += _run(
        [sys.executable, str(PROJECT_ROOT / "tools" / "verify_release_baseline.py")],
        label="Release baseline",
    )
    failures += _run(
        [sys.executable, "-m", "compileall", "-q", "bot", "tests", "tools"],
        label="Bytecode compile",
    )
    failures += _run_unittest_modules(PREFLIGHT_TESTS)
    failures += _run(
        [sys.executable, str(PROJECT_ROOT / "tools" / "run_accessibility_audit.py")],
        label="Accessibility audit",
    )
    failures += _run(
        [sys.executable, str(PROJECT_ROOT / "tools" / "report_localization.py")],
        label="Localization report",
    )

    print("\nManual validation still required (see docs/PUBLIC_LAUNCH_VALIDATION.md):")
    for row in MANUAL_ROWS:
        print(f"  - {row}")
    print("\nRecord outcomes in docs/validation/PRIORITY_34_RESULTS.md")

    if failures:
        print(f"\nPREFLIGHT FAILED ({failures} step error(s))")
        return 1
    print("\nPREFLIGHT PASSED — human cohorts and owner Discord drills remain")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
