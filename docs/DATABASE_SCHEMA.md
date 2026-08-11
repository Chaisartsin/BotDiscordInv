# Database Schema Version

Current schema version: **2** (`bot/User_Data.py` → `DATABASE_SCHEMA_VERSION`)

Migrations are applied transactionally through `schema_migrations` in SQLite.

| Version | Change |
| ---: | --- |
| 1 | Create `users` table (`guild_id`, `user_id`, JSON state) and last-active index |
| 2 | Create `processed_interactions` and `rate_limit_events` for idempotency and rate limits |

Learner fields themselves live inside `users.data_json` and evolve without a SQL migration when additive preference keys are added (for example `display_density`, `motion_mode`). Defaults are applied by `normalize_preferences` / row ensure helpers.

Restore tooling expects backups to report `schema_version: 2`. See `DATA_RECOVERY.md`.
