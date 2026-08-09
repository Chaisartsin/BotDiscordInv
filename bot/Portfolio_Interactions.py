"""Portfolio interaction service used by Discord commands and journey tests."""

from __future__ import annotations

from dataclasses import dataclass

from .Paper_Portfolio import portfolio_snapshot
from .User_Data import (
    advance_portfolio_time,
    execute_portfolio_buy,
    execute_portfolio_sell,
    get_portfolio_state,
)


@dataclass(frozen=True)
class PortfolioInteractionService:
    store_path: str

    def state(self, user_id: int, username: str) -> dict:
        return get_portfolio_state(user_id, username, self.store_path)

    def snapshot(self, user_id: int, username: str) -> dict:
        state = self.state(user_id, username)
        return portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )

    def buy(
        self,
        user_id: int,
        username: str,
        symbol: str,
        amount: float,
        reason: str | None,
        risk_plan: str | None,
    ) -> dict:
        return execute_portfolio_buy(
            user_id,
            username,
            self.store_path,
            symbol,
            amount,
            reason,
            risk_plan,
        )

    def sell(
        self,
        user_id: int,
        username: str,
        symbol: str,
        amount: float | None,
        reason: str | None,
    ) -> dict:
        return execute_portfolio_sell(
            user_id,
            username,
            self.store_path,
            symbol,
            amount,
            reason,
        )

    def advance(self, user_id: int, username: str, market_days: int) -> dict:
        return advance_portfolio_time(
            user_id,
            username,
            self.store_path,
            market_days=market_days,
        )
