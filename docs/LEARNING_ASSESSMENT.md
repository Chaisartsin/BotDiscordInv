# Learning Assessment Contract

Version: 0.38.0-beta

The assessment system records evidence of learning without claiming that one correct
answer proves mastery. It uses four honest states:

- **Introduced** — the learner opened the lesson.
- **Practiced** — the learner completed a full question-and-reflection session.
- **Demonstrated** — one session contained at least three questions, at least 75%
  correct answers, a correct applied scenario, and a written reflection.
- **Needs review** — recall was weak or a scheduled later review is now due.

“Demonstrated” is evidence from a specific activity, not a permanent claim of mastery.
A later weak or overdue review can move the current state to Needs review, but it never
removes completion, prior evidence, or XP.

## Lesson practice

Every one of the 45 lessons has a bilingual bank of four questions:

1. a concept explanation;
2. an applied decision;
3. a key-term check; and
4. an applied fictional scenario.

Each attempt randomly draws three questions and independently randomizes answer order.
Before every question, the learner privately records confidence as Not sure, Low,
Medium, or High. Every answer—correct or incorrect—receives an explanation specific to
the selected option. The result compares correct answers with the selected confidence
levels so confidence is useful evidence rather than decoration. Incorrect answers never
block the rest of the session.
The learner may leave an unfinished practice at any question without completion, XP,
or an assessment-state penalty, then choose another lesson.

After the final answer, the learner completes a private “What changed your mind?”
reflection. “Nothing changed” is acceptable when the learner explains which evidence
confirmed the original view. A short 15-character minimum encourages an explanation
without making the reflection burdensome. Completing all questions and the reflection marks the
lesson complete regardless of whether the evidence state is Practiced, Demonstrated,
or Needs review.

## Delayed review

A successful first practice is scheduled for review after 3 days. Later successful
reviews use 7-, 14-, and 30-day intervals. An unsuccessful review becomes due again the
next day. When a date arrives, the topic changes to Needs review and appears in the
learner's ephemeral **Topics to review** list.

Review is unlimited. It never deducts XP, completion, or prior evidence. Existing
pre-0.37 lesson completions begin as Practiced, not Demonstrated.

## XP policy

XP emphasizes thought and application instead of button presses:

- finished first practice: 20 XP;
- first correct applied evidence: 45 XP;
- first meaningful reflection: 50 XP;
- first Demonstrated result: 60 XP;
- first successful delayed review: 60 XP; and
- first Demonstrated capstone: an additional 100 XP.

Individual answer clicks award no XP. The existing daily learning mission may award its
separate 25 XP once per day after a complete lesson practice.

## Capstone

The optional final capstone contains five bilingual applied scenarios spanning goals
and liquidity, hidden fund overlap, company quality versus price, scam recognition,
and decision process versus outcome. It uses the same confidence, explanation,
reflection, state, delayed-review, and unlimited-retry rules. It is selectable at any
time and does not lock the learner's normal lesson choices.

## Privacy and owner verification

The Topics to review list is sent ephemerally. Reflection text and confidence counts are
stored in the learner's private bot record and included in personal-data export/deletion
behavior; reflection text is not shown in public rankings or profiles.

Owner-run contracts are defined in `tests/test_learning_assessment.py`,
`tests/test_curriculum.py`, and `tests/test_user_journeys.py`. They were not executed
during construction at the owner's request.
