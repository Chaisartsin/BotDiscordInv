# v0.46.0-beta Release Package Notes

Date: 2026-08-12  
Tag target: `v0.46.0-beta`

## Feature freeze

Construction for this release is frozen at `0.46.0-beta`. New product features
belong in a later version. Remaining work is owner verification and operations.

## Automated package completed in this commit

- `requirements.lock` regenerated from `requirements.txt` transitive pins
- Simulation prepare + daily-news AI calls moved off the Discord event loop via
  `asyncio.to_thread`
- Simulation news generation also uses `asyncio.to_thread`
- Removed single Buy/Hold `correct_action` grading from learner-facing result text
- Process quality now emphasizes whether a reason was recorded, not a hidden key
- Hardcoded English “session belongs to another user” strings localized
- English RAG approved CSVs added for foundations/risk/orders/psychology/macro
- RAG document formatting is language-aware (`english` / `thai`)
- Release audit scans extracted UI packages after the Main split
- Binding regression tests guard against unbound extracted UI symbols

## Rebuild RAG index after deploy

`data/rag/` is local/runtime storage. After pulling this release, rebuild:

```powershell
py -3.13 -c "from bot.RAG_Store import rebuild_index; print(rebuild_index())"
```

## Owner-led Priority 12–17 checklist

Automated audits and unit tests do **not** close these. Complete in Discord using
`docs/RELEASE_CHECKLIST.md` plus:

| Priority | Doc |
| --- | --- |
| 12 | `RELEASE_CHECKLIST.md` sections 1–3, 6–8 |
| 13 | `BEGINNER_TUTORIAL.md` |
| 14 | `CORE_CURRICULUM.md` |
| 15 | `LEARNING_ASSESSMENT.md` |
| 16 | `LOCALIZATION_DEVELOPER_REPORT.md` + mobile audit |
| 17 | `PERSONALIZATION.md` matrix |

## Rollback rehearsal (no hard reset)

1. Record `git rev-parse HEAD` and the annotated tag.
2. Stop the bot.
3. `git switch --detach <previous-good-tag-or-commit>`
4. Reinstall that tag’s `requirements.txt` / `requirements.lock`.
5. Restore a DB backup only if schema/data requires it (`DATA_RECOVERY.md`).
6. Start and smoke `/help`, `/settings`, `/start`.
7. Return to the release tag with `git switch main` (or the release branch) when ready.

Never use `git reset --hard` as the routine rollback path on a shared operator machine.
