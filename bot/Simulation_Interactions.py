"""Simulation exercise setup and persisted completion orchestration."""

from __future__ import annotations

from dataclasses import dataclass

from .GenGraph import generate_stock_graph, trend_from_csv
from .Invest_Logic import compute_trade_size, generate_scenario, simulate_outcome
from .Market_Realism import stable_seed
from .Simulation_Process import score_simulation_process
from .User_Data import (
    apply_simulation_result,
    get_user_money,
    record_learning_activity,
)


@dataclass(frozen=True)
class PreparedSimulation:
    seed: int | None
    graph: dict
    trend: str
    scenario: object
    position_limit: int
    requested_amount: int
    clamped: bool


@dataclass(frozen=True)
class SimulationInteractionService:
    store_path: str

    def prepare(
        self,
        *,
        ai_client,
        model_id: str,
        money: int,
        rounds: int,
        requested_amount: int,
        language: str,
        scenario_seed: int | str | None,
        experience_level: str = "beginner",
    ) -> PreparedSimulation:
        normalized_seed = stable_seed(scenario_seed)
        graph = generate_stock_graph(scenario_seed=normalized_seed)
        scenario = generate_scenario(
            ai_client,
            graph["company"],
            graph["sector"],
            money,
            rounds,
            model_id=model_id,
            business=graph["business"],
            language=language,
            scenario_seed=normalized_seed,
            experience_level=experience_level,
        )
        cap = compute_trade_size(10**9, money, scenario.difficulty)
        requested = int(requested_amount)
        if requested <= 0:
            raise ValueError("requested_amount must be positive")
        if cap <= 0:
            raise ValueError("positive simulated cash is required")
        amount = min(requested, cap)
        return PreparedSimulation(
            seed=normalized_seed,
            graph=graph,
            trend=trend_from_csv(graph["csv_path"]),
            scenario=scenario,
            position_limit=cap,
            requested_amount=amount,
            clamped=amount != requested,
        )

    def complete_choice(
        self,
        *,
        user_id: int,
        username: str,
        choice: str,
        scenario,
        money: int,
        requested_amount: int,
        lesson_goal: int,
        reason: str = "",
        evidence: str = "",
        uncertainty: str = "",
        risk_plan: str = "",
        news_shown: bool = False,
        analysis_done: bool = False,
        position_limit: int | None = None,
    ) -> dict:
        current_money = get_user_money(user_id, username, self.store_path)
        process = score_simulation_process(
            choice=choice,
            tone=getattr(scenario, "tone", "mixed"),
            money=current_money,
            requested_amount=requested_amount,
            position_limit=int(
                position_limit
                if position_limit is not None
                else getattr(scenario, "position_limit", requested_amount)
            ),
            reason=reason,
            evidence=evidence,
            uncertainty=uncertainty,
            risk_plan=risk_plan,
            news_shown=news_shown,
            analysis_done=analysis_done,
            summary=getattr(scenario, "summary", ""),
            defensible_actions=getattr(scenario, "defensible_actions", None),
            pnl=None,
        )
        _calculated_money, pnl, size, meta = simulate_outcome(
            choice,
            scenario,
            current_money,
            requested_amount=requested_amount,
        )
        # Re-score with identical inputs after the path is known to prove pnl is ignored.
        process_after = score_simulation_process(
            choice=choice,
            tone=getattr(scenario, "tone", "mixed"),
            money=current_money,
            requested_amount=requested_amount,
            position_limit=int(
                position_limit
                if position_limit is not None
                else requested_amount
            ),
            reason=reason,
            evidence=evidence,
            uncertainty=uncertainty,
            risk_plan=risk_plan,
            news_shown=news_shown,
            analysis_done=analysis_done,
            summary=getattr(scenario, "summary", ""),
            defensible_actions=getattr(scenario, "defensible_actions", None),
            pnl=pnl,
        )
        if process_after["total"] != process["total"]:
            process = process_after
        applied = apply_simulation_result(
            user_id,
            username,
            self.store_path,
            pnl,
            required_cash=(size if str(choice).strip().upper() == "BUY" else 0),
            process_xp=int(process["xp"]),
        )
        try:
            mission_update = record_learning_activity(
                user_id,
                username,
                self.store_path,
                "simulation",
                lesson_goal=lesson_goal,
            )
        except Exception:
            mission_update = None
        return {
            "money": applied["money"],
            "pnl": pnl,
            "size": size,
            "meta": meta,
            "new_badges": applied["new_badges"],
            "mission_update": mission_update,
            "process": process,
            "process_xp": int(applied.get("process_xp", 0)),
        }
