# Technical Restructuring Notes (Priority 22)

`bot/Main.py` remains the Discord composition and startup root. UI journeys live in
domain packages so `Main` stays focused on commands, wiring, and bot lifecycle.

## Package layout

- `bot/commands/` — `/settings` payload builder
- `bot/embeds/` — settings, command center, learning, portfolio, research, administration, profile
- `bot/views/` — settings, command center, research, profile
- `bot/learning/ui.py`, `bot/portfolio/ui.py`, `bot/simulation/ui.py`, `bot/administration/ui.py`
- `bot/ui_common.py` — shared domain imports for extracted UI
- `bot/ui_runtime.py` — runtime bindings (store path, language helpers, etc.)

## Main.py split (completed)

| Before | After |
|--------|-------|
| ~13.7k lines in `Main.py` | ~3.0k lines in `Main.py` |

`Main.configure_extracted_ui()` binds runtime values and cross-package helpers into
extracted modules after import. Extracted packages must not import `Main`.

Compatibility re-exports at the bottom of `Main` keep existing tests and callers
working (`TutorialView`, `portfolio_hub_embed`, etc.).

A pre-split backup is kept at `bot/Main.py.pre_extract_backup`.

### Binding guardrails (required for new UI)

After extracting UI that calls Main slash handlers or domain helpers:

1. Put domain helpers in `bot/ui_common.py` (`__all__`) when they are pure imports.
2. Put Main command handlers (`learn`, `askinvest`, …) in `ui_common` stubs **and**
   bind them inside `configure_extracted_ui()`.
3. Run `tests/test_extracted_ui_bindings.py` — it fails if Discord-facing symbols are
   still `None` after configure (this caught `/help`, `/learn`, `/profile`, `/research`
   NameErrors from the split).

## Also in this priority track

- AI timeout + retry + circuit breaker (`bot/AI_Resilience.py`)
- Protected diagnostic traces (`bot/Diagnostic_Traces.py`)
- Startup checks / `requirements.lock`
- Schema + release docs (`DATABASE_SCHEMA.md`, `RELEASE_HISTORY.md`)

## Remaining cleanup (optional)

- Trim duplicated bindable stubs in extracted modules (prefer `ui_common` + configure)
- Move remaining slash-command handlers out of `Main` into `bot/commands/`
- Remove one-off extract scripts under `tools/` once no longer needed
