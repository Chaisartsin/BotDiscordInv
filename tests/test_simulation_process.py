"""Process-rubric simulation assessment contracts."""

from __future__ import annotations

import unittest

from bot.Invest_Logic import generate_scenario, simulate_outcome
from bot.Simulation_Learning import ai_unavailable_fallback
from bot.Simulation_Process import (
    RUBRIC_PARTS,
    defensible_actions_for_tone,
    reasoning_vs_events_without_hindsight,
    score_simulation_process,
)


class SimulationProcessRubricTests(unittest.TestCase):
    def test_rubric_has_six_parts_and_multiple_defensible_actions(self):
        self.assertEqual(len(RUBRIC_PARTS), 6)
        for tone in ("bullish", "bearish", "mixed"):
            actions = defensible_actions_for_tone(tone)
            self.assertGreaterEqual(len(actions), 2)
            self.assertIn("Hold", actions)
            self.assertIn("Buy", actions)

    def test_strong_process_beats_lucky_weak_process_regardless_of_pnl(self):
        strong_loss = score_simulation_process(
            choice="Hold",
            tone="mixed",
            money=10_000,
            requested_amount=1_500,
            position_limit=2_500,
            evidence="Company revenue was steady while competitor cut prices.",
            uncertainty="I might be wrong if orders recover; downside is limited by staying in cash.",
            risk_plan="Keep size at zero cash exposure this round.",
            reason="Evidence is mixed, so Stay in Cash until more information arrives.",
            news_shown=True,
            analysis_done=True,
            pnl=-400,
        )
        weak_profit = score_simulation_process(
            choice="Buy",
            tone="mixed",
            money=10_000,
            requested_amount=9_000,
            position_limit=3_500,
            evidence="",
            uncertainty="",
            risk_plan="",
            reason="buy",
            news_shown=False,
            analysis_done=False,
            pnl=900,
        )
        self.assertEqual(strong_loss["quality"], "strong")
        self.assertNotEqual(weak_profit["quality"], "strong")
        self.assertGreater(strong_loss["total"], weak_profit["total"])
        self.assertGreater(strong_loss["xp"], weak_profit["xp"])

    def test_identical_process_scores_match_with_opposite_pnl(self):
        common = dict(
            choice="Buy",
            tone="bullish",
            money=10_000,
            requested_amount=1_800,
            position_limit=2_500,
            evidence="Revenue rose and the report cited company-specific sales.",
            uncertainty="Still uncertain if competitors keep cutting prices.",
            risk_plan="Keep position size under 20% of simulated cash.",
            reason="Buy a modest size because evidence improved but uncertainty remains.",
            news_shown=True,
            analysis_done=False,
        )
        with_loss = score_simulation_process(**common, pnl=-250)
        with_gain = score_simulation_process(**common, pnl=250)
        self.assertEqual(with_loss["total"], with_gain["total"])
        self.assertEqual(with_loss["parts"], with_gain["parts"])
        self.assertTrue(with_loss["pnl_ignored"])

    def test_event_comparison_never_mentions_a_single_correct_action(self):
        text = reasoning_vs_events_without_hindsight(
            "I expected weakness",
            [{"day": 1, "label_english": "Pressure rose", "label": "กดดัน"}],
            "Hold",
            "english",
        )
        self.assertIn("learning only", text.lower())
        self.assertNotIn("correct action", text.lower())
        self.assertNotIn("Evidence-based action", text)

    def test_seeded_scenario_keeps_deterministic_path_without_correct_action_key(self):
        first = generate_scenario(
            None,
            "Example Company",
            "Technology",
            10_000,
            model_id="unavailable",
            language="english",
            scenario_seed=90210,
        )
        second = generate_scenario(
            None,
            "Example Company",
            "Technology",
            10_000,
            model_id="unavailable",
            language="english",
            scenario_seed=90210,
        )
        self.assertEqual(first.summary, second.summary)
        self.assertEqual(first.tone, second.tone)
        self.assertEqual(first.defensible_actions, second.defensible_actions)
        self.assertEqual(first.correct_action, "")
        self.assertGreaterEqual(len(first.defensible_actions), 2)
        money_a, pnl_a, size_a, meta_a = simulate_outcome(
            "Buy",
            first,
            10_000,
            requested_amount=1_000,
            simulation_seed=90210,
        )
        money_b, pnl_b, size_b, meta_b = simulate_outcome(
            "Buy",
            second,
            10_000,
            requested_amount=1_000,
            simulation_seed=90210,
        )
        self.assertEqual(pnl_a, pnl_b)
        self.assertEqual(meta_a["daily_returns"], meta_b["daily_returns"])
        self.assertEqual(money_a, money_b)
        self.assertEqual(size_a, size_b)

    def test_fallback_exposes_multiple_defensible_actions(self):
        fallback = ai_unavailable_fallback("Co", "Tech", "Software", "english")
        self.assertEqual(fallback["tone"], "mixed")
        self.assertIn("Buy", fallback["defensible_actions"])
        self.assertIn("Hold", fallback["defensible_actions"])
        self.assertNotIn("correct_action", fallback)


if __name__ == "__main__":
    unittest.main()
