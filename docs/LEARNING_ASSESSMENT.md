# Learning Assessment Contract

Version: 0.39.0-beta

The assessment system records evidence of learning without claiming that one correct
answer proves mastery. It uses four honest states:

- **Introduced** — the learner opened the lesson.
- **Practiced** — the learner completed a full question-and-reflection session.
- **Demonstrated** — one session contained at least three questions, at least 75%
  correct answers, correct applied evidence, a written reflection, and—when
  transfer/numerical/document items were asked—at least one of those correct.
- **Needs review** — recall was weak or a scheduled later review is now due.

“Demonstrated” is evidence from a specific activity, not a permanent claim of mastery.
A later weak or overdue review can move the current state to Needs review, but it never
removes completion, prior evidence, or XP.

## Lesson practice

Supporting lessons keep a bilingual four-question bank. Core modules use a unique
six-question bank spanning:

1. concept explanation;
2. key-term check;
3. numerical reasoning;
4. document-based reading;
5. applied decision; and
6. transfer to an unfamiliar scenario.

Each attempt randomly draws three or four questions (by experience preference) and
independently randomizes answer order. Reviews bias toward depth kinds
(transfer/numerical/document). Before every question, the learner privately records
confidence as Not sure, Low, Medium, or High. Every answer—correct or
incorrect—receives an explanation specific to the selected option. Incorrect answers
never block the rest of the session. The learner may leave an unfinished practice at
any question without completion, XP, or an assessment-state penalty, then choose
another lesson.

After the final answer, the learner completes a private “What changed your mind?”
reflection. “Nothing changed” is acceptable when the learner explains which evidence
confirmed the original view. A short 15-character minimum encourages an explanation
without making the reflection burdensome. Completing all questions and the reflection
marks the lesson complete regardless of whether the evidence state is Practiced,
Demonstrated, or Needs review.

## Delayed review

A successful first practice is scheduled for review after 3 days. Later successful
reviews use 7-, 14-, 30-, and 60-day intervals. After the first successful delayed
review, spacing starts from the wider end of that schedule. An unsuccessful review
becomes due again the next day. When depth items were included in a due review, at
least one must be correct for the review to pass. When a date arrives, the topic
changes to Needs review and appears in the learner's ephemeral **Topics to review**
list.

Review is unlimited. It never deducts XP, completion, or prior evidence. Existing
pre-0.37 lesson completions begin as Practiced, not Demonstrated.

## XP policy

XP emphasizes thought and application instead of button presses:

- finished first practice: 20 XP;
- first correct applied evidence: 45 XP;
- first meaningful reflection: 50 XP;
- first Demonstrated result: 60 XP;
- first successful delayed review: 60 XP;
- first Demonstrated capstone: an additional bonus from content scoring (100 XP); and
- first correct process item on the capstone: process bonus XP from content scoring.

Individual answer clicks award no XP. The existing daily learning mission may award its
separate 25 XP once per day after a complete lesson practice.

## Capstone

The optional final capstone draws five bilingual scenarios from a deeper bank that
includes transfer and numerical items plus a process-versus-outcome check. Scoring
rules live in `content/curriculum/capstone/v1.json` and require a strong score, multiple
applied successes, at least one transfer or numerical success, and a meaningful
reflection. It uses the same confidence, explanation, reflection, state,
delayed-review, and unlimited-retry rules. It is selectable at any time and does not
lock the learner's normal lesson choices.

## Privacy and owner verification

The Topics to review list is sent ephemerally. Reflection text and confidence counts are
stored in the learner's private bot record and included in personal-data export/deletion
behavior; reflection text is not shown in public rankings or profiles.

Owner-run contracts are defined in `tests/test_learning_assessment.py`,
`tests/test_curriculum.py`, and `tests/test_user_journeys.py`. They were not executed
during construction at the owner's request.
