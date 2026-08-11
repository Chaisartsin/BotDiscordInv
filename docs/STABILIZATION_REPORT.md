# v0.39.1-beta Stabilization Report

Date: 2026-08-11
Release: Stabilized Adaptive Learning Views

## Repaired defects

- Simulation sizing could turn a negative balance into positive exposure, accept
  non-positive amounts, or charge analysis below the available cash balance.
- Two open simulation sessions could overwrite each other's balance and progress
  because completion used cash captured when the old view opened.
- Stale portfolio and simulation controls could bypass tutorial completion after
  learner state changed.
- Generated scenario/news payloads were trusted too broadly and could create invalid
  fields or Discord descriptions beyond platform limits.
- Daily-news cache paths, apostrophes, fenced JSON parsing, and Bangkok refresh timing
  were inconsistent.
- Dense Thai portfolio rows, glossary results, beta reports, RAG answers, and generated
  news could exceed Discord field or aggregate embed limits.
- English generated-news content could receive a Thai suffix, and several simulated
  market-analysis labels were not fully localized.
- One valid official SET order-type retrieval was falsely counted as a RAG miss.
- Reconnects could repeat the global Discord command-tree sync.
- Administrator health could flag AI-client attention without naming that signal.

## Automated health result

- 60 unit, integration, migration, market-invariant, UI-contract, and full-journey
  tests passed.
- Every Python module compiled successfully.
- Static release audit passed for 10 slash commands and 58 Discord UI classes.
- Accessibility/localization audit passed for 302 central keys, 45 lessons, 21
  market assets, and 6 company-event labels in English and Thai.
- Bilingual RAG retrieval passed 8/8 categories in English and 8/8 in Thai, with
  no pass-rate gap.
- SQLite integrity passed at schema version 2, and a new verified backup was created.
- Dependency compatibility passed with no broken installed requirements.
- Startup validation, command coverage, RAG readiness, permissions, and recent-error
  diagnostics were healthy. AI-provider network behavior was not invoked by these
  local checks.

## Still requires owner verification

Automated checks cannot prove Discord accepted every interaction or that mobile and
screen-reader presentation is comfortable. Complete the English and Thai client,
degraded-AI, accessibility, restore, and rollback exercises in
`docs/RELEASE_CHECKLIST.md` before treating the release as production-ready.
