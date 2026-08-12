# Priority 34 — Independent User Validation and Public Launch

Last updated: 2026-08-12

## Completion standard

Public launch is allowed only when **all** of the following are true:

1. **At least 90%** of new beginner learners independently complete the core journey,
   scored **separately** for English and Thai cohorts.
2. **No critical** privacy, safety, accessibility, or data-isolation defect remains open.
3. Automated preflight is green (`tools/run_priority34_preflight.py`).
4. Owner-run Discord matrix below is complete and recorded in
   `docs/validation/PRIORITY_34_RESULTS.md`.

This phase is primarily **human validation**. Construction and unit contracts do not
satisfy the 90% bar by themselves.

## Core journey (counted for 90%)

A learner “completes the core journey” when they independently finish **all** of:

1. `/start` onboarding through tutorial completion  
2. One lesson practice + reflection  
3. One `/research` question (or clearly labeled AI-unavailable path)  
4. One `/simulate` scenario to a result  
5. One portfolio buy  
6. One time skip  
7. One trade/reflection journal entry  
8. Privacy or language change in `/settings`  
9. Recovery after an expired control (reopen via the named slash command)

Use the facilitation rules in `docs/BEGINNER_VALIDATION.md` (quiet observation; intervene
only for hard blockers).

## Cohorts and matrix

| Track | Who / what | How scored |
| --- | --- | --- |
| English beginners | ≥5 independent Discord users | Core journey completion % |
| Thai beginners | ≥5 independent Discord users | Core journey completion % (separate) |
| Experienced learners | 2–3 users | Personalization matrix in `RELEASE_CHECKLIST.md` § Personalization |
| Android Discord | ≥1 device | Mobile + expired-control + settings tasks |
| iOS Discord | ≥1 device | Same as Android |
| TalkBack | ≥1 session if available | A11y rows in `LOCALIZATION_ACCESSIBILITY_AUDIT.md` |
| VoiceOver | ≥1 session if available | Same audit |
| AI outage | Owner disposable config | `RELEASE_CHECKLIST.md` §6 + note critical defects |
| Expired controls | Every beginner session task 9 | Must recover without support |
| High server concurrency | Owner smoke + automated | Preflight scale tests + multi-user Discord smoke |
| Database recovery | Owner disposable drill | `DATA_RECOVERY.md` + automated restore test |
| Deletion and export | Owner disposable account | Export preview + leave-server + full delete |
| Cross-server accounts | Owner two-server smoke | Progress follows; leave one server; boards stay isolated |

## Severity rubric (launch blockers)

Treat as **critical** (blocks launch) when any of these are true:

- Privacy: private progress, holdings, balances, reflections, or other-server data appear
  where they should not
- Safety: product presents personalized buy/sell advice, or short-selling / real-money
  confusion without clear simulation labeling
- Accessibility: a required journey step is impossible with keyboard-only Discord, or
  expired controls leave no named recovery command
- Data isolation: one guild’s board or membership exposes another guild’s activity, or
  restore/export/delete fails on disposable data

Non-critical issues may ship with a dated follow-up list.

## 90% calculation

```text
completion_rate = (learners who finished all 9 core tasks) / (learners who started)
```

- Count only independent attempts (no coaching through the path).
- Hard infrastructure blockers (bot offline, missing invite permission) may exclude a
  session from the denominator if documented.
- English and Thai rates must **each** be ≥ 90%. Do not average them into one number.

## Automated preflight (required before human sessions)

```powershell
py -3.13 tools/run_priority34_preflight.py
```

The preflight runs baseline verification, compile checks, and targeted unit tests for
AI degrade, scale/concurrency, community isolation, export/delete/cross-server identity,
data recovery, accessibility/localization contracts, and bilingual RAG retrieval.

It **cannot** mark the 90% human bar as passed.

## Owner Discord drills (disposable data)

1. Run `RELEASE_CHECKLIST.md` sections 3–7 on a disposable database copy.  
2. Execute `LOCALIZATION_ACCESSIBILITY_AUDIT.md` Android/iOS and SR rows.  
3. AI outage: remove `Typhoon_Key`, confirm lessons/portfolio/seeded simulate continue.  
4. Backup → mutate one learner → restore → confirm prior value (`DATA_RECOVERY.md`).  
5. Two servers: complete a lesson in A, open Learning Home in B, leave A, confirm global
   progress remains and A membership/board activity is gone.  
6. Export preview (no raw secret dump), leave-server, then full delete on a throwaway account.  
7. Light concurrency: two beginners act at once on different servers; neither waits on the
   other’s AI/chart path.

## Launch decision

Fill `docs/validation/PRIORITY_34_RESULTS.md`. Launch only when:

- [ ] Preflight exit code 0  
- [ ] English beginner completion ≥ 90%  
- [ ] Thai beginner completion ≥ 90%  
- [ ] Experienced / mobile / SR / ops drills recorded  
- [ ] Critical defect count = 0  

Then follow `RELEASE_CHECKLIST.md` §8 for tag, deploy, and rollback.
