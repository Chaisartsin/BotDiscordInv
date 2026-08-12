"""Priority 34 public-launch validation contracts."""

from __future__ import annotations

import unittest
from pathlib import Path

from bot.Localization import tr
from bot.Main import append_recovery_footer
from discord import Embed


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class PublicLaunchValidationTests(unittest.TestCase):
    def test_priority34_docs_and_results_template_exist(self):
        self.assertTrue((PROJECT_ROOT / "docs" / "PUBLIC_LAUNCH_VALIDATION.md").is_file())
        self.assertTrue(
            (PROJECT_ROOT / "docs" / "validation" / "PRIORITY_34_RESULTS.md").is_file()
        )
        self.assertTrue((PROJECT_ROOT / "tools" / "run_priority34_preflight.py").is_file())
        text = (PROJECT_ROOT / "docs" / "PUBLIC_LAUNCH_VALIDATION.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("90%", text)
        self.assertIn("TalkBack", text)
        self.assertIn("VoiceOver", text)
        self.assertIn("English", text)
        self.assertIn("Thai", text)

    def test_expired_control_recovery_is_bilingual_and_names_command(self):
        for language in ("english", "thai"):
            message = tr("controls_expired", language, command="learn")
            self.assertIn("learn", message.lower())
            embed = Embed(title="probe", description="body")
            append_recovery_footer(embed, language, "settings")
            footer = str(getattr(embed.footer, "text", "") or "")
            self.assertIn("settings", footer.lower())

    def test_beginner_validation_links_public_launch_standard(self):
        beginner = (PROJECT_ROOT / "docs" / "BEGINNER_VALIDATION.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("PUBLIC_LAUNCH_VALIDATION.md", beginner)
        self.assertIn("90%", beginner)


if __name__ == "__main__":
    unittest.main()
