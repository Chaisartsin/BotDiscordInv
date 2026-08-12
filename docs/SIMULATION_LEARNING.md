# Simulation Learning Staging

Last updated: 2026-08-12  
Release: process-rubric simulation assessment

## Goal

Train decision process, not prediction luck. A strong process can score well after a
loss, and a weak process cannot score well merely because the round made money.

## Learner flow

1. `/simulate` opens a **Beginner view** for beginners with essential facts only.
2. **Show more detail** expands cash, position limit, period, seed, and personalization notes.
3. A **pre-decision checklist** asks for company facts, market condition, downside, and information needs.
4. **Write my reason** stores a structured note: evidence, uncertainty, position/risk plan, and overall reason.
5. **Need More Information** opens fictional news without ending the round.
6. Deeper news explanation is **free** — seeking evidence is encouraged.
7. Buy / Stay in Cash settle the round. Multiple actions can be defensible; there is no single graded Buy/Hold key.
8. The result always includes:
   - a six-part process rubric score
   - a movement timeline
   - plain-language costs
   - scenario position vs portfolio holdings
   - reasoning vs later events (**learning comparison only; not scored for hindsight match**)
   - a luck-versus-reasoning reminder
   - a visible fictional-data label

## Six-part process rubric

Each part scores 0–2 (max 12). P&L is never an input.

1. Evidence — company facts used before deciding  
2. Uncertainty — downside / unknown acknowledged  
3. Position size — exposure vs cash and limit  
4. Information seeking — news/analysis used, or cash preserved while waiting  
5. Defensible action — choice among multiple tone-appropriate options  
6. Reflection — written structured reasoning before the outcome  

Quality bands: strong (≥9), mixed (≥5), needs review (<5). Process XP follows quality
only.

## Separation rules

- Scenario Buy / Stay in Cash create temporary five-day exposure only.
- They never create or remove `/portfolio` holdings.
- Chart PNGs and scenario/result embeds carry a `FICTIONAL DATA` label.
- Deterministic seeds still reproduce company, news, and market path.

## AI unavailable mode

When AI generation fails, learners receive one consistent mixed local fallback
scenario that still supports checklist practice and Buy / Stay in Cash decisions with
multiple defensible actions.

## Owner checks

1. Restart the bot.
2. As a beginner, confirm essential facts first and expand detail.
3. Write structured reason, request more information, open free deeper explanation.
4. Complete Buy and Stay in Cash rounds; confirm rubric, timeline, costs, and non-hindsight reasoning compare.
5. Confirm a strong process + loss still receives a high process score, while a weak process + profit does not.
6. Confirm charts and embeds show fictional-data labeling.
7. Confirm English and Thai labels.
