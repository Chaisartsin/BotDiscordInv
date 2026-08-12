"""Priority 25 release-baseline verifier regressions."""

from __future__ import annotations

import unittest
from pathlib import Path

from tools.verify_release_baseline import main as verify_main


class ReleaseBaselineTests(unittest.TestCase):
    def test_release_baseline_verifier_passes(self):
        self.assertEqual(verify_main(), 0)

    def test_ci_workflow_exists(self):
        path = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml"
        self.assertTrue(path.exists())
        text = path.read_text(encoding="utf-8")
        self.assertIn("unittest discover", text)
        self.assertIn("verify_release_baseline.py", text)


if __name__ == "__main__":
    unittest.main()
