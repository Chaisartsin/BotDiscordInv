# Localization and Accessibility Audit

Release: `0.42.0-beta`

This document is the repeatable audit procedure for English, Thai, mobile Discord,
text-only charts, compact density, reduced motion, expired controls, and assistive
navigation. Priority 20 journey details live in `ACCESSIBILITY_JOURNEY.md`. The project
owner performs the client tests; they were intentionally not executed while the feature
was built. Public-launch scoring for these rows is tracked in
`docs/PUBLIC_LAUNCH_VALIDATION.md` and `docs/validation/PRIORITY_34_RESULTS.md`.

## Implemented behavior

- Shared profile, leaderboard, dashboard, access-error, confirmation, and expired-control
  copy is available in English and Thai through `bot/Localization.py`.
- Missions, achievements, lesson assessment controls, learning-purpose controls, research
  modals, trade modals, and slash-command descriptions now use that same central catalog.
- Curriculum helpers never substitute content from the other language. Development shows
  an explicit `⟦MISSING key:language⟧` marker; production uses global error handling.
- `bot/Localization_Audit.py` validates every lesson, question bank, tutorial, checkpoint,
  learning goal, central placeholder set, and configured Discord text limit.
- Profile and administrator dashboard fields use a single-column layout so related labels
  and values remain together on narrow screens.
- Interactive views can retain their sent Discord message. When a retained view expires,
  the bot disables its controls and states which slash command opens a fresh menu. It also
  says that saved progress was not changed.
- Simulation charts always have short and extended written alternatives. The opening chart
  describes the pre-scenario trend; the result lists the D1-D5 path and a Day | Return |
  Direction table. Text-only and reduced-motion modes omit the image while keeping the
  same written information. Charts use high-contrast colors plus line patterns/labels.
- Market rows and curriculum markers include non-emoji status words (Up/Down/Flat,
  Selected/Available). Multi-page surfaces show page numbers. Result screens offer
  “Repeat more simply” and a glossary shortcut, with recovery footers naming the slash
  command that reopens the flow.
- Compact display density trims dense embeds for small screens. Score, win-rate, drawdown,
  volatility, inflation-adjusted return, and risk-adjusted return copy describes the idea
  in words. Symbols, color, and emoji are supplemental; controls retain visible action
  labels.
- `bot/Accessibility_Audit.py` contains reusable Discord embed and view-limit checks.
  `tools/run_accessibility_audit.py` performs a read-only source audit and prints the manual
  client checks still required.

## Owner-run static audit

From the project root, run:

```powershell
python tools/run_accessibility_audit.py
```

For the focused missing-key report, run `python tools/report_localization.py`.

The command reads source files only. It checks:

- every centralized key has both English and Thai text;
- buttons have text labels and do not rely on emoji alone;
- button labels fit Discord's hard limit and flags labels worth reviewing on narrow phones;
- each code path that attaches a chart includes a recognized written alternative.

`audit_embed()` and `audit_view()` in `bot/Accessibility_Audit.py` can also be called on
runtime objects. They check Discord's embed, field, button, and select limits and add
narrow-screen review warnings. A review warning is not an API failure; it means the owner
should inspect that content on a phone.

## Mobile test matrix

Run each row twice: first with `/settings` set to English, then to Thai. Keep replies private
during the audit so learner data does not appear in a shared channel.

| Surface | Actions | Pass condition |
|---|---|---|
| Profile | Open `/profile`; open learning rankings; change every category; return to profile | All labels and explanations use the selected language; values stay paired with labels; entertainment ranking is explicit |
| Dashboard | Open overview; learner picker; one learner report; role screen; audit log; RAG report | No mixed-language navigation; each control names its action; fields remain readable without horizontal context |
| Confirmations | Open personal-data deletion, learner reset, and knowledge-index rebuild; cancel each | Prompt names the affected data, permanence, and Cancel action in the selected language |
| Errors | Use another user's menu in a safe test channel; enter invalid form values; remove a test role before refreshing | Error explains what happened and gives a concrete recovery action; emoji is never the only status |
| Expiration | Open a test menu, allow its timeout to pass, then inspect and reopen it | Controls become disabled when the message can be edited; text names the slash command to rerun and says saved progress remains |
| Charts | Run `/simulate` in **Text with charts**, **Text only**, and **Reduced motion** with the same seed | All modes give the same short/extended trend text and D1-D5 table; image adds no unique decision-critical fact |
| Results | Finish a round; use **Repeat more simply** and **Open glossary** | Simplify restates without new facts; glossary opens from the result view; recovery text names `/simulate` |
| Compact | Set **Compact for small screens**, reopen `/simulate` and `/learn` | Fewer fields, less scrolling; footer notes hidden fields when trimmed |

### Phone configurations

Use at least one current Android Discord client and one current iOS Discord client when
available. On each device, check portrait orientation with:

1. default system text size;
2. the largest practical system text size;
3. Discord's compact/narrowest usable presentation;
4. English and Thai keyboard/input for forms.

Discord does not expose a programmable viewport-width test API, so this part is a manual
client acceptance check rather than an automated claim.

## Screen-reader navigation

Use TalkBack on Android or VoiceOver on iOS.

1. Move through every control on Profile, Learning Rankings, Dashboard, Settings, Learn,
   Portfolio, Research, and Simulation.
2. Confirm each button is announced with a text action such as “Back to profile” or
   “Validate citation links,” not only an emoji name.
3. Confirm selects announce what is being selected, not a generic “menu.”
4. Confirm disabled controls are announced as unavailable.
5. Confirm the reading order follows the visual order and the Back/Home action is clear.
6. On a chart response, confirm the written alternative is reachable before or after the
   image and contains the important numbers in text.

## Acceptance record

Record device, OS, Discord version, language, date, surface, and result. Attach screenshots
only when they do not expose private learner data. The implementation should be considered
fully accepted only after every row passes in English and Thai and the owner has recorded
the screen-reader and expired-menu checks.
