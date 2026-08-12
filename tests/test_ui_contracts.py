"""Runtime Discord-limit contracts for personalized bilingual screens."""

from __future__ import annotations

import unittest

from bot.Accessibility import default_preferences
from bot.Accessibility_Audit import audit_embed, audit_view
from bot.Main import (
    AccessibilitySettingsView,
    accessibility_settings_embed,
    beta_feedback_report_embed,
    glossary_results_embed,
    lesson_embed,
    portfolio_attribution_embed,
    portfolio_overview_embed,
    portfolio_risk_embed,
    time_skip_result_embed,
    tutorial_embed,
)
from bot.Administrative_Controls import admin_health_embed
from bot.Learning_Content import GLOSSARY, GLOSSARY_ENGLISH
from bot.Paper_Portfolio import ASSETS, advance_portfolio_account, portfolio_snapshot
from bot.Personalization import personalization_policy
from bot.Portfolio_Risk import analyze_portfolio_risk


def _assert_embed_valid(test: unittest.TestCase, embed) -> None:
    errors = [
        finding
        for finding in audit_embed(embed, mobile_targets=False)
        if finding.startswith("ERROR")
    ]
    test.assertEqual(errors, [])


class PersonalizedUIContractTests(unittest.TestCase):
    def test_admin_health_explains_ai_attention_in_both_languages(self):
        snapshot = {
            "status": "attention",
            "checks": {"ai_client": "attention"},
            "configuration": {"status": "healthy", "errors": [], "warnings": []},
            "database": {"valid": True, "schema_version": 5, "user_count": 8},
            "expected_schema": 2,
            "commands": type(
                "CommandHealth",
                (),
                {"registered": ("help",), "undocumented": (), "unavailable": ()},
            )(),
            "rag": {"ready": True, "entries": 96},
            "backup": {"detail_key": "health_backup_age", "hours": 1.0},
            "permissions": {"allowlist_count": 2},
            "latency_ms": 25.0,
            "errors_24h": 0,
        }
        for language, expected in (
            ("english", "AI client: **attention**"),
            ("thai", "ไคลเอนต์ AI: **ควรตรวจสอบ**"),
        ):
            embed = admin_health_embed(snapshot, language)
            _assert_embed_valid(self, embed)
            self.assertIn(expected, "\n".join(field.value for field in embed.fields))

    def test_all_tutorial_and_lesson_modes_fit_discord(self):
        for language in ("english", "thai"):
            for experience in ("beginner", "familiar", "experienced"):
                for reading_mode in ("simple", "standard"):
                    progress = {
                        "language": language,
                        "experience_level": experience,
                        "reading_mode": reading_mode,
                        "assessment_states": {},
                        "completed_lessons": [],
                    }
                    for page in range(9):
                        _assert_embed_valid(
                            self,
                            tutorial_embed(page, experience, language, reading_mode),
                        )
                    for lesson_number in range(1, 46):
                        _assert_embed_valid(self, lesson_embed(lesson_number, progress))

    def test_settings_views_fit_component_and_embed_limits(self):
        for language in ("english", "thai"):
            for experience in ("beginner", "familiar", "experienced"):
                preferences = {
                    **default_preferences(),
                    "language": language,
                    "experience_level": experience,
                    "ranking_visibility": "shown",
                }
                embed = accessibility_settings_embed(preferences)
                view = AccessibilitySettingsView(1, "Tester", preferences)
                _assert_embed_valid(self, embed)
                errors = [
                    finding
                    for finding in audit_view(view, mobile_targets=False)
                    if finding.startswith("ERROR")
                ]
                self.assertEqual(errors, [])
                self.assertLessEqual(len(view.to_components()), 5)

    def test_dense_portfolio_screens_fit_discord_in_every_mode(self):
        holdings = {
            asset.symbol: {
                "quantity": 1.0,
                "cost_basis": asset.base_price,
                "price_basis": asset.base_price,
                "fee_basis": 0.0,
                "spread_basis": 0.0,
                "slippage_basis": 0.0,
            }
            for asset in ASSETS
        }
        previous = portfolio_snapshot(holdings, 10_000, "2026-07-01")
        advanced = advance_portfolio_account(holdings, 10_000, "2026-07-01", 63)
        current = portfolio_snapshot(
            advanced["holdings"],
            advanced["cash"],
            advanced["market_date"],
        )
        analysis = analyze_portfolio_risk(current)
        for language in ("english", "thai"):
            for experience in ("beginner", "familiar", "experienced"):
                policy = personalization_policy(experience, "standard")
                embeds = (
                    portfolio_overview_embed(current, "Tester", 12, 25.0, language, policy),
                    portfolio_attribution_embed(current, "Tester", language, policy),
                    portfolio_risk_embed(analysis, "Tester", current["date"], language, policy),
                    time_skip_result_embed(
                        previous,
                        current,
                        25.0,
                        "3 months",
                        advanced["market_days"],
                        advanced,
                        language,
                        policy,
                    ),
                )
                for embed in embeds:
                    _assert_embed_valid(self, embed)

    def test_full_glossaries_fit_discord(self):
        for language, entries in (
            ("english", GLOSSARY_ENGLISH),
            ("thai", GLOSSARY),
        ):
            embed = glossary_results_embed(list(entries.items()), language)
            _assert_embed_valid(self, embed)
            self.assertIn(str(len(entries)), embed.footer.text)
            if "…" in (embed.description or ""):
                self.assertNotIn("Found ", embed.footer.text)

    def test_maximum_beta_feedback_report_fits_aggregate_embed_limit(self):
        entries = [
            {
                "feedback_id": f"feedback-{index}",
                "ease_rating": 5,
                "area": "A" * 200,
                "username": "U" * 80,
                "details": "D" * 2_000,
                "timestamp": "2026-08-11T12:00:00+00:00",
            }
            for index in range(8)
        ]
        for language in ("english", "thai"):
            _assert_embed_valid(
                self,
                beta_feedback_report_embed(entries, language),
            )


if __name__ == "__main__":
    unittest.main()
