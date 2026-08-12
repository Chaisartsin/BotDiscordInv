# Data Safety and Recovery

Invest Learning Bot v0.25 stores learner state in `data/users.sqlite3`. Each account is
keyed by both Discord server ID and user ID, so the same person can have independent
money, progress, settings, and portfolios in different servers.

## Project layout and startup

- `run.py` — the only startup file; run it from the project root
- `bot/` — Discord commands and application modules
- `config/.env` — bot and AI credentials
- `config/BOT_ADMINS.txt` — file-authorized administrator Discord IDs
- `data/` — learner records, approved RAG knowledge, caches, and backups
- `docs/` — roadmap, recovery instructions, and historical validation reports
- `tools/` — optional RAG dataset maintenance scripts

Start the bot from the project root with:

```powershell
& 'C:\Users\USER\AppData\Local\Programs\Python\Python313\python.exe' .\run.py
```

The old `data/users.csv` is imported into the legacy namespace once and is deliberately
left untouched as an additional recovery source. New changes are written only to
SQLite.

## Automatic backups

While the bot is online, an hourly maintenance task checks whether a verified backup is
due. At most one new backup is created per 24 hours in `data/backups/`. Every backup is
checked with SQLite's integrity check and must contain the current schema version before
it is accepted.

Keep only one **learner-store writer** pointed at a given SQLite `data/` folder unless
you have migrated learners to PostgreSQL. Multiple **gateway** processes may share
Postgres coordination via `DATABASE_URL` (rate limits, jobs, alerts). Copy the
`data/backups/` folder to another protected device or encrypted backup service if
server loss must be recoverable. Limit OS permissions so only the bot service account
and designated operators can read `data/` and `data/backups/`. Treat every backup file
as personal data; do not commit backups to source control. See `PRIVACY_SECURITY.md`
for the learner-facing privacy journey and intent/backup protection notes.

## Restore procedure

1. Stop the Discord bot so no command can write learner data during recovery.
2. Copy the current `data/users.sqlite3` and its `-wal`/`-shm` files somewhere safe if
   they exist.
3. Choose the newest appropriate `users-*.sqlite3` file from `data/backups/`.
4. From the project folder, run the following PowerShell command after replacing the
   example filename:

```powershell
& 'C:\Users\USER\AppData\Local\Programs\Python\Python313\python.exe' -c "from bot.Data_Management import restore_database_backup; print(restore_database_backup(r'data\backups\users-YYYYMMDDTHHMMSSffffffZ.sqlite3'))"
```

5. Continue only if the result contains `'valid': True` and `'schema_version': 5`.
6. Start the bot and verify one learner from each active server with the private admin
   dashboard before normal use resumes.

For multi-process production with PostgreSQL coordination and chart object storage,
see `docs/SCALE_RELIABILITY.md`. Multiple gateway processes may share `DATABASE_URL`;
keep learner SQLite on one writer until `tools/migrate_sqlite_to_postgres.py` has been
verified, or run a single learner-store writer.

The restore implementation first verifies the selected backup, uses SQLite's backup
API to replace the active database, and verifies the result again. The automated Phase
2 test changes a learner balance after backup and confirms that restore returns the
earlier expected value.

## Personal-data controls

In `/settings`, a learner can privately export a JSON copy of their current-server
account, beta feedback, private RAG answer ratings, and error records. Deletion requires
a second confirmation and removes those records only for the current server. Anonymous
RAG retrieval measurements contain no learner ID, question text, or answer text.
Data in another server remains unchanged. Administrator audit entries are not included
in personal deletion because they protect the integrity of privileged actions.

## Retention rules

| Record | Retention | Reason |
| --- | ---: | --- |
| Inactive non-legacy learner account | 365 days | Limit unnecessary personal storage |
| Beta feedback | 180 days | Allow product follow-up without indefinite storage |
| RAG quality events and private answer ratings | 180 days | Measure category-level retrieval gaps without storing question or answer text |
| Interaction error record | 30 days | Short diagnostic window |
| Administrator audit record | 365 days | Investigate privileged account changes |
| Local automatic backup | 30 days | Recovery window without unbounded disk use |
| Duplicate-interaction receipt | 7 days | Prevent Discord redelivery without long-term history |
| Generated simulation graph | 2 days | Allow active controls to finish without permanent graph buildup |
| Dated fictional AI practice-news cache | 7 days | Keep recent generated exercises without retaining old daily files |

The hourly maintenance task applies these rules. The legacy import namespace is not
automatically deleted so an operator can verify migration history.
