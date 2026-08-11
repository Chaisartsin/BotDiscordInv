"""Priority 20 accessibility journey helpers and chart-alt markers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import discord

from bot.Accessibility import (
    CORE_PREFERENCE_KEYS,
    DISPLAY_PREFERENCE_KEYS,
    default_preferences,
    normalize_preferences,
)
from bot.Accessibility_Audit import audit_view, source_has_chart_text_alternative
from bot.Accessibility_Journey import (
    CHART_COLORS,
    chart_extended_alternative,
    chart_short_alternative,
    daily_path_table,
    direction_status,
    limit_embed_fields,
    page_indicator,
    prefers_compact,
    prefers_reduced_motion,
    simplify_explanation,
    status_word,
)
from bot import Main, User_Data


class AccessibilityJourneyTests(unittest.TestCase):
    def test_status_words_are_non_emoji(self):
        for kind in ("up", "down", "flat", "selected", "available"):
            for language in ("english", "thai"):
                word = status_word(kind, language)
                self.assertTrue(word)
                self.assertFalse(any(ord(ch) > 0x1F000 for ch in word))

    def test_direction_and_page_helpers(self):
        self.assertEqual(direction_status(1.2, "english"), "Up")
        self.assertEqual(direction_status(-0.8, "english"), "Down")
        self.assertEqual(direction_status(0.0, "english"), "Flat")
        self.assertIn("Page 2/5", page_indicator(2, 5, "english"))
        self.assertIn("หน้า 2/5", page_indicator(2, 5, "thai"))

    def test_chart_alternatives_and_table(self):
        short = chart_short_alternative(
            company="AquaWorks",
            trend="uptrend",
            language="english",
        )
        extended = chart_extended_alternative(
            company="AquaWorks",
            trend="uptrend",
            language="english",
            change_pct=0.02,
        )
        table = daily_path_table([0.01, -0.02, 0.0], "english")
        self.assertIn("Short chart alt", short)
        self.assertIn("solid line", extended)
        self.assertIn("Day | Return | Direction", table)
        self.assertTrue(source_has_chart_text_alternative(short))
        self.assertTrue(source_has_chart_text_alternative(extended))
        self.assertTrue(source_has_chart_text_alternative(table))

    def test_simplify_and_compact_prefs(self):
        simpler = simplify_explanation(
            "First sentence explains the move. Second sentence adds cost context. Third is extra.",
            "english",
        )
        self.assertTrue(simpler.startswith("Simpler explanation:"))
        self.assertIn("First sentence", simpler)
        prefs = normalize_preferences(
            {
                **default_preferences(),
                "display_density": "compact",
                "motion_mode": "reduced",
            }
        )
        self.assertTrue(prefers_compact(prefs))
        self.assertTrue(prefers_reduced_motion(prefs))
        self.assertEqual(set(CORE_PREFERENCE_KEYS) & set(DISPLAY_PREFERENCE_KEYS), set())

    def test_limit_embed_fields(self):
        embed = discord.Embed(title="t", description="d")
        for index in range(10):
            embed.add_field(name=f"n{index}", value=f"v{index}", inline=False)
        limited = limit_embed_fields(embed, 4)
        self.assertEqual(len(limited.fields), 4)
        self.assertIn("Compact view", limited.footer.text)

    def test_high_contrast_palette_keys(self):
        for key in ("close", "sma20", "sma50", "historical", "simulated", "watermark"):
            self.assertTrue(CHART_COLORS[key].startswith("#"))


class AccessibilityJourneyUITests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        self.original_store_path = Main.store_path
        User_Data.CSV_PATH = Path(self.temporary.name) / "users.csv"
        self.store_path = User_Data.load_or_create_store()
        Main.store_path = self.store_path
        self.guild_token = User_Data.set_active_guild_id(0)
        self.user_id = 82001
        self.username = "a11y-journey"
        User_Data.complete_onboarding(self.user_id, self.username, self.store_path)

    def tearDown(self):
        Main.store_path = self.original_store_path
        User_Data.CSV_PATH = self.original_csv_path
        User_Data.reset_active_guild_id(self.guild_token)
        self.temporary.cleanup()

    def test_settings_and_result_views_construct(self):
        preferences = {
            **default_preferences(),
            "experience_level": "beginner",
        }
        core = Main.AccessibilitySettingsView(
            self.user_id,
            self.username,
            preferences,
        )
        display = Main.AccessibilityDisplaySettingsView(
            self.user_id,
            self.username,
            preferences,
        )
        result = Main.SimulationResultSupportView(
            self.user_id,
            self.username,
            "english",
            "The five-day path rose then fell. Costs reduced the net result.",
            include_first_survey=True,
        )
        for view in (core, display, result):
            findings = audit_view(view)
            self.assertFalse(
                [item for item in findings if item.startswith("ERROR:")],
                findings,
            )

    def test_learning_path_and_market_include_status_words(self):
        progress = User_Data.get_learning_progress(
            self.user_id,
            self.username,
            self.store_path,
        )
        learning = Main.learning_path_embed(progress)
        self.assertIn("Page ", learning.footer.text)
        quotes = [
            {
                "symbol": "SIMVALUE",
                "name": "Sim Value",
                "price": 100.0,
                "change_pct": 1.25,
                "dividend_yield": 0.0,
                "date": "2026-08-11",
                "market_condition": {
                    "english": "Calm",
                    "thai": "สงบ",
                    "explanation": "quiet",
                    "explanation_thai": "เงียบ",
                },
                "localized": {
                    "english": {
                        "name": "Sim Value",
                        "asset_class": "Equity",
                        "sector": "Tech",
                        "description": "A fictional listing.",
                    }
                },
            }
        ]
        with mock.patch.object(
            Main,
            "benchmark_quote",
            return_value={"value": 100.0},
        ):
            market = Main.market_overview_embed(quotes, language="english")
        self.assertIn("**Up**", market.description)

    def test_open_embed_has_short_and_extended_chart_alts(self):
        scenario = Main.Scenario(
            name="AquaWorks",
            sector="Utilities",
            difficulty=2,
            stars="★★☆☆☆",
            tone="mixed",
            summary="Fictional evidence for accessibility coverage.",
            correct_action="Hold",
            scenario_seed=901,
            market_condition=next(iter(Main.MARKET_CONDITIONS)),
        )
        view = Main.InvestView(
            None,
            "offline",
            self.user_id,
            self.username,
            10_000,
            scenario,
            self.store_path,
            1_000,
            "uptrend",
            None,
            str(Path(self.temporary.name) / "graph.png"),
            str(Path(self.temporary.name) / "graph.csv"),
            text_only=True,
            language="english",
        )
        embed = view.build_open_embed()
        names = [field.name for field in embed.fields]
        self.assertIn("Short chart alt", names)
        self.assertIn("Chart in text", names)
        blob = " ".join(field.value for field in embed.fields)
        self.assertTrue(source_has_chart_text_alternative(blob))
        self.assertIn("/simulate", embed.footer.text)


if __name__ == "__main__":
    unittest.main()
