# Automated Beta Test Report

Date: 2026-08-01  
Release: 0.24.0-beta — Automated Beta Readiness

## Why This Test Was Used

Human beta testers are not currently available. Ten automated beginner personas were
therefore used as a repeatable correctness and consistency gate. This is useful for
finding broken state transitions, unsafe defaults, retrieval failures, calculation
errors, and platform-specific reliability problems.

It cannot prove that a real beginner understands the wording, feels confident, or
finds an interface pleasant. Those questions remain a limitation until human testing
becomes possible.

## Persona Coverage

- Five English personas and five Thai personas
- Simple and standard reading modes
- Visual and text-only modes
- Private and public preferences
- Buy, Sell, and Hold simulation choices
- Ten different fictional market assets
- Deterministic scenario seeds for repeatable results
- English and Thai grounded research questions

## Journey Exercised by Every Persona

1. Create a new learner with the default $10,000 simulated balance.
2. Save experience, language, reading, display, and privacy preferences.
3. Complete onboarding and the first lesson quiz.
4. Retrieve an approved RAG source for an investing question.
5. Complete a seeded five-market-day simulation.
6. Verify five daily returns and simulated balance accounting.
7. Purchase a fractional position in one fictional asset.
8. Advance the personal market clock by five market days.
9. Verify progress, settings, holdings, and positive account integrity.

## Results

- Personas completed: 10/10
- English journeys: 5/5
- Thai journeys: 5/5
- Grounded research retrievals: 10/10
- Five-day simulation accounting checks: 10/10
- Fractional portfolio purchases: 10/10
- Time-skip and portfolio valuation checks: 10/10
- Preference persistence checks: 10/10
- Private first-simulation survey test: passed
- Redacted interaction error-ID test: passed
- Complete RAG evaluation: 35/35

## Defect Found and Fixed

### Transient Windows CSV replacement lock

Rapid learner updates caused one atomic CSV replacement to fail with Windows
`PermissionError: WinError 5`. The storage layer now retries that exact atomic replace
five times with short bounded delays. The complete ten-persona journey passed after the
fix. Atomic replacement is retained so an interrupted write does not expose a partially
written CSV.

This fix reduces a platform-specific failure but does not make a shared CSV suitable
for heavy concurrency. The SQLite migration remains the first task in Phase 2.

## Confirmed Strengths

- The complete educational loop can be executed in both supported languages.
- RAG retrieval remains grounded in approved HTTPS sources.
- Private mode remains the default while public mode is an explicit preference.
- Text-only users can complete the same underlying journey as visual users.
- Simulation results use deterministic arithmetic when given a test seed.
- Fractional holdings and the personal market clock remain internally consistent.
- Feedback and error reports are private and filtered by Discord server where relevant.
- Error messages expose only a correlation ID; common credential shapes are redacted
  before local diagnostic storage.

## Remaining Risks and Priorities

### High — Shared CSV and global user identity

The existing user store is not transactional across concurrent bot processes and is
not keyed by Discord server. Phase 2 should migrate to SQLite and use server ID plus
user ID before broad deployment.

### High — Human comprehension remains unmeasured

Automated personas validate code behavior, not learning outcomes. The private feedback
button and first-simulation survey are ready to collect real evidence whenever even one
or two learners become available.

### Medium — Localization parity

Several older result, portfolio, profile, and administrator surfaces still contain
Thai-first fixed copy. A centralized translation audit remains necessary so English
preference controls every visible message.

### Medium — Dense result screens

The simulation result contains many useful figures. Correctness tests pass, but only
human feedback can determine whether the amount of information is overwhelming. The
new first-simulation survey asks about this without adding another slash command.

### Medium — Profit-first comparison

The current leaderboard still emphasizes simulated net worth. A later phase should
rank learning and decision quality first so high risk is not treated as high skill.

## Decision

The automated Phase 1 gate is complete. Begin Phase 2 with transactional SQLite storage,
server-aware learner keys, migration tests, and duplicate-interaction protection. Keep
human comprehension testing explicitly deferred rather than claiming that automation
can replace it.
