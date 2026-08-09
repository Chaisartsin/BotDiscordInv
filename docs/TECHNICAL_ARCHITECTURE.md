# Technical Architecture and Operations

Version: 0.39.0-beta
Release: Adaptive Learning Views

## Module boundaries

`bot/Main.py` is the Discord composition root. It creates the bot, connects the
services below, and contains Discord-specific presentation code that has not yet
become reusable. Business policy and reusable interaction orchestration live in
focused modules:

| Module | Responsibility |
| --- | --- |
| `bot/Commands.py` | Global command gate and command-tree coverage health |
| `bot/Views_Modals.py` | Duplicate-safe, recoverable, owner-scoped view and modal bases |
| `bot/Localization.py` | Central English/Thai catalog, strict missing-content behavior, placeholder parity, and component limits |
| `bot/Discord_Localization.py` | Discord locale adapter for slash-command descriptions and options |
| `bot/Localization_Audit.py` | Interface, lesson, tutorial, goal, question-bank, market-content, and Discord-length developer report |
| `bot/Market_Content.py` | Independent English/Thai names, types, sectors, and explanations for simulated assets |
| `bot/Permissions.py` | Administrator allowlist, server role IDs, and access checks |
| `bot/Portfolio_Interactions.py` | Atomic portfolio state, buy, sell, snapshot, and time-skip orchestration |
| `bot/Simulation_Interactions.py` | Reproducible exercise preparation and persisted choice completion |
| `bot/Administrative_Controls.py` | Privacy-safe administrator health collection and display |
| `bot/Error_Handling.py` | Global Discord interaction failures, safe IDs, and structured JSON logs |
| `bot/Log_Storage.py` | Bounded JSONL rotation and storage-size reporting |
| `bot/Config.py` | Side-effect-light startup configuration loading and validation |
| `bot/Curriculum.py` | Bilingual 45-lesson catalog, group metadata, and selection helpers |
| `bot/Learning_Assessment.py` | Question banks, capstone scenarios, evidence states, delayed review, and XP calculations |
| `bot/Personalization.py` | Central experience/reading presentation policy, metric limits, scenario difficulty, definitions, examples, and formula explanations |

Modules do not import `bot/Main.py`. This one-way dependency keeps business
services usable by integration tests without starting Discord or constructing an
external AI client.

## Startup configuration

Create `config/.env` and provide:

- `Bot_Token`: required Discord bot token
- `Typhoon_Key`: optional Typhoon API key; missing or unavailable AI enables degraded mode
- `Typhoon_Model`: optional model ID; defaults to `typhoon-v1.5`
- `NEWS_REFRESH_HHMM`: optional 24-hour `HH:MM`; defaults to `08:00`

Startup validates the required Discord credential, refresh-time syntax, administrator
allowlist, dependency lock, and data-directory state before starting Discord.
Secret values are never included in the validation result or administrator health
screen. A failed required check stops startup before network work begins. AI startup
failure does not stop Discord: lessons, portfolios, deterministic simulations, and
knowledge retrieval remain available, while AI-generated explanations use clearly
labeled local or unavailable fallbacks.

## Installation and upgrades

Install the exact supported environment from the project root:

```powershell
py -3.13 -m pip install -r requirements.txt
```

Before upgrading, stop the bot and keep the newest verified file in
`data/backups/`. Replace the code, install the pinned requirements again, and start
with `py -3.13 run.py`. Database migrations are forward-only, transactional, and
idempotent. Restore and retention details remain in `docs/DATA_RECOVERY.md`.

## Error and operational logs

- `data/interaction_errors.jsonl` stores redacted interaction diagnostics with
  the same safe `ERR-XXXXXXXX` ID shown privately to the affected user.
- `data/application_events.jsonl` stores structured startup, command-tree,
  maintenance, news-refresh, and interaction events.
- The application log rotates at approximately 2 MiB and keeps at most five
  rotations. The privacy-scoped interaction-error log is capped without archives
  so personal-data deletion and retention do not overlook rotated records.
- Structured events contain timestamps, event names, safe error types, and
  correlation IDs. Fields with credential-like names are redacted automatically.
- Tracebacks, tokens, question text, portfolio contents, and simulated balances
  are not written to the structured operational log.

## Administrator health screen

File-authorized administrators can open `/dashboard` and choose **System health**.
The private screen reports:

- startup validation status;
- database integrity and migration version;
- command registration and Command Center coverage;
- RAG readiness and indexed-entry count;
- latest verified-backup age;
- Discord latency, recent error count, and administrator allowlist count.

The screen exposes no credentials or learner financial data and can be refreshed
without restarting the bot.

## Owner-run integration suites

The following suites are included but were not executed during this construction
pass at the project owner's request:

```powershell
py -3.13 -m unittest tests.test_user_journeys
py -3.13 -m unittest tests.test_database_migrations
py -3.13 -m unittest tests.test_release_stability
py -3.13 -m unittest tests.test_curriculum
py -3.13 -m unittest tests.test_learning_assessment
py -3.13 -m unittest tests.test_localization_completeness
py -3.13 -m unittest tests.test_personalization
py -3.13 tools/report_localization.py
py -3.13 tools/run_release_audit.py
```

The journey suite uses a temporary real SQLite database and covers language,
onboarding, optional goals, multi-question assessment evidence, reflection-weighted XP,
portfolio buy/sell, a seeded simulation, restart persistence, and catalog completeness. The migration suite
covers a fresh store, an upgrade from schema version 1, user preservation, and
idempotent repeated migration.
