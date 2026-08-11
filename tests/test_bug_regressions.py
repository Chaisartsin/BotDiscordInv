"""Regression contracts for defects found during the full stabilization pass."""

from __future__ import annotations

import json
import tempfile
import unittest
import datetime
from pathlib import Path

from bot import Main, User_Data
from bot.Accessibility_Audit import audit_embed
from bot.Daily_News import (
    BANGKOK_TIMEZONE,
    _parse_news_payload,
    _today_key,
    load_today_news,
    seconds_until_next_refresh,
)
from bot.Invest_Logic import Scenario, compute_trade_size, generate_news, simulate_outcome
from bot.Main import _analysis_fee, _fit_embed_total, _fit_lines, safe_followup
from bot.Paper_Portfolio import PortfolioError
from bot.Portfolio_Interactions import PortfolioInteractionService
from bot.RAG_Evaluation import RETRIEVAL_PARITY_CASES, evaluate_retrieval_language
from bot.Simulation_Interactions import SimulationInteractionService


class _Message:
    def __init__(self, content: str):
        self.content = content


class _Choice:
    def __init__(self, content: str):
        self.message = _Message(content)


class _Response:
    def __init__(self, content: str):
        self.choices = [_Choice(content)]


class _Completions:
    def __init__(self, content: str):
        self.content = content

    def create(self, **_kwargs):
        return _Response(self.content)


class _Chat:
    def __init__(self, content: str):
        self.completions = _Completions(content)


class _AI:
    def __init__(self, content: str):
        self.chat = _Chat(content)


def _scenario(seed: int | None = None) -> Scenario:
    return Scenario(
        name="Example Company",
        sector="Technology",
        difficulty=3,
        stars="★★★☆☆",
        tone="mixed",
        summary="Mixed evidence.",
        correct_action="Hold",
        scenario_seed=seed,
    )


class StabilizationRegressionTests(unittest.TestCase):
    def test_simulation_position_never_uses_negative_or_unavailable_cash(self):
        self.assertEqual(compute_trade_size(1_000_000, -500, 5), 0)
        self.assertEqual(compute_trade_size(1_000_000, 0, 5), 0)
        for cash in (1, 50, 100, 10_000):
            size = compute_trade_size(1_000_000, cash, 5)
            self.assertGreaterEqual(size, 1)
            self.assertLessEqual(size, cash)

    def test_simulation_rejects_invalid_or_unfunded_buy_exposure(self):
        with self.assertRaises(ValueError):
            simulate_outcome("Buy", _scenario(), 100, requested_amount=0)
        with self.assertRaises(ValueError):
            simulate_outcome("Buy", _scenario(), 100, requested_amount=101)

    def test_paid_analysis_fee_never_deepens_a_zero_or_negative_balance(self):
        for cash in (0, -1_000, 1, 20, 10_000):
            self.assertEqual(_analysis_fee(5, cash), 0)

    def test_malformed_generated_news_uses_a_bounded_local_fallback(self):
        result = generate_news(
            _AI('{"items": "not-a-list", "brief": []}'),
            _scenario(),
            model_id="test-model",
            language="english",
        )
        self.assertEqual(result["generation_status"], "service_unavailable")
        self.assertEqual(len(result["items"]), 1)
        self.assertLessEqual(len(result["items"][0]["headline"]), 180)
        self.assertLessEqual(len(result["items"][0]["blurb"]), 500)

    def test_daily_news_cache_respects_the_requested_data_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            news_dir = root / "news"
            news_dir.mkdir()
            expected = [{"headline": "Local exercise", "blurb": "Local cache"}]
            (news_dir / f"{_today_key()}.json").write_text(
                json.dumps(expected),
                encoding="utf-8",
            )
            loaded = load_today_news(root)
            self.assertEqual(loaded[0]["headline"], "Local exercise")

    def test_daily_news_parser_preserves_apostrophes_and_accepts_code_fences(self):
        payload = _parse_news_payload(
            '```json\n[{"headline":"Company isn\'t merging","blurb":"Practice"}]\n```'
        )
        self.assertEqual(payload[0]["headline"], "Company isn't merging")
        legacy = _parse_news_payload("[{'headline': 'Practice', 'blurb': 'Mixed'}]")
        self.assertEqual(legacy[0]["headline"], "Practice")

    def test_daily_refresh_schedule_uses_bangkok_time_and_rounds_up(self):
        before_refresh = datetime.datetime(
            2026, 8, 9, 7, 59, 59, 500_000, tzinfo=BANGKOK_TIMEZONE
        )
        self.assertEqual(seconds_until_next_refresh(8, 0, before_refresh), 1)
        at_refresh = before_refresh.replace(hour=8, minute=0, second=0, microsecond=0)
        self.assertEqual(seconds_until_next_refresh(8, 0, at_refresh), 24 * 60 * 60)

    def test_generated_news_rows_fit_discord_without_cutting_the_notice(self):
        lines = [f"Item {index}: " + "x" * 700 for index in range(10)]
        rendered = _fit_lines(lines, 3_800, omitted_template="… {count} more")
        self.assertLessEqual(len(rendered), 3_800)
        self.assertIn("more", rendered)

    def test_set_order_type_source_counts_as_relevant_order_retrieval(self):
        def retrieve(_query, k=6):
            return [{"id": "SET005", "category": "thai_set", "score": 0.9}][:k]

        order_case = next(
            case
            for case in RETRIEVAL_PARITY_CASES
            if case["category"] == "orders_costs"
        )
        report = evaluate_retrieval_language(retrieve, "english", (order_case,))
        self.assertEqual(report["passed"], 1)


class _FakeResponse:
    def __init__(self):
        self.kwargs = None

    def is_done(self):
        return False

    async def send_message(self, **kwargs):
        self.kwargs = kwargs


class _FakeInteraction:
    def __init__(self):
        self.response = _FakeResponse()


class DiscordBoundaryRegressionTests(unittest.IsolatedAsyncioTestCase):
    async def test_safe_followup_omits_an_absent_view_for_discord_py_27(self):
        interaction = _FakeInteraction()
        result = await safe_followup(
            interaction,
            content="No controls needed",
            view=None,
            ephemeral=True,
        )
        self.assertIsNone(result)
        self.assertNotIn("view", interaction.response.kwargs)


class StateBoundaryRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary.name) / "users.csv"
        self.store_path = User_Data.load_or_create_store()
        self.user_id = 88001
        self.username = "state-boundary"

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        self.temporary.cleanup()

    def test_portfolio_mutations_reject_incomplete_tutorial(self):
        portfolio = PortfolioInteractionService(self.store_path)
        with self.assertRaises(PortfolioError):
            portfolio.buy(
                self.user_id,
                self.username,
                "SIMVALUE",
                100,
                "Practice",
                "Keep the position small",
            )
        with self.assertRaises(PortfolioError):
            portfolio.advance(self.user_id, self.username, 1)

    def test_concurrent_simulation_sessions_apply_to_current_cash(self):
        User_Data.complete_onboarding(
            self.user_id, self.username, self.store_path
        )
        simulation = SimulationInteractionService(self.store_path)
        first = simulation.complete_choice(
            user_id=self.user_id,
            username=self.username,
            choice="Buy",
            scenario=_scenario(20260811),
            money=10_000,
            requested_amount=1_000,
            lesson_goal=45,
        )
        second = simulation.complete_choice(
            user_id=self.user_id,
            username=self.username,
            choice="Buy",
            scenario=_scenario(20260811),
            money=10_000,
            requested_amount=1_000,
            lesson_goal=45,
        )
        self.assertEqual(
            second["money"],
            10_000 + first["pnl"] + second["pnl"],
        )
        stats = User_Data.get_user_stats(
            self.user_id, self.username, self.store_path
        )
        self.assertEqual(stats["rounds"], 2)

    def test_simulation_result_rechecks_tutorial_at_commit_time(self):
        simulation = SimulationInteractionService(self.store_path)
        with self.assertRaises(ValueError):
            simulation.complete_choice(
                user_id=self.user_id,
                username=self.username,
                choice="Hold",
                scenario=_scenario(20260811),
                money=10_000,
                requested_amount=1_000,
                lesson_goal=45,
            )


class _TimeSkipResponse:
    async def defer(self, **_kwargs):
        return None


class _TimeSkipInteraction:
    def __init__(self):
        self.response = _TimeSkipResponse()
        self.edited = None

    async def edit_original_response(self, **kwargs):
        self.edited = kwargs
        return None


class RuntimeUIRegressionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        self.original_store_path = Main.store_path
        self.original_portfolio_service = Main.PORTFOLIO_INTERACTIONS
        self.guild_token = User_Data.set_active_guild_id(0)
        User_Data.CSV_PATH = Path(self.temporary.name) / "users.csv"
        self.store_path = User_Data.load_or_create_store()
        Main.store_path = self.store_path
        Main.PORTFOLIO_INTERACTIONS = PortfolioInteractionService(self.store_path)
        self.user_id = 90210
        self.username = "time-skip"
        User_Data.complete_onboarding(
            self.user_id,
            self.username,
            self.store_path,
        )

    def tearDown(self):
        Main.PORTFOLIO_INTERACTIONS = self.original_portfolio_service
        Main.store_path = self.original_store_path
        User_Data.CSV_PATH = self.original_csv_path
        User_Data.reset_active_guild_id(self.guild_token)
        self.temporary.cleanup()

    async def test_portfolio_time_skip_renders_a_result_embed(self):
        """Every time-skip button crashed with NameError before this fix."""
        view = Main.PortfolioTimeSkipView(self.user_id, self.username)
        interaction = _TimeSkipInteraction()
        await view._advance(interaction, 1, "1 day")
        self.assertIsNotNone(interaction.edited)
        embed = interaction.edited["embed"]
        errors = [
            finding
            for finding in audit_embed(embed, mobile_targets=False)
            if finding.startswith("ERROR")
        ]
        self.assertEqual(errors, [])

    def test_fit_embed_total_keeps_embeds_under_the_discord_total(self):
        embed = Main.Embed(title="T" * 200, description="d" * 4000)
        for index in range(10):
            embed.add_field(name=f"Field {index}", value="v" * 400, inline=False)
        embed.set_footer(text="f" * 300)
        bounded = _fit_embed_total(embed)
        total = (
            len(bounded.title or "")
            + len(bounded.description or "")
            + len(bounded.footer.text or "")
            + sum(
                len(str(field.name)) + len(str(field.value))
                for field in bounded.fields
            )
        )
        self.assertLessEqual(total, 6_000)


if __name__ == "__main__":
    unittest.main()
