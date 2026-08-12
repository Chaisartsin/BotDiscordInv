# Release Checklist

Use this checklist for every beta or stable release. Complete it on a disposable
copy of the database first. The bot owner runs the commands and Discord-client
checks; construction work does not count as release verification.

## 0. Priority 34 public-launch gate

Before treating a build as public-launch ready, complete
`docs/PUBLIC_LAUNCH_VALIDATION.md` and record outcomes in
`docs/validation/PRIORITY_34_RESULTS.md`.

```powershell
py -3.13 tools/run_priority34_preflight.py
```

- [ ] Automated preflight exit code 0
- [ ] English beginner core-journey completion ≥ 90%
- [ ] Thai beginner core-journey completion ≥ 90%
- [ ] Experienced, Android, iOS, TalkBack/VoiceOver, AI outage, expired controls,
      concurrency, restore, export/delete, and cross-server drills recorded
- [ ] Critical privacy / safety / accessibility / data-isolation defects = 0

## 1. Prepare a recoverable release

- [ ] Stop the running bot cleanly.
- [ ] Confirm `git status --short` contains only the intended release changes.
- [ ] Create and verify a database backup using `docs/DATA_RECOVERY.md`.
- [ ] Copy the newest verified backup to a protected location outside the project.
- [ ] Record the current working commit with `git rev-parse HEAD`.
- [ ] Install the pinned dependencies from `requirements.txt`.
- [ ] Confirm `config/.env` and `config/BOT_ADMINS.txt` are not tracked by Git.

## 2. Run owner verification

```powershell
py -3.13 tools/verify_release_baseline.py
py -3.13 tools/run_priority34_preflight.py
py -3.13 tools/run_release_audit.py
py -3.13 tools/run_source_health_audit.py
py -3.13 tools/run_accessibility_audit.py
py -3.13 tools/report_localization.py
py -3.13 -m unittest discover -s tests -v
py -3.13 -m compileall -q bot tests tools
py -3.13 tools/run_rag_evaluations.py --suite retrieval
py -3.13 -m pip check
```

- [ ] Run the separate English/Thai RAG evaluation suite documented in `docs/RAG_GOVERNANCE.md`.
- [ ] Resolve every `ERROR`; review every mobile warning.
- [ ] Confirm the localization developer report says `PASS` with no missing keys, placeholder mismatches, runtime missing markers, or Discord-length violations.
- [ ] Confirm no test touched the live learner database.

## 3. Verify public pre-enrollment access

Using a Discord account without the Student role:

- [ ] `/help` opens privately.
- [ ] `/about` opens privately.
- [ ] `/settings` opens and can select English or Thai.
- [ ] `/start` enrolls the user or gives a useful permissions recovery message.
- [ ] `/learn`, `/portfolio`, and `/simulate` do not unlock merely because a role was assigned.

## 4. Complete the English learner journey

- [ ] Open all nine `/start` stages and confirm Back, Next, and progress indicators remain accurate.
- [ ] Confirm Invest now in guided practice explains the problem privately and allows an immediate retry.
- [ ] Confirm Stay in Cash and Need More Information both explain the process and unlock Next.
- [ ] Answer each checkpoint question incorrectly once; confirm there is no penalty or permanent lock.
- [ ] Confirm tutorial completion remains false before the third correct checkpoint answer.
- [ ] Confirm completion persists immediately after all three correct answers, including after controls expire.
- [ ] Confirm the final page opens free choice without assigning a mandatory lesson.
- [ ] Run `/start` again and review the complete tutorial without losing progress.
- [ ] Confirm role enrollment and tutorial completion are shown separately.
- [ ] Open `/help`, every category, command guide, feedback modal, and confirmation.
- [ ] Open `/about` and every information view.
- [ ] Change every `/settings` preference and verify export/delete confirmations on disposable data.
- [ ] Open `/learn`, select every lesson, answer wrong and correct, change/remove a goal, and continue where stopped.
- [ ] In `/learn`, open all six curriculum groups and confirm all 45 lessons are selectable without completing another lesson first.
- [ ] Confirm group summaries and every lesson objective, explanation, key term, knowledge check, and completion response render in English and Thai.
- [ ] Confirm changing groups only reorganizes the lesson menu and never changes completion, XP, learning purpose, or access.
- [ ] Open a lesson, use Back to curriculum without answering, and confirm another group and lesson can be selected immediately.
- [ ] For multiple lessons, confirm each attempt randomly draws three of four questions and changes answer order.
- [ ] Confirm confidence is requested before every answer and never changes completion or XP.
- [ ] Select every correct and incorrect option across sample questions; confirm each has an explanation and no incorrect answer blocks continuation.
- [ ] Leave practice from confidence, question, and explanation screens; confirm no completion, XP, or assessment-state penalty and that other lessons remain selectable.
- [ ] Finish a weak three-question attempt and reflection; confirm the lesson is completed but its state is Needs review rather than Demonstrated.
- [ ] Finish a strong attempt with an applied answer and reflection; confirm the state becomes Demonstrated.
- [ ] Confirm reflection and application XP each exceed first-practice completion XP, while individual clicks add no XP.
- [ ] Advance or inject dates only in disposable data; confirm due topics appear in the private Topics to review list and successful review schedules a later date.
- [ ] Repeat immediate and delayed reviews; confirm no XP, completion, or prior evidence is removed.
- [ ] Complete all five capstone scenarios in both languages, including confidence, answer explanations, reflection, result state, and retry.
- [ ] Open `/research`, ask a supported/unsupported/adversarial question, rate the answer, and open fictional news.
- [ ] Open `/portfolio`, every market page, buy/sell modal, journal/reflection, analysis, stress test, time skip, and statement.
- [ ] Open `/simulate`, submit invalid/valid position sizes, request more information, analyze fictional news, and complete Buy/Stay-in-Cash paths.
- [ ] Confirm no beginner scenario offers or accepts short selling.
- [ ] Confirm portfolio Sell rejects an unowned asset and accepts only an existing holding.
- [ ] Open `/profile`, each ranking, visibility setting, and page control.
- [ ] Open `/dashboard` as unauthorized, Discord-role admin only, and file-authorized admin; exercise every confirmation on disposable data.
- [ ] Let at least one view expire and confirm its recovery message names the correct command.

### Personalization matrix

- [ ] For Beginner + Simple, confirm tutorial, lessons, simulation, portfolio, research, profile, and dashboard use shorter text, definitions, guided examples, and fewer metrics.
- [ ] Confirm Beginner asks for confirmation before simulated Buy, paid scenario analysis, and portfolio Buy/Sell.
- [ ] For Some experience + Standard, confirm normal terminology, fuller portfolio analysis, optional advanced lesson context, and more difficult scenarios.
- [ ] For Experienced + Standard, confirm deep metrics, ambiguous scenarios, evidence comparison, stronger evaluation questions, and less repeated instruction.
- [ ] Switch reading style independently at every experience level and confirm it changes explanations and formula descriptions without changing stored progress.
- [ ] Change experience level repeatedly and confirm no lesson, simulation, portfolio, or research feature becomes locked.
- [ ] Confirm short selling remains unavailable in every mode and selling still requires an owned position.
- [ ] Confirm no personalized screen names a suitable asset, predicts success, or turns the selected mode into financial advice.
- [ ] Repeat the matrix in English and Thai, including mobile Discord label/embed checks.

## 5. Repeat the complete journey in Thai

- [ ] Repeat every item in section 4 with Thai selected before enrollment.
- [ ] Confirm no English-only recovery, confirmation, button, select, modal, or error blocks the journey.
- [ ] Confirm every embed and component fits Discord limits on mobile.
- [ ] Switch repeatedly between English and Thai; confirm no response borrows content from the previously selected language.
- [ ] In a disposable development copy, remove one translation and confirm the visible `⟦MISSING key:language⟧` marker names the missing language.

## 6. Verify degraded AI mode

- [ ] On a disposable configuration, remove `Typhoon_Key` and start the bot.
- [ ] Confirm Discord, `/help`, `/about`, `/settings`, lessons, and portfolio tools still work.
- [ ] Confirm `/research` returns a friendly unavailable explanation while preserving retrieved sources.
- [ ] Confirm a seeded `/simulate` remains deterministic without AI.
- [ ] Confirm an unseeded `/simulate` clearly labels its local fallback scenario.
- [ ] Restore the key and confirm normal AI generation resumes.

## 7. Verify operations and storage bounds

- [ ] Confirm `data/application_events.jsonl` rotates near 2 MiB and keeps no more than five rotations.
- [ ] Confirm `data/interaction_errors.jsonl` remains bounded and retention cleanup runs.
- [ ] Open the private administrator health screen.
- [ ] Confirm database, migration, command, RAG, backup, AI, permissions, and recent-error status.
- [ ] Confirm no secrets, questions, portfolio contents, or balances appear in operational logs.

## 8. Release and rollback

- [ ] Commit the verified changes and create an annotated version tag.
- [ ] Start the bot and confirm the displayed version matches the tag.
- [ ] Re-run one short English and Thai smoke journey against the deployed instance.
- [ ] Monitor the health screen and safe error IDs.

If rollback is required:

1. Stop the bot.
2. Record and preserve the failed logs and database before changing anything.
3. Switch to the previously recorded verified Git tag or commit.
4. Restore a database backup only when schema/data corruption requires it; follow `docs/DATA_RECOVERY.md`.
5. Install that release's pinned dependencies.
6. Start the bot and repeat the smoke journey.

Never use `git reset --hard` as the routine rollback procedure. Preserve the
failed state until its cause has been understood.
