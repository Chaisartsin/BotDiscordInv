# Database Schema Version

Current schema version: **5** (`bot/User_Data.py` → `DATABASE_SCHEMA_VERSION`)

Migrations are applied transactionally through `schema_migrations` in SQLite.
`User_Data.load_or_create_store()` opens the active database, applies pending
migrations, and returns the store path used by the bot.

When `DATABASE_URL` is a PostgreSQL URL, shared coordination tables
(`processed_interactions`, `rate_limit_events`, `background_jobs`, `alert_events`)
live in Postgres so multiple bot processes share limits and jobs. See
`docs/SCALE_RELIABILITY.md`.

## Migration ledger

| Version | Change |
| ---: | --- |
| 1 | Create `users` table (`guild_id`, `user_id`, JSON state) and last-active index |
| 2 | Create `processed_interactions` and `rate_limit_events` for idempotency and rate limits |
| 3 | Create `global_learners`, `server_memberships`, and `server_settings`; merge per-server `users` into one global identity; rename `users` → `users_legacy_v2` |
| 4 | Create `background_jobs` and `alert_events` for workers, alerts, and recovery |
| 5 | Add `server_memberships.activity_json` for server-local community board activity |

## SQL tables at schema version 5

### `schema_migrations`

| Column | Type | Notes |
| --- | --- | --- |
| `version` | INTEGER PRIMARY KEY | Applied migration number |
| `applied_at` | TEXT NOT NULL | UTC ISO timestamp |

### `global_learners`

| Column | Type | Notes |
| --- | --- | --- |
| `user_id` | INTEGER PRIMARY KEY | Discord user ID |
| `username` | TEXT NOT NULL | Last known username |
| `data_json` | TEXT NOT NULL | Global learner state JSON |
| `created_at` | TEXT NOT NULL | UTC ISO |
| `updated_at` | TEXT NOT NULL | UTC ISO |
| `last_active_at` | TEXT NOT NULL | UTC ISO |

Global fields include preferences, tutorial completion, lessons/assessments,
goals, simulated portfolio, missions, and archived portfolios from migration.

### `server_memberships`

| Column | Type | Notes |
| --- | --- | --- |
| `guild_id` | INTEGER NOT NULL | Discord server |
| `user_id` | INTEGER NOT NULL | Discord user |
| `display_name` | TEXT NOT NULL | Optional server-facing name |
| `ranking_visibility` | TEXT NOT NULL | `shown` or `hidden` (default hidden) |
| `activity_json` | TEXT NOT NULL | Server-local community board activity (default `{}`) |
| `created_at` / `updated_at` / `last_active_at` | TEXT | UTC ISO |
| PRIMARY KEY | (`guild_id`, `user_id`) | Participation in one server |

### `server_settings`

Optional per-server configuration (`join_acknowledgement`, `public_leaderboard`).
Safe defaults: compact join acknowledgement; **public learning board off**.

### `background_jobs`

Durable queue for chart/AI and other heavy work claimed by
`tools/run_background_worker.py`.

### `alert_events`

Operational alerts (circuit open, dead jobs) with optional webhook delivery and
`recovered_at` when cleared.

### Legacy tables

`users_legacy_v2` retains the pre-migration per-server rows for audit/recovery.
`processed_interactions` and `rate_limit_events` remain from version 2 (and are
mirrored in Postgres when `DATABASE_URL` is set).

## Version 3 merge rules

When multiple per-server accounts exist for one Discord user:

- Completed lessons are merged by union
- Assessment evidence keeps the strongest valid record per lesson
- Learning XP is recalculated from merged evidence (not summed)
- Tutorial is complete if any old account completed it
- Preferences come from the most recently updated account
- The most recently active / traded portfolio becomes active; others are archived
  under `archived_portfolios` for personal export and optional user choice

## Backup / restore contract

Restore tooling expects backups to report `schema_version: 5`. See
`docs/DATA_RECOVERY.md`.
