# Installation and Permissions

Last updated: 2026-08-12

## Goal

Install the bot in any Discord server and let learners complete onboarding with
**no administrator action**.

## Invite permissions

Use the **least privilege** needed for slash-command learning:

| Permission | Required? | Why |
| --- | ---: | --- |
| Send Messages | Yes | Compact install acknowledgement and command replies |
| Embed Links | Yes | Learning embeds |
| Attach Files | Yes | Charts and data export files |
| Use Application Commands | Yes | Slash commands |
| Manage Roles | No | Student-role enrollment was removed |
| Privileged **Server Members Intent** | No | Not required; leave it disabled in the Discord Developer Portal |

Recommended invite scopes: `bot` + `applications.commands`.

## Zero-configuration behavior

1. Add the bot to a server.
2. The bot may post a **compact** install acknowledgement (not a long welcome spam).
3. Any member runs `/start` and begins the tutorial.
4. Portfolio and simulation unlock after **tutorial completion**, not Discord roles.
5. Private learning progress is **global** and follows the learner across servers.
6. Ranking visibility stays **per server** and defaults to hidden.

## Optional server settings

Members with **Manage Server** (or a file-authorized bot operator) may use:

```text
/server-settings
```

Options:

- `join_acknowledgement`: `compact` (default), `silent`, or `full`
- `public_leaderboard`: enable the opt-in learning board (default **off**; requires enough opt-in participants before rows display)

If nobody configures anything, safe defaults remain active.

## Operator-only tools

`/dashboard` remains restricted to Discord user IDs listed in `BOT_ADMINS.txt`.
Ordinary server admins are not responsible for learner enrollment or curriculum
maintenance.

## Verification checklist

- [ ] Bot joins a fresh server without Manage Roles
- [ ] Members intent is disabled and the bot still starts
- [ ] A non-admin member completes `/start` without help
- [ ] `/learn` opens; `/portfolio` and `/simulate` stay tutorial-gated until complete
- [ ] The same learner opens `/start` in a second server and keeps progress
- [ ] `/settings` can export global data, leave one server, or delete the global account
