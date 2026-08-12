# Product Direction — Zero-Configuration Self-Guided Learning

Last updated: 2026-08-12  
Current construction release: `0.46.0-beta`  
Priorities 26–28 status: **implemented** (zero-config install, global identity, Learning Home)  
Target model: **global private learning, optional server-local community**

## Product goal

Become a zero-configuration, self-guided investing education platform that works
consistently across every Discord server.

A learner should be able to:

- Install or encounter the bot anywhere
- Run `/start` without needing a server administrator
- Keep the same private learning progress across servers
- Learn without a teacher
- Receive explanations and recovery help at every step
- Continue learning when the AI provider is unavailable
- Never receive personalized financial recommendations
- Control what, if anything, becomes visible in a server

```mermaid
flowchart TD
    A["User opens bot in any server"] --> B["Global private learner account"]
    B --> C["Learning Home"]
    C --> D["Continue where I stopped"]
    C --> E["Topics to review"]
    C --> F["Explore all lessons"]
    C --> G["Decision simulation"]
    C --> H["Sourced research"]
    C --> I["Simulated portfolio"]

    B --> J["Optional server membership"]
    J --> K["Private by default"]
    J --> L["Opt-in learning leaderboard"]
    J --> M["Server-local participation only"]

    D --> N["Same progress in every server"]
    E --> N
    F --> N
    G --> N
    H --> N
    I --> N
```

## Data ownership split

| Data | Scope |
| --- | --- |
| Language and accessibility preferences | Global user |
| Tutorial completion | Global user |
| Lessons and assessments | Global user |
| Topics to review | Global user |
| Learning goal | Global user |
| Simulated portfolio | Global user |
| Research feedback | Global user |
| Ranking visibility | Per server |
| Server participation | Per server |
| Public display name | Per server |
| Community leaderboard activity | Per server |
| Server configuration | Per server |

Private progress follows the learner everywhere. Server leaderboards may only
reflect participation inside that server.

## Installation and authority

- Remove the Student-role requirement from `/start`
- Gate portfolio and simulation on tutorial completion, not Discord roles
- Keep an **operator** dashboard for the bot owner only
- Give ordinary servers an optional minimal `/server-settings`
- Every server must work safely with zero configuration
- Prefer minimum Discord permissions; drop privileged members intent when unused
- Do not auto-post large welcome spam on join

## Educational quality shifts

- Rebuild the tutorial for autonomous interactive learning (~10 minutes)
- Deepen ~15 essential lessons into high-quality modules; keep others supporting
- Move lesson content out of Python into versioned structured files
- Replace simulation `correct_action` grading with a process rubric — complete
- Maintain independent English and Thai RAG corpora and evaluations — complete
- Rename fictional practice news to an unmistakable label (for example Fictional News Lab) — complete

## Privacy

- Explain that private progress follows the learner across servers
- Support global export/delete, leave-one-server without deleting progress,
  portfolio-only reset, tutorial/assessment reset, and ranking hide
- Never expose holdings, balances, reflections, confidence, research questions,
  or other-server activity in public surfaces
- Remove public simulated net-worth ranking
- Per-server learning boards stay off until a server opts in; minimum opt-in
  count before display; scores are server-local and anti-gaming (Priority 33)

## Public launch gate (Priority 34)

Independent user validation must pass before public launch:

- ≥90% core-journey completion for English beginners and Thai beginners separately
- No critical privacy, safety, accessibility, or data-isolation defects
- Owner Discord matrix covering mobile, screen readers, AI outage, expired controls,
  concurrency, database recovery, export/delete, and cross-server accounts

See `docs/PUBLIC_LAUNCH_VALIDATION.md` and `docs/validation/PRIORITY_34_RESULTS.md`.

## Production architecture (Priority 32)

PostgreSQL shared coordination via `DATABASE_URL`, background AI/RAG/chart workers,
object storage for charts, shared rate limits, event-loop offload, alerts/recovery,
and concurrency tests. Learner SQLite remains the zero-config default; migrate with
`tools/migrate_sqlite_to_postgres.py`. Details: `docs/SCALE_RELIABILITY.md`.

All external AI work stays off the Discord event loop with timeouts, retries, circuit
breaking, concurrency limits, and local fallbacks.

## Ownership

Autonomous learning does not mean abandoned operation. The bot owner still owns
security incidents, API/platform changes, citation and content corrections,
translation quality, recovery, privacy requests, abuse reports, and dependency
risk. New financial content is not fully automated without review.

See `docs/PROJECT_ROADMAP.md` for Priority 25 onward.
