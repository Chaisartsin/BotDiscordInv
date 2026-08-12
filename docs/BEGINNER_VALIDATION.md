# Beginner Validation Phase (Priority 24)

This is the most important **non-coding** phase. Do not “help immediately” during
sessions. Observe where the product itself fails to explain.

Public launch also requires **Priority 34** (`docs/PUBLIC_LAUNCH_VALIDATION.md`): at
least **90%** of new beginners independently complete the core journey in **English
and Thai separately**, with no critical privacy, safety, accessibility, or
data-isolation defects. Record results in
`docs/validation/PRIORITY_34_RESULTS.md`.

## Recruit (targets)

| Cohort | Count |
| --- | ---: |
| English-speaking beginners | ~5 |
| Thai-speaking beginners | ~5 |
| Users with investing experience | 2–3 |
| Screen-reader user (TalkBack/VoiceOver), if possible | ≥1 |
| Mobile-only Discord users | several |

Consent: tell participants this is educational product research, replies may be private,
and they can stop anytime. Do not collect unnecessary personal data beyond Discord handle
needed for the session.

## Ask them to complete

1. Onboarding (`/start`, privacy summary, experience choice, tutorial)
2. One lesson
3. One research question
4. One `/simulate` scenario
5. One portfolio purchase
6. One time skip
7. One reflection
8. Privacy and language changes in `/settings`
9. Recovery from an expired button (wait for timeout, then reopen via slash command)

## Measure / note

- Where they hesitate
- What they misunderstand
- Whether they confuse investing with trading
- Whether they understand “simulated”
- Whether they understand risk terminology
- Whether they can explain a result in their own words
- Which screens feel overwhelming
- Which translations sound unnatural
- Whether each learner finished all nine core tasks (for the Priority 34 90% rate)

## Facilitation rules

- Stay quiet while they attempt the path.
- Only intervene for hard blockers (permissions, bot offline).
- After each task, ask them to explain what happened in their own words.
- Capture quotes and screen names, not simulated P&L as success.
- Run English and Thai sessions separately with matching scripts.

## Output

Produce a short validation report with:

- blockers that prevent completion
- confusing copy (EN/TH)
- accessibility or mobile failures
- recommended product fixes ordered by severity
- English and Thai core-journey completion rates

Do not declare the bot beginner-ready or public-launch-ready until Priority 24 sessions
and Priority 34 gates have recorded results.
