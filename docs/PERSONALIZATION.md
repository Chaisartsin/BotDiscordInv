# Personalization Contract

Version: 0.39.1-beta
Release: Stabilized Adaptive Learning Views

## Purpose

Experience level and reading style change how educational material is presented.
They do not choose investments, prescribe a learning path, predict outcomes, or
grant or remove access. A user can change either setting at any time in `/settings`.

## Central policy

`bot/Personalization.py` is the single policy source. It normalizes legacy values,
provides bilingual mode labels and explanations, controls progressive disclosure,
and supplies presentation rules to Discord views and deterministic services.

| Mode | Presentation and practice behavior |
| --- | --- |
| Beginner | Shorter explanations, nearby definitions, core metrics, guided examples, easier scenarios, and an extra confirmation before complex simulated actions |
| Some experience | Normal terminology, fuller analysis, optional advanced context, and moderately harder applied scenarios |
| Experienced | Deep metrics, ambiguous scenarios, evidence/trade-off comparisons, stronger evaluation questions, and less instructional repetition |
| Simple reading | Shorter sentences, explained terms, and plain-language formulas |
| Standard reading | More detail, normal investing terminology, and fuller formula context |

Reading style combines with experience level. For example, Experienced + Simple
keeps harder evaluation while using shorter explanations and clearer definitions.

## Surfaces

The policy is applied to:

- tutorial pages and progress;
- lesson bodies, terminology, question selection, and assessment prompts;
- simulation difficulty, scenario explanations, confirmations, and result metrics;
- portfolio overview, attribution, risk, statements, time skips, and trade confirmations;
- sourced RAG answer structure and response length;
- profiles, learning dashboards, and leaderboard formulas;
- formula explanations for win rate, risk-adjusted return, and learning score.

Each affected screen shows its active view so preference changes are visible.
Beginner confirmations explain the pending simulated action and can be cancelled.
They do not prevent the learner from proceeding.

## Safety invariants

- `locks_features` is always false.
- `makes_recommendations` is always false.
- `short_selling_enabled` is always false.
- Every lesson remains directly selectable.
- Portfolio Sell remains limited to assets already owned.
- Scenario seeds remain reproducible for the same policy inputs.
- Changing modes preserves progress, balances, holdings, and assessment history.

## Owner-run validation

Run the matrix in `docs/RELEASE_CHECKLIST.md` and the pure policy contracts with:

```powershell
py -3.13 -m unittest tests.test_personalization
```

These checks are intentionally owner-run for this construction pass.
