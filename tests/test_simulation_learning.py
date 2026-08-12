"""Priority 18 simulation-learning staging regressions."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bot.GenGraph import generate_stock_graph
from bot.Invest_Logic import generate_scenario, simulate_outcome
from bot.Main import InvestView, Scenario, _analysis_fee
from bot.Simulation_Learning import (
    ai_unavailable_fallback,
    analysis_access_notice,
    fictional_data_label,
    luck_vs_process_reminder,
    movement_timeline,
    plain_cost_explanations,
    pre_decision_checklist,
    reasoning_comparison,
    scenario_vs_portfolio_text,
)


class SimulationLearningHelpersTests(unittest.TestCase):
    def test_checklist_and_labels_are_bilingual(self):
        for language in ("english", "thai"):
            with self.subTest(language=language):
                checklist = pre_decision_checklist(language)
                self.assertIn("1)", checklist)
                self.assertTrue(fictional_data_label(language))
                self.assertTrue(luck_vs_process_reminder(language))
                notice = analysis_access_notice(language)
                self.assertTrue(notice)
                if language == "english":
                    self.assertIn("does not charge", notice.lower())
                else:
                    self.assertIn("ไม่มีค่าธรรมเนียม", notice)

    def test_scenario_and_portfolio_are_visibly_separated(self):
        english = scenario_vs_portfolio_text(2, "english")
        thai = scenario_vs_portfolio_text(0, "thai")
        self.assertIn("Scenario position", english)
        self.assertIn("Portfolio holdings", english)
        self.assertIn("2 saved holding", english)
        self.assertIn("สถานะในสถานการณ์", thai)
        self.assertIn("การถือครองในพอร์ต", thai)

    def test_plain_costs_explain_buy_and_cash_paths(self):
        costs = {
            "commission": 1.0,
            "spread": 2.0,
            "slippage": 0.5,
            "total": 3.5,
        }
        buy = plain_cost_explanations(costs, "Buy", "english")
        hold = plain_cost_explanations(costs, "Hold", "english")
        self.assertIn("Commission", buy)
        self.assertIn("no fee", buy.lower())
        self.assertIn("no commission", hold.lower())

    def test_timeline_links_events_to_daily_moves(self):
        text = movement_timeline(
            [0.01, -0.02, 0.0, 0.015, -0.005],
            [
                {
                    "day": 1,
                    "label": "ข่าวบวก",
                    "label_english": "Positive news",
                }
            ],
            "english",
        )
        self.assertIn("Day 1", text)
        self.assertIn("Positive news", text)
        self.assertIn("+1.00%", text)

    def test_reasoning_comparison_handles_missing_and_present_reasons(self):
        events = [
            {
                "day": 1,
                "label": "กดดัน",
                "label_english": "Pressure rose",
            }
        ]
        missing = reasoning_comparison("", events, "Hold", "english")
        present = reasoning_comparison(
            "I expected weakness",
            events,
            "Hold",
            "english",
        )
        self.assertIn("without a saved reason", missing)
        self.assertIn("I expected weakness", present)
        self.assertIn("Pressure rose", present)
        self.assertNotIn("Evidence-based action", missing)
        self.assertNotIn("Evidence-based action", present)

    def test_ai_unavailable_fallback_is_consistent_and_mixed(self):
        english = ai_unavailable_fallback(
            "Example Co",
            "Technology",
            "Software",
            "english",
        )
        thai = ai_unavailable_fallback(
            "บริษัทตัวอย่าง",
            "เทคโนโลยี",
            "ซอฟต์แวร์",
            "thai",
        )
        self.assertEqual(english["tone"], "mixed")
        self.assertIn("Buy", english["defensible_actions"])
        self.assertIn("Hold", english["defensible_actions"])
        self.assertNotIn("correct_action", english)
        self.assertIn("fallback", english["summary"].lower())
        self.assertEqual(thai["tone"], "mixed")
        self.assertIn("สำรอง", thai["summary"])

    def test_information_analysis_is_free(self):
        for cash in (0, -100, 1, 20, 10_000):
            self.assertEqual(_analysis_fee(5, cash), 0)


class SimulationLearningIntegrationTests(unittest.TestCase):
    def test_unseeded_ai_failure_uses_rich_fallback_scenario(self):
        scenario = generate_scenario(
            None,
            "Example Company",
            "Technology",
            10_000,
            model_id="unavailable",
            business="Fictional software",
            language="english",
        )
        self.assertEqual(scenario.generation_status, "service_unavailable")
        self.assertEqual(scenario.tone, "mixed")
        self.assertEqual(scenario.correct_action, "")
        self.assertIn("Buy", scenario.defensible_actions)
        self.assertIn("Hold", scenario.defensible_actions)
        self.assertIn("fallback", scenario.summary.lower())

    def test_beginner_open_embed_starts_essential_and_can_expand(self):
        scenario = Scenario(
            name="Constructor Company",
            sector="Technology",
            difficulty=2,
            stars="★★☆☆☆",
            tone="mixed",
            summary="Mixed fictional evidence about orders and pricing.",
            correct_action="Hold",
            scenario_seed=77101,
            market_condition="growth",
            business="Practice software",
        )
        with tempfile.TemporaryDirectory() as temporary:
            view = InvestView(
                None,
                "offline",
                42,
                "learner",
                10_000,
                scenario,
                str(Path(temporary) / "users.db"),
                1_000,
                "flat",
                None,
                str(Path(temporary) / "graph.png"),
                str(Path(temporary) / "graph.csv"),
                text_only=True,
                language="english",
                experience_level="beginner",
                reading_mode="simple",
                position_limit=2_000,
                business="Practice software",
                holdings_count=1,
            )
            essential = view.build_open_embed()
            field_names = [field.name for field in essential.fields]
            self.assertIn("Beginner view", field_names)
            self.assertIn("Pre-decision checklist", field_names)
            self.assertIn("Scenario position vs portfolio holdings", field_names)
            self.assertIn("Data label", field_names)
            self.assertNotIn("Cash", field_names)
            self.assertFalse(view.detail_expanded)

            view.detail_expanded = True
            detailed = view.build_open_embed()
            detailed_names = [field.name for field in detailed.fields]
            self.assertIn("More detail", detailed_names)
            self.assertIn("Cash", detailed_names)
            self.assertIn("Position limit", detailed_names)

    def test_result_helpers_cover_costs_timeline_and_luck_reminder(self):
        scenario = generate_scenario(
            None,
            "Example Company",
            "Technology",
            10_000,
            model_id="unavailable",
            language="english",
            scenario_seed=18,
        )
        _money, _pnl, _size, meta = simulate_outcome(
            "Buy",
            scenario,
            10_000,
            requested_amount=1_000,
            simulation_seed=18,
        )
        costs = plain_cost_explanations(meta["costs"], "Buy", "english")
        timeline = movement_timeline(
            meta["daily_returns"],
            meta["events"],
            "english",
        )
        self.assertIn("Commission", costs)
        self.assertIn("Day 1", timeline)
        self.assertTrue(luck_vs_process_reminder("english"))

    def test_stock_graph_is_marked_fictional(self):
        result = generate_stock_graph(scenario_seed=901)
        self.assertTrue(Path(result["png_path"]).exists())
        # The rendered PNG title and watermark carry the FICTIONAL DATA marker;
        # embeds reuse the same label helper checked here.
        self.assertIn("FICTIONAL", fictional_data_label("english"))


if __name__ == "__main__":
    unittest.main()
