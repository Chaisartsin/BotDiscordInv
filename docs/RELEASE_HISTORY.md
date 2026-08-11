# Private Release History and Rollback

This file is an operator-facing history. Do not treat it as a public changelog for learners.

| Release | Focus | Rollback notes |
| --- | --- | --- |
| 0.42.0-beta | Accessibility journey | Previous tag + optional DB restore if preference columns misbehave |
| 0.43.0-beta | Privacy/security communication | Ranking default becomes hidden/opt-in; intents narrowed to guilds+members |
| 0.46.0-beta | Feature freeze: privacy, restructure, analytics, English RAG | Prefer `v0.39.2`-era tagged commit if present; else previous verified commit. Restore DB only if analytics/event counters must roll back |

## Rollback procedure

1. Stop the running bot process.
2. Check out the previous known-good git tag.
3. Confirm `requirements.txt` / `requirements.lock` match that tag and reinstall if needed.
4. If learner data must roll back, restore a verified backup with `Data_Management.restore_database_backup` (`DATA_RECOVERY.md`).
5. Start the bot with `run.py` and verify `/dashboard` system health plus one private `/settings` and `/start` smoke test.
6. Avoid `git reset --hard` on a shared operator machine unless the working tree is disposable.

Keep release tags and backup filenames in the operator runbook stored outside public learner channels.
