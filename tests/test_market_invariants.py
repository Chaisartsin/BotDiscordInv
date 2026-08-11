"""Accounting and reproducibility invariants for the simulated market."""

from __future__ import annotations

import math
import unittest

from bot.Invest_Logic import generate_scenario, simulate_outcome
from bot.Paper_Portfolio import (
    ASSETS,
    advance_portfolio_account,
    buy_asset,
    portfolio_snapshot,
    sell_asset,
)


class MarketInvariantTests(unittest.TestCase):
    def test_seeded_scenario_and_result_are_reproducible(self):
        arguments = dict(
            ai=None,
            company="Reproducible Company",
            sector="Technology",
            bankroll=10_000,
            rounds=3,
            model_id="offline",
            language="english",
            scenario_seed="classroom-42",
        )
        first = generate_scenario(**arguments)
        second = generate_scenario(**arguments)
        self.assertEqual(first, second)
        self.assertEqual(
            simulate_outcome("Buy", first, 10_000, requested_amount=1_000),
            simulate_outcome("Buy", second, 10_000, requested_amount=1_000),
        )

    def test_buying_every_asset_keeps_accounting_finite_and_allocations_tied(self):
        holdings = {}
        cash = 30_000
        for asset in ASSETS:
            holdings, cash, receipt = buy_asset(
                holdings, cash, asset.symbol, 1_000, "2026-08-03"
            )
            self.assertEqual(receipt["new_cash"], cash)
            self.assertGreater(receipt["quantity"], 0)

        snapshot = portfolio_snapshot(holdings, cash, "2026-08-03")
        numeric_values = (
            snapshot["cash"],
            snapshot["market_value"],
            snapshot["net_worth"],
            snapshot["unrealized_pnl"],
            snapshot["pnl_attribution"]["reconciliation_difference"],
        )
        self.assertTrue(all(math.isfinite(value) for value in numeric_values))
        self.assertGreaterEqual(snapshot["cash"], 0)
        self.assertAlmostEqual(
            snapshot["net_worth"],
            snapshot["cash"] + snapshot["market_value"],
            places=7,
        )
        self.assertAlmostEqual(
            sum(row["invested_pct"] for row in snapshot["sector_allocation"]),
            100.0,
            places=7,
        )
        self.assertAlmostEqual(
            snapshot["pnl_attribution"]["reconciliation_difference"],
            0.0,
            places=7,
        )

    def test_partial_then_full_sale_never_creates_negative_units_or_cash(self):
        holdings, cash, _receipt = buy_asset(
            {}, 10_000, "SIMVALUE", 2_000, "2026-08-03"
        )
        holdings, cash, partial = sell_asset(
            holdings, cash, "SIMVALUE", 500, "2026-08-04"
        )
        self.assertGreater(partial["remaining_quantity"], 0)
        self.assertGreaterEqual(cash, 0)
        holdings, cash, final = sell_asset(
            holdings, cash, "SIMVALUE", None, "2026-08-04"
        )
        self.assertEqual(final["remaining_quantity"], 0)
        self.assertNotIn("SIMVALUE", holdings)
        self.assertGreaterEqual(cash, 0)

    def test_split_event_preserves_reference_value(self):
        holdings, cash, _receipt = buy_asset(
            {}, 10_000, "SIMGREEN", 1_000, "2026-09-09"
        )
        result = advance_portfolio_account(
            holdings, cash, "2026-09-09", market_days=1
        )
        self.assertEqual(len(result["split_events"]), 1)
        event = result["split_events"][0]
        self.assertEqual(event["symbol"], "SIMGREEN")
        self.assertAlmostEqual(event["value_before"], event["value_after"], places=7)
        self.assertAlmostEqual(
            result["holdings"]["SIMGREEN"]["quantity"],
            holdings["SIMGREEN"]["quantity"] * event["ratio"],
            places=7,
        )

    def test_cash_interest_credit_matches_the_returned_integer_cash(self):
        result = advance_portfolio_account({}, 10_000, "2026-08-03", 252)
        self.assertEqual(result["dividend_credit"], 0)
        self.assertEqual(result["cash"], 10_000 + result["interest_credit"])
        self.assertGreaterEqual(result["interest_credit"], 0)


if __name__ == "__main__":
    unittest.main()
