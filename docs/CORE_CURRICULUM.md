# Core Curriculum Contract

Version: 0.39.0-beta (content files 1.1.0)

The bot contains 45 bilingual beginner lessons arranged into six browsing groups:

1. Foundation — 7 lessons
2. Investment building blocks — 8 lessons
3. Portfolio skills — 7 lessons
4. Company evaluation — 9 lessons
5. Risk and behavior — 10 lessons
6. Advanced readiness — 4 lessons

Fifteen of those lessons are **core modules**. They carry deeper bodies (including an
“explain in your own words” prompt), unique six-item banks with concept, term,
applied, numerical, document, and transfer questions, and stricter demonstration
rules when depth items appear. The remaining lessons stay as supporting four-item
banks.

Lesson bodies and banks live under `content/curriculum/` (manifest, modules, and
capstone). Runtime code loads them through `bot/Curriculum_Loader.py` with schema
migration hooks so content versions can advance without rewriting learner progress.
`bot/Curriculum.py` only exposes the loaded catalog and helpers.

The group selector exists only because a Discord select menu supports at most 25
options and a 45-lesson flat menu would be invalid. A group is not a level,
prerequisite, recommendation, assignment, or unlock condition. A learner may open any
group and select any lesson immediately after tutorial completion.
Every lesson view also has a Back to curriculum control, so opening a lesson does not
commit the learner to completing it before choosing something else.

## Lesson standard

Every active lesson provides, separately in English and Thai:

- a specific objective;
- a concept and practical application explanation;
- a decision check explaining how the concept changes behavior;
- key-term definitions;
- a randomized question bank with option-specific explanations; and
- a visible reminder that replaying is allowed and lesson order is optional.

Core modules additionally require beginners to explain the idea in their own words and
practice transfer to unfamiliar scenarios.

Completing a full practice and reflection records lesson completion;
Demonstrated understanding is tracked separately. An incorrect answer is retryable and
does not permanently restrict the learner. Existing completed-lesson
numbers, XP, and attempts remain stored; expanding the total does not delete or rewrite
prior progress. The original seven numbered completion slots point to documented
semantic successors in the new catalog (basics, evidence quality, measurement, risk,
diversification, behavior, and portfolio planning) rather than being relabeled as seven
unrelated topics.

## Purpose markers

Optional learning purposes continue to mark related lessons. They never filter out,
lock, reorder, or automatically open a lesson. A purpose may be changed or removed at
any time without changing completed lessons. “Continue where I stopped” opens only the
last lesson the learner personally selected and is not described as a recommendation.

## Deferred mechanics

The final group explains readiness, complexity, and reasons to decline advanced tools.
It does not implement leverage, margin, options, short selling, or cryptocurrency. Those
mechanics remain postponed until the beginner learning system has been validated.

## Owner-run verification

The automated contract definitions are in `tests/test_curriculum.py`, but they are not
executed during construction at the project owner's request. The Discord release check
should confirm every group and lesson in both languages on desktop and mobile.
