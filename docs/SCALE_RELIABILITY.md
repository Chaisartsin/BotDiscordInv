# Multi-server Scale and Reliability

Last updated: 2026-08-12 (Priority 32)

## Goal

A failure in AI, chart generation, or one server must not delay unrelated learners
or servers. Bot gateway processes stay stateless; durable work and coordination live
in shared storage.

## Zero-config default

Unset scale environment variables keep a single local process on SQLite under
`data/users.sqlite3`, local chart files, and in-process workers only when you run
them. Schema version **4** adds `background_jobs` and `alert_events`.

## Production environment

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | `postgresql://…` shared infra for rate limits, interaction claims, jobs, alerts |
| `LEARNER_DATABASE_URL` | Optional dedicated learner Postgres URL (migration target) |
| `BOT_INSTANCE_ID` | Stable id for this process (default: host-pid-random) |
| `OBJECT_STORAGE_BACKEND` | `local` (default) or `s3` |
| `OBJECT_STORAGE_BUCKET` / `ENDPOINT` / keys | S3-compatible chart storage |
| `OBJECT_STORAGE_PREFIX` | Key prefix (default `charts`) |
| `ALERT_WEBHOOK_URL` | JSON webhook for circuit/job failures |
| `BACKGROUND_WORKER_ENABLED` | Informational flag for operators |
| `JOB_POLL_SECONDS` / `JOB_MAX_ATTEMPTS` | Worker tuning |

Install Postgres support with `requirements.txt` (`psycopg` + `psycopg-binary`).

## Background jobs

```powershell
py -3.13 tools/run_background_worker.py
py -3.13 tools/run_background_worker.py --once
```

Built-in job types: `chart.generate`, `ai.probe`. Register more with
`bot.Job_Queue.register_job_handler`. Dead jobs raise alerts; stale `running` jobs
are re-queued by the bot recovery loop.

## Object storage

`generate_stock_graph` writes local PNG/CSV and publishes copies under
`data/object_storage/` (or S3). Discord file attachments resolve local paths or
storage keys through `resolve_chart_path`.

## Shared rate limits

`Interaction_Safety.consume_rate_limit` uses the infra database so every bot
replica shares the same fixed windows. Calls from Discord handlers go through
`Async_Offload.run_blocking` so SQLite/Postgres I/O does not block the event loop.

## Alerts and recovery

- AI circuit open → `alert_events` + optional webhook; recovery clears on success
- Dead background jobs → alert
- `scale_recovery_loop` re-queues abandoned running jobs every minute

## Migrate learners to PostgreSQL

```powershell
$env:DATABASE_URL = "postgresql://user:pass@host:5432/investbot"
py -3.13 tools/migrate_sqlite_to_postgres.py
```

Shared coordination tables are created automatically on first infra connection.
Keep verified SQLite backups until Postgres restore drills pass.

## Verification

```powershell
py -3.13 -m unittest tests.test_scale_reliability -v
```

Completion checks covered by those tests: concurrent shared rate limits, AI job
failures not blocking chart jobs, object-storage publish, event-loop offload, and
stale-job recovery.
