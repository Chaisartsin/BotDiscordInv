# v0.39.2-beta Whole-Bot Bug Sweep

Date: 2026-08-11

## Reproduced failures

### Portfolio Review control crash

Safe error `ERR-6784B094` and six earlier matching reports showed:

```text
'PortfolioReviewView' object has no attribute 'show_risk'
```

The risk callback had been renamed to `check_portfolio_risk`, while the view
constructor still tried to localize the removed `show_risk` control. Opening
Portfolio Center → Review therefore failed before Discord could render the view.
The constructor now updates the actual callback control.

### Commands sending no view

Historical safe error `ERR-3E64A788` showed:

```text
'NoneType' object has no attribute 'is_finished'
```

discord.py 2.7 distinguishes an omitted `view` argument from `view=None` when
creating a response. The shared response helper forwarded explicit `None`, so
commands such as viewing another learner's portfolio could fail inside the
library. The helper now removes an absent view before calling Discord.

## Expanded detection

- Every concrete view, modal, select, user select, and custom button is now
  constructed with isolated temporary learner data in English and Thai.
- Every constructed view is serialized into Discord component rows and checked
  for component limits, accessible labels, duplicate custom IDs, and row limits.
- All nine tutorial pages are rebuilt with their contextual practice/checkpoint
  buttons.
- The exact Portfolio Center → Review callback runs against a temporary SQLite
  account and must return `PortfolioReviewView`.
- The release audit now detects constructors that reference renamed or missing
  decorated controls.
- A whole-source AST audit parses all first-party bot/tool modules and reports
  undefined instance-attribute reads.
- The shared Discord response boundary has a regression proving `view=None` is
  omitted for new responses.

## Current automated result

- 64/64 unit, integration, migration, state-boundary, market, content, and UI
  tests pass.
- 43/43 bot modules import successfully.
- 49 first-party bot/tool modules parse successfully; 89 classes have no detected
  undefined instance attributes.
- The release audit finds all 10 slash commands and 58 Discord UI classes with no
  static contract errors.
- Accessibility/localization checks pass for 302 central keys, 45 lessons, 21
  market assets, and 6 company-event labels in both languages.
- Startup configuration, SQLite integrity at schema version 2, command coverage,
  RAG readiness, and the verified backup are healthy.

The one error counted in the 24-hour administrator health window is the supplied
`ERR-6784B094` occurrence recorded before this repair. The retained log is useful
release history; it does not indicate a new post-fix failure.

## Live verification still needed

Restart the running bot so it loads v0.39.2-beta, then retry `/portfolio` → Review
and the no-controls portfolio response. Local tests cannot prove Discord accepted
the deployed process or verify mobile/screen-reader rendering.
