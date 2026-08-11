# Privacy and Security Communication

Release: `0.43.0-beta`

Public participation stays **opt-in**. Private replies are the default. Rankings default to
**hidden** until a learner confirms joining.

## Learner-facing disclosures

| Moment | What the learner sees |
| --- | --- |
| `/start` (first time) | Short privacy summary, locally stored data, not-stored list, plain-language retention, then continue to experience selection |
| `/research` guide + ask modal | External AI provider processing disclosure |
| `/settings` → public replies | Confirmation before enabling channel-visible replies |
| `/settings` → Screen and motion → rankings | Confirmation before joining public rankings |
| Export | Private preview of counts/categories before the JSON download |
| Delete | Explicit consequences, including audit retention and other-server isolation |

## Discord intents

The bot requests only:

- `guilds`
- `members` (Student role enrollment and administrator learner tools)

It does **not** request message content or presence intents for normal slash-command learning.

Enable the Server Members Intent in the Discord Developer Portal to match this configuration.

## Backup access and protection

- Automatic backups live under `data/backups/` and are verified before acceptance.
- Restrict filesystem permissions so only the bot host account and designated operators can read `data/`.
- Copy backups to a separate protected device or encrypted backup service; do not commit backups to git.
- Treat backup files as personal data: they contain the same learner records as the live database.
- Restore steps remain in `DATA_RECOVERY.md`. Prefer stop-bot → verify backup → restore → smoke-test.

## Log rotation and cleanup

- Application/error logs rotate via `Log_Storage` (size-capped backups).
- Hourly maintenance runs `purge_expired_data` for inactive accounts, feedback, RAG quality events, errors, graphs, news caches, and old backups.
- Structured event logs redact credential-like fields before persistence.

## Operator checklist

1. Confirm Developer Portal intents match least-privilege settings.
2. Confirm `/start` shows the privacy summary for a fresh account.
3. Confirm public reply and ranking toggles require confirmation.
4. Confirm export shows a preview before the file.
5. Confirm research surfaces the external-AI disclosure.
