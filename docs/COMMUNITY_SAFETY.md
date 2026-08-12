# Safe Community Features

Last updated: 2026-08-12 (Priority 33)

## Completion standard

Joining a server never exposes private or cross-server learning data.

## Defaults

| Control | Default |
| --- | --- |
| Learner ranking visibility | Hidden |
| Server learning board (`public_leaderboard`) | Off |
| Board reply surface | Always ephemeral |
| Minimum opted-in participants before rows display | 3 |

## Rules

- Boards measure **server-local** community activity only (`server_memberships.activity_json`).
- Public rows show scores or lesson counts — never balances, holdings, plans, or reflection text.
- Simulated net-worth rankings are removed from public categories.
- Score spam is limited with per-day caps and diminishing returns.
- Learners can **hide immediately** from `/settings` or the board view.
- Learners can **leave this server** immediately from `/settings` without deleting global progress.

## Operator enablement

```text
/server-settings public_leaderboard:True
```

Until that setting is on, `/leaderboard` explains that the board is disabled.
Even when enabled, the ranked list stays empty until at least three learners opt in.
