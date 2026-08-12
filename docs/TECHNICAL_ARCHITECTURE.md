# Technical Architecture and Operations

Version: 0.47.0-beta
Release: Multi-server Scale and Reliability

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
| `bot/Simulation_Process.py` | Six-part process rubric; scores evidence/uncertainty/size/info/action/reflection without P&L |
| `bot/Administrative_Controls.py` | Privacy-safe administrator health collection and display |
| `bot/Error_Handling.py` | Global Discord interaction failures, safe IDs, and structured JSON logs |
| `bot/Log_Storage.py` | Bounded JSONL rotation and storage-size reporting |
| `bot/Config.py` | Side-effect-light startup configuration loading and validation |
| `bot/Curriculum.py` | Loads the bilingual 45-lesson catalog from `content/curriculum/` and exposes group/selection helpers |
| `bot/Curriculum_Loader.py` | Versioned content loader, schema migrations, and capstone/scoring file reads |
| `bot/RAG_Store.py` | Approved bilingual knowledge index, language-filtered retrieval, link checks, freshness monitoring |
| `bot/RAG_Reliability.py` | Citation checks, source-to-claim support, advice detection, uncertainty preference |
| `bot/RAG_Evaluation.py` | Independent EN/TH retrieval, adversarial, clarity, and completion-standard definitions |
| `bot/Learning_Assessment.py` | Evidence states, delayed review, depth/capstone scoring, and XP calculations |
| `bot/Personalization.py` | Central experience/reading presentation policy, metric limits, scenario difficulty, definitions, examples, and formula explanations |
| `bot/Scale_Config.py` | Multi-process instance id, DATABASE_URL, object storage, alerts, worker tuning |
| `bot/Infra_Database.py` | Shared SQLite/Postgres coordination store for limits, jobs, and alerts |
| `bot/Job_Queue.py` | Durable background jobs for charts/AI and worker claim/complete |
| `bot/Object_Storage.py` | Local or S3-compatible chart artifact storage |
| `bot/Async_Offload.py` | Bounded thread pool for blocking work off the Discord event loop |
| `bot/Alerts.py` | Alert persistence, webhook notify, and stale-job recovery |

Modules do not import `bot/Main.py`. This one-way dependency keeps business
services usable by integration tests without starting Discord or constructing an
external AI client. See `docs/SCALE_RELIABILITY.md` for multi-server operations.

## Startup configuration

Create `config/.env` and provide:

- `Bot_Token`: required Discord bot token
- `Typhoon_Key`: optional Typhoon API key; missing or unavailable AI enables degraded mode
- `Typhoon_Model`: optional model ID; defaults to `typhoon-v1.5`
- `NEWS_REFRESH_HHMM`: optional 24-hour `HH:MM`; defaults to `08:00`
- `DATABASE_URL`: optional `postgresql://…` for shared rate limits, jobs, and alerts
- Object storage / alert webhook variables: see `docs/SCALE_RELIABILITY.md`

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
- Discord latency, recent error count, AI-client state, and administrator allowlist count.

The screen exposes no credentials or learner financial data and can be refreshed
without restarting the bot.

## Automated verification

The following checks were executed successfully for v0.47.0-beta. They use
temporary databases or read-only diagnostics and do not contact Discord or the
configured AI provider:

```powershell
py -3.13 -m unittest discover -s tests -v
py -3.13 -m compileall -q bot tests tools
py -3.13 tools/run_release_audit.py
py -3.13 tools/run_source_health_audit.py
py -3.13 tools/run_accessibility_audit.py
py -3.13 tools/report_localization.py
py -3.13 tools/run_rag_evaluations.py --suite retrieval
py -3.13 -m pip check
```

The suite includes temporary SQLite databases, Priority 32 scale/concurrency isolation
(`tests/test_scale_reliability.py`), language/onboarding, assessment evidence,
portfolio flows, UI constructors, simulation process scoring, bilingual RAG checks,
and schema migrations through version 4. Live Discord rendering, mobile clients, screen
readers, and a real AI-provider outage remain owner-run checks in `RELEASE_CHECKLIST.md`
and `docs/PUBLIC_LAUNCH_VALIDATION.md` (Priority 34).
