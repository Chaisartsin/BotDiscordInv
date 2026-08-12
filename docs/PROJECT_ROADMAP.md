# Invest Learning Bot — Roadmap to v1.0

Last updated: 2026-08-12
Current construction release: 0.46.0-beta — Feature Freeze / Priority 25 baseline
Product direction: global private learning, optional server-local community
(`docs/PRODUCT_DIRECTION.md`)

## Product Goal

Build a zero-configuration, self-guided Discord investing education platform that
works the same way in every server: private progress follows the learner, community
features stay optional and local, and no personalized financial recommendations are
given.

## Product Principles

- Education and decision quality matter more than simulated profit.
- All assets, prices, money, news, and outcomes are clearly identified as simulated.
- Important calculations remain deterministic and testable; AI supports explanations.
- Users choose what to learn, with optional guidance rather than forced recommendations.
- Interfaces use progressive disclosure and avoid adding unnecessary slash commands.
- Replies remain private by default, with English as the default and Thai as an option.
- Private learning does not require teachers, Student roles, or server-admin setup.
- Server owners are not responsible for learner management or knowledge maintenance.
- The bot owner still owns security, recovery, content corrections, and privacy requests.

## Stable Beta Baseline

- [x] Ten-command interface: `/start`, `/help`, `/about`, `/settings`, `/learn`,
  `/research`, `/portfolio`, `/simulate`, `/profile`, and `/dashboard`
- [x] Student-role onboarding gate and five-page beginner introduction
- [x] Self-selected lessons, quizzes, glossary, XP, missions, and achievements
- [x] Grounded English/Thai RAG assistant using approved educational datasets
- [x] Five-day simulation with fictional companies, fees, slippage, and uncertainty
- [x] Persistent paper portfolio with fractional trading and a trade journal
- [x] Twenty-one simulated market listings, shown seven per page
- [x] Per-user market clock with 1-day, 1-week, 1-month, and 3-month time skips
- [x] Portfolio risk, concentration, diversification, and P&L explanations
- [x] English/Thai, reading-detail, chart, text-only, and privacy preferences
- [x] File-gated administrator dashboard, student controls, confirmations, and audit log
- [x] Private information guides on the five most complex command hubs

## Phase 1 — Automated Beta and Feedback (Complete)

Goal: exercise complete beginner journeys, collect future in-server feedback, and
identify correctness or reliability problems before adding more complexity.

- [x] Add a private Feedback button to `/help`
- [x] Collect the command/area, written feedback, and an optional ease rating
- [x] Tell users that their Discord account and server are recorded for beta follow-up
- [x] Store feedback locally with timestamps and unique report IDs
- [x] Add a server-filtered beta report to the file-authorized `/dashboard`
- [x] Add automated storage, privacy, localization, and interface tests
- [x] Add an optional first-simulation survey
- [x] Add safe interaction-error IDs that users can include in feedback
- [x] Run ten automated beginner personas: five English and five Thai
- [x] Cover private/public, visual/text-only, simple/standard, and the historical Buy/Sell/Hold paths (short-selling path superseded in v0.35.0-beta)
- [x] Exercise start, lesson, RAG research, simulation, fractional buy, and time skip
- [x] Record automated findings and prioritize the next work
- [x] Fix the transient Windows CSV replacement lock discovered by the persona run
- [x] Explicitly defer human comprehension testing because testers are unavailable

Automated exit criteria met: ten isolated personas completed onboarding, preferences,
one lesson, one grounded research question, one seeded simulation, and one portfolio
trade with a time skip. Results and limitations are recorded in `BETA_TEST_REPORT.md`.
This verifies behavior, not whether real beginners understand every explanation.

## Phase 2 — Data Safety and Server Separation (Complete)

Goal: make learner records safe enough for multiple active servers.

- [x] Replace the shared user CSV with a transactional SQLite store
- [x] Key learner state by Discord server ID and user ID
- [x] Prevent duplicate interaction submissions from processing twice
- [x] Add schema migrations with rollback-safe tests
- [x] Add automatic backups and a tested restore procedure
- [x] Add personal-data export and deletion
- [x] Define retention rules for inactive accounts, feedback, and audit logs
- [x] Rate-limit AI requests and expensive administrator operations

Exit criteria met: 80 concurrent balance changes and 20 concurrent trades completed
without lost or mixed updates; duplicate delivery was rejected; a verified backup
restored the expected learner state. Details are in `PHASE2_TEST_REPORT.md`.

## Phase 3 — Educational Reflection

Goal: teach users to evaluate their process instead of judging decisions only by profit.

- [x] Compare every completed trade with its original reason and risk plan
- [x] Ask what changed: price, evidence, news, risk, or emotion
- [x] Explain good decisions that lost money and weak decisions that made money
- [x] Detect common beginner misconceptions and link to the relevant lesson
- [x] Add a private “What I learned” trade summary
- [x] Reward preparation, reflection, and risk control with Learning XP

Exit criteria: a learner can explain why a result occurred and how their decision
process could improve, regardless of whether the trade was profitable.

Exit criteria met: the journal now supports a private post-sale reflection, compares
the original plan with the exit, detects five beginner misconception groups, links to
a relevant curriculum lesson, and awards one-time process XP. Automated scenarios verified
both a strong decision that lost and a weak decision that profited.

## Phase 4 — Market Realism v2

Goal: model relationships beginners need to understand without becoming a trading game.

- [x] Add market regimes: growth, recession, inflation, panic, and recovery
- [x] Add sector and market correlations alongside company-specific events
- [x] Add dividends, cash interest, and stock splits with transparent accounting
- [x] Add a fictional broad-market benchmark
- [x] Explain drawdown, volatility, risk-adjusted return, and inflation-adjusted results
- [x] Add reproducible scenario seeds for classroom exercises and debugging

Exit criteria: diversification, systematic risk, company risk, fees, and income can be
observed and explained in deterministic tests.

Exit criteria met: the persistent portfolio now follows a deterministic market path with
five conditions, shared market and sector factors, separate company events, cash income,
value-neutral splits, a fictional broad-market benchmark, and path-risk explanations.
The optional classroom seed reproduces the scenario, core news, graph, and five-day
outcome without locking unseeded learners into a fixed exercise.

### Better Portfolio Analysis extension (Complete)

- [x] Reconcile price movement, fees, spread, slippage, dividends, cash interest,
  realized sales, and remaining unrealized positions
- [x] Show every result in simulated money and percentages
- [x] Summarize allocation by sector and asset type
- [x] Stress the largest company holding at -10%, -25%, and -50%
- [x] Warn when differently named holdings share the same behaviour factor
- [x] Compare daily and monthly portfolio results with the fictional broad benchmark
- [x] Generate an optional on-demand calendar-month portfolio statement

Existing positions migrate to a reconciled opening price basis because historical fee
components cannot be reconstructed. New trades retain mid-price, commission, spread,
slippage, realized basis, and activity details so subsequent attribution ties exactly.
Monthly activity tracking begins from the migrated portfolio date and statements state
when only partial-month coverage is available.

## Phase 5 — Learning-First Progress and Community

Goal: motivate safe learning without rewarding reckless concentration.

- [x] Make learning progress and decision quality the primary leaderboard measures
- [x] Make simulated net-worth ranking optional
- [x] Let users opt out of server rankings
- [x] Add optional goals without locking or recommending lessons
- [x] Add a neutral “Continue where I stopped” action
- [x] Avoid streak punishment and public financial-behaviour exposure

Optional learning purposes shipped in v0.27.0-beta. Learners can select, change, or
remove a purpose at any time; related lessons receive a marker while every lesson
remains directly selectable. The neutral resume action reopens only the unfinished
lesson the learner previously chose.

The v0.30.0-beta leaderboard ranks learning progress first and provides separate views
for lesson completion, reflection quality, risk planning, diversification, and
consistent participation. Profit, return, win rate, and net worth never enter a
learning score. Concentration and shared-behaviour exposure can only reduce the
diversification component; they cannot be offset by a temporary gain. Simulated net
worth remains an explicitly optional entertainment view. Every learner can hide from
or return to all public rankings at any time through `/settings`; hidden learners can
still see their own private result. Participation counts completed learning activity
without a streak-loss penalty.

Exit criteria: the main progress system cannot be won simply by taking the most risk.

Exit criteria met: learning quality determines the primary rank, financial outcomes
are isolated from every education score, concentration is penalized instead of
rewarded, and public visibility remains learner-controlled.

## Phase 6 — RAG Quality and Knowledge Governance

Goal: keep research answers grounded, current, readable, and measurable.

- [x] Version every knowledge row and record its review date
- [x] Validate citation links and flag stale sources
- [x] Record unanswered topics without saving unnecessary question content
- [x] Add helpful, unclear, and incorrect answer feedback
- [x] Report weak retrieval categories to file-authorized admins
- [x] Add English/Thai retrieval parity tests
- [x] Add scam, guarantee, misinformation, and personal-advice safety evaluations
- [x] Keep simulated AI news visually separate from sourced educational material

Exit criteria: each supported answer is traceable to reviewed evidence, and unsupported
questions fail safely in both languages.

The v0.31.0-beta governance layer assigns version 1.0 and an ISO review date to all 96
approved entries. Review age and citation checks flag outdated, broken, restricted, or
temporarily unavailable sources; outdated material is excluded from generated answers.
Each query is categorized and logged only as anonymous retrieval measurements—question
and answer text are not retained. Owner-only answer controls collect helpful, unclear,
or incorrect ratings, while File Admins receive server-scoped weak-area, unanswered-topic,
English/Thai, feedback, review, and citation summaries. The reusable evaluation suite
defines separate English and Thai retrieval cases plus adversarial scam, guaranteed-return,
misinformation, and personal-advice prompts. The v0.39.1 stabilization pass executed the
local retrieval cases at 8/8 in each language; live adversarial AI-provider calls remain
an owner-run release check.

## Phase 7 — Classroom and Teacher Tools

Goal: support structured education without giving teachers unnecessary financial access.

- [ ] Create server-local classes or cohorts
- [ ] Let teachers assign a lesson or shared seeded scenario
- [ ] Show anonymized class-level misconceptions and completion measures
- [ ] Export learning reports without simulated balances by default
- [ ] Add post-scenario discussion prompts

Exit criteria: a teacher can run and review a shared exercise while individual learner
responses and financial simulations remain appropriately private.

## Phase 8 — Accessibility, Localization, and UX Audit

Goal: make every supported path understandable on desktop, mobile, and text-only views.

- [x] Add a centralized English/Thai catalog for shared audited interface copy
- [x] Localize profile, leaderboard, dashboard, access-error, and confirmation surfaces
- [ ] Run the owner-led English/Thai mobile Discord matrix
- [x] Add recovery actions for expired views and failed interactions
- [x] Provide and statically audit an equivalent text explanation for every graph
- [x] Add labelled-action and emoji-only checks for controls and status meaning
- [ ] Run the owner-led TalkBack/VoiceOver navigation audit

Exit criteria: the complete beginner journey passes in English, Thai, and text-only mode.

Implementation note: v0.32.0-beta adds the shared localization catalog, one-column mobile
layouts for the profile and administrator learning dashboard, retained-message timeout
recovery, text chart alternatives, plain-language formula explanations, and the read-only
`tools/run_accessibility_audit.py` checker. The mobile and screen-reader rows remain open
because the project owner requested that testing not be executed during construction.

## Phase 9 — Architecture and Release Engineering

Goal: make the codebase maintainable and observable before v1.0.

- [x] Split `bot/Main.py` into commands, views, localization, permissions, portfolio,
  simulation, administration, and error-handling modules
- [x] Add global structured error handling with safe user-facing IDs
- [x] Add complete user-journey integration tests
- [x] Pin dependencies and validate configuration at startup
- [x] Add an administrator health screen
- [x] Document installation, permissions, backup, restore, and upgrade procedures

Exit criteria: a clean installation can be configured, tested, monitored, upgraded, and
restored using documented steps.

Implementation note: v0.33.0-beta turns `Main.py` into the composition root for focused
command, view/modal, localization, permission, portfolio, simulation, administration,
configuration, and error-handling services. It adds a central translator, lazy AI-client
startup, configuration validation, exact dependency pins, privacy-safe structured logs,
a private administrator health screen, and full-journey and migration suites. Those suites
were added without execution in v0.33.0-beta and passed during the v0.39.1 stabilization pass.

## Deliberately Deferred

- Real-money brokerage connections or deposits
- Personalized investment recommendations or trading signals
- Margin, leverage, options, cryptocurrency mechanics, and other advanced derivatives
- AI-generated arithmetic that normal code can calculate reliably
- New slash commands when an existing hub can hold the feature clearly
- Public sharing of private learner behaviour by default

## Current Construction Checklist

- [x] Define the roadmap and phase exit criteria
- [x] Build the private beta feedback storage layer
- [x] Add localized feedback collection to `/help`
- [x] Add the server-filtered admin beta report to `/dashboard`
- [x] Add and run feedback regression tests
- [x] Add the optional first-simulation survey
- [x] Add private redacted error IDs for commands, controls, and forms
- [x] Run ten automated English/Thai beginner journeys
- [x] Document findings and fix the discovered Windows CSV lock
- [x] Restore private local Git version control with secrets and learner data ignored
- [x] Migrate learner storage to versioned SQLite while preserving the source CSV
- [x] Separate each learner account by Discord server and user ID
- [x] Make portfolio buys and sells one serialized storage operation
- [x] Add persistent duplicate-delivery protection and rate limits
- [x] Add daily verified backups and a tested restore path
- [x] Add private personal-data export and confirmed deletion to `/settings`
- [x] Apply inactive-account, feedback, error, admin-audit, and backup retention
- [x] Run the Phase 2 concurrency, isolation, migration, backup, and privacy tests
- [x] Document recovery and retention in `DATA_RECOVERY.md`
- [x] Complete Phase 3 trade reflection and process-based simulation guidance
- [x] Complete and verify Phase 4 Market Realism v2
- [x] Complete and verify the Better Portfolio Analysis extension
- [x] Complete and verify the Phase 5 learning-first leaderboard and ranking privacy
- [x] Complete the Phase 6 RAG governance implementation and evaluation definitions
- [ ] Run the owner-led live adversarial RAG evaluation suite
- [x] Supersede the unrestarted v0.31.0-beta build with v0.32.0-beta
- [x] Complete the Phase 8 localization and accessibility implementation
- [ ] Run the owner-led English/Thai mobile and screen-reader audit
- [x] Supersede the unrestarted v0.32.0-beta build with v0.33.0-beta
- [x] Remove the interrupted Priority 10 classroom/cohort implementation
- [x] Complete the Priority 11 technical restructuring implementation
- [x] Run the Priority 11 journey and migration suites
- [x] Complete the Priority 12 repair and stabilization implementation
- [x] Add a read-only static release audit and repeatable release/rollback checklist
- [x] Allow `/help`, `/about`, and `/settings` before Student-role enrollment
- [x] Keep learning, portfolio trading, and simulation behind tutorial completion
- [x] Add bounded operational logs and graceful AI-degraded operation
- [x] Rebuild onboarding as nine bilingual understanding stages
- [x] Add guided misinformation practice and a retry-friendly three-question checkpoint
- [x] Persist onboarding only after demonstrated checkpoint understanding
- [x] Replace scenario short selling with Stay in Cash and Need More Information
- [x] Reject short selling in the beginner engine and keep portfolio sales ownership-only
- [x] Add tutorial contract documentation and owner-run regression definitions
- [x] Expand the core curriculum to 45 bilingual beginner lessons in six groups
- [x] Keep groups organizational and every lesson directly selectable
- [x] Add group-aware progress, learning-purpose markers, and bilingual glossary content
- [x] Add curriculum contract documentation and owner-run regression definitions
- [x] Replace single-answer lesson completion with randomized three-question practice
- [x] Add option-specific feedback, applied scenarios, confidence ratings, and reflections
- [x] Separate lesson completion from Introduced, Practiced, Demonstrated, and Needs review states
- [x] Add delayed review schedules and a private Topics to review list
- [x] Add a five-scenario bilingual capstone with unlimited review
- [x] Weight assessment XP toward reflection and application rather than clicks
- [x] Add assessment contracts and owner-run journey definitions
- [x] Replace silent cross-language content fallback with explicit development markers
- [x] Centralize missions, achievements, assessment controls, learning goals, research/trade modals, and slash-command descriptions
- [x] Add Discord command-description localization for Thai clients
- [x] Add structured lesson, tutorial, goal, placeholder, and Discord-length reporting
- [x] Add a developer localization report and owner-run completeness contracts
- [x] Centralize beginner, some-experience, experienced, simple-reading, and standard-reading presentation policy
- [x] Apply personalized depth to tutorial, lessons, simulations, portfolio reports, RAG answers, profiles, dashboards, and formulas
- [x] Add guided beginner examples and confirmations without locking features or making recommendations
- [x] Add deeper experienced metrics, ambiguity, evidence comparison, and evaluation prompts
- [x] Keep short selling disabled and portfolio sales ownership-only in every mode
- [ ] Run the owner-led Priority 12 release checklist
- [ ] Run the owner-led Priority 13 tutorial and scenario checks
- [ ] Run the owner-led Priority 14 curriculum checks
- [ ] Run the owner-led Priority 15 assessment checks
- [ ] Run the owner-led Priority 16 localization report and client audit
- [ ] Run the owner-led Priority 17 personalization matrix
- [x] Complete Priority 18 simulation learning simplification
- [x] Complete Priority 19 RAG reliability strengthening
- [x] Complete Priority 20 accessibility and mobile UX journey
- [x] Complete Priority 21 privacy and security communication
- [x] Complete Priority 22 restructuring foundations (settings command path + packages)
- [x] Complete Priority 23 privacy-safe learning analytics
- [x] Publish Priority 24 beginner validation protocol
- [x] Freeze v0.46.0-beta construction package (lockfile, event-loop AI offload, English RAG, correct_action judgment removed)
- [x] Priority 25 — Establish a trustworthy release baseline
- [ ] Restart the bot with v0.46.0-beta
- [ ] Run the Priority 24 beginner validation sessions

### Priority 25 completion record

- [x] Commit complete v0.46 construction package (`252187c`, tag `v0.46.0-beta`)
- [x] Full transitive `requirements.lock` covering every direct pin
- [x] Automated CI workflow (`.github/workflows/ci.yml`)
- [x] Annotated release tag and rollback rehearsal without hard reset
- [x] Remove obsolete Main extraction tools/backup after verification
- [x] Record schema version 2 and migration tables in `DATABASE_SCHEMA.md`
- [x] Baseline verifier `tools/verify_release_baseline.py`

Automated package notes for the freeze: see `docs/RELEASE_V0_46.md` and
`docs/PRODUCT_DIRECTION.md`. Owner Discord checklists above remain required before
treating the release as production-ready for live learners.

## Next Construction Slice

### Priority 26 — Zero-configuration multi-server installation — Complete

Removed Student-role `/start` enrollment; dropped privileged members intent;
tutorial status gates portfolio/simulation; compact join acknowledgement;
optional `/server-settings`; installation docs in `docs/INSTALLATION.md`.

### Priority 27 — Global learner identity — Complete

Schema version 3 splits `global_learners` from `server_memberships`. Preferences,
progress, assessments, portfolio, and goals follow the user. Ranking consent stays
per server. Global export/delete and leave-one-server are supported, with safe
merge rules for existing multi-server accounts.

### Priority 28 — Autonomous Learning Home and recovery UX — Complete

Persistent tutorial resume after every stage; Learning Home hub with Continue where
I stopped, Topics to review, free lesson exploration, optional goals/markers, and
private-progress explanation; Help/Home/Simplify/Glossary recovery on key screens;
clearer expired-control recovery copy.

### Priority 29 — Interactive teacherless tutorial

Rebuild tutorial stages for autonomous learning under ~10 minutes with randomized
checkpoint bank, brief explanation prompts, targeted reteaching, and section review.

### Priority 30 — Deepen core curriculum modules — complete

Fifteen core modules deepened with unique six-kind banks (concept, term, numerical,
document, applied, transfer); lesson/capstone bodies moved to versioned
`content/curriculum/` files with schema migration hooks; delayed review spacing and
depth checks tightened; capstone scoring loaded from content (transfer/numerical +
process bonus). Remaining lessons stay supporting. Completion standard: beginners can
explain core ideas in their own words and apply them to unfamiliar scenarios.

### Priority 30b / roadmap Priority 31 — Process-based simulation assessment — complete

Removed single `correct_action` grading. Scenarios expose multiple defensible actions.
Six-part process rubric scores evidence, uncertainty, position size, information
seeking, defensible action, and reflection. Reasoning is compared with later events
without hindsight scoring. Deterministic seeds preserved. Completion standard: a good
process can score well after a loss; a weak process cannot score well merely because it
made money.

### Priority 31 — Independent bilingual research system — complete

Separate English and Thai approved corpora (96/96 rows, including SET/SEC in both
languages); language-filtered retrieval; stronger source-to-claim citation checks;
expanded adversarial evaluations; Fictional News Lab rename; automatic source-freshness
monitoring with continued human `approved_for_rag` publication gate. Completion
standard: English and Thai independently meet the same retrieval, citation, safety, and
clarity targets.

### Priority 32 — Multi-server production infrastructure

PostgreSQL shared coordination (`DATABASE_URL`), background AI/RAG/chart workers,
object storage for charts, shared rate limits, event-loop offload, automatic
alerts/recovery, and load/concurrency tests (`docs/SCALE_RELIABILITY.md`).
Completion standard: AI, chart, or one-server failure does not delay unrelated
learners or servers.

### Priority 33 — Safe community features

Private participation by default; per-server opt-in learning boards (off until
enabled); no public balances/holdings; minimum opt-in count before display;
anti-gaming server-local scores; immediate hide and leave controls
(`docs/COMMUNITY_SAFETY.md`). Completion standard: joining a server never exposes
private or cross-server learning data.

### Priority 34 — Independent user validation and public launch

Independent EN/TH beginner cohorts, experienced learners, Android/iOS,
TalkBack/VoiceOver, AI outage, expired controls, concurrency, database recovery,
deletion/export, and cross-server behavior (`docs/PUBLIC_LAUNCH_VALIDATION.md`).
Automated preflight: `tools/run_priority34_preflight.py`. Results log:
`docs/validation/PRIORITY_34_RESULTS.md`. Completion standard: ≥90% of new learners
independently complete the core journey in English and Thai separately, with no
critical privacy, safety, accessibility, or data-isolation defect remaining.

Priority 24 remains the non-coding beginner session protocol (`BEGINNER_VALIDATION.md`)
used inside Priority 34. Owner-run checks remain documented in `RELEASE_CHECKLIST.md`
and related journey docs. Options, short selling, leverage, margin, and cryptocurrency
mechanics remain deliberately postponed.
