# Database Schema Version

Current schema version: **2** (`bot/User_Data.py` → `DATABASE_SCHEMA_VERSION`)

Recorded for release baseline `v0.46.0-beta` / Priority 25.

Migrations are applied transactionally through `schema_migrations` in SQLite.
`User_Data.load_or_create_store()` opens the active database, applies pending
migrations, and returns the store path used by the bot.

## Migration ledger

| Version | Change |
| ---: | --- |
| 1 | Create `users` table (`guild_id`, `user_id`, JSON state) and last-active index |
| 2 | Create `processed_interactions` and `rate_limit_events` for idempotency and rate limits |

## SQL tables at schema version 2

### `schema_migrations`

| Column | Type | Notes |
| --- | --- | --- |
| `version` | INTEGER PRIMARY KEY | Applied migration number |
| `applied_at` | TEXT NOT NULL | UTC ISO timestamp |

### `users`

| Column | Type | Notes |
| --- | --- | --- |
| `guild_id` | INTEGER NOT NULL | Discord server scope (legacy `0` allowed) |
| `user_id` | INTEGER NOT NULL | Discord user ID |
| `username` | TEXT NOT NULL | Last known username |
| `data_json` | TEXT NOT NULL | Learner state JSON (see field list below) |
| `created_at` | TEXT NOT NULL | UTC ISO |
| `updated_at` | TEXT NOT NULL | UTC ISO |
| `last_active_at` | TEXT NOT NULL | UTC ISO |
| PRIMARY KEY | (`guild_id`, `user_id`) | Current multi-server isolation key |

Index: last-active lookup for retention jobs.

### `processed_interactions`

Idempotency store for Discord interaction tokens / mutation keys so duplicate
deliveries do not apply twice.

### `rate_limit_events`

Persistent rate-limit counters for expensive AI and administrator operations.

## Learner JSON fields (`users.data_json`)

Additive preference/progress keys evolve without a SQL migration. Defaults are
applied by row-ensure helpers / `normalize_preferences`.

Tracked fields include (non-exhaustive): money, rounds, wins/losses, experience
level, onboarding completion, lesson progress, completed lessons, learning goal,
assessments, missions, badges, portfolio holdings and market clock, trade journal,
language, reading/visual/privacy modes, display density, motion mode, and ranking
visibility.

## Backup / restore contract

Restore tooling expects backups to report `schema_version: 2`. See
`docs/DATA_RECOVERY.md`.

## Planned direction (not yet migrated)

Priority 26+ will split **global user** progress from **per-server** membership
and ranking surfaces. That change requires a new schema version and an explicit
migration plan; do not invent global rows ad hoc in production data.
