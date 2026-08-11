# Simulation Learning Staging

Last updated: 2026-08-11  
Release: `0.40.0-beta` — Simplify Simulation Learning

## Goal

Make the five-day simulation clearer for beginners without removing advanced
detail for returning learners.

## Learner flow

1. `/simulate` opens a **Beginner view** for beginners with essential facts only.
2. **Show more detail** expands cash, position limit, period, seed, and personalization notes.
3. A **pre-decision checklist** asks for company facts, market condition, downside, and information needs.
4. **Write my reason** stores a short reason for later comparison.
5. **Need More Information** opens fictional news without ending the round.
6. Deeper news explanation is **free** — seeking evidence is encouraged.
7. Buy / Stay in Cash settle the round.
8. The result always includes:
   - a movement timeline
   - plain-language costs
   - scenario position vs portfolio holdings
   - reasoning vs later events
   - a luck-versus-reasoning reminder
   - a visible fictional-data label

## Separation rules

- Scenario Buy / Stay in Cash create temporary five-day exposure only.
- They never create or remove `/portfolio` holdings.
- Chart PNGs and scenario/result embeds carry a `FICTIONAL DATA` label.

## AI unavailable mode

When AI generation fails, learners receive one consistent mixed local fallback
scenario that still supports checklist practice and Buy / Stay in Cash decisions.

## Owner checks

1. Restart the bot on `0.40.0-beta`.
2. As a beginner, confirm essential facts first and expand detail.
3. Write a reason, request more information, open free deeper explanation.
4. Complete Buy and Stay in Cash rounds; confirm timeline, costs, and reasoning compare.
5. Confirm charts and embeds show fictional-data labeling.
6. Confirm English and Thai labels.
