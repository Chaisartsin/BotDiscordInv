"""Owner-run contracts for evidence-based lesson assessment."""

from __future__ import annotations

import unittest

from bot.Curriculum import LESSONS
from bot.Learning_Assessment import (
    CAPSTONE_QUESTIONS,
    CAPSTONE_SCORING,
    REVIEW_INTERVAL_DAYS,
    apply_assessment_result,
    assessment_overview,
    learning_state,
)


def answers(correct: int, total: int = 3, *, kinds: list[str] | None = None) -> list[dict]:
    payload = []
    for index in range(total):
        kind = (kinds or ["applied", "concept", "term"])[index % len(kinds or ["applied"])]
        payload.append(
            {
                "question_id": f"q-{index}",
                "correct": index < correct,
                "applied": kind in {"applied", "transfer", "numerical", "document", "process"},
                "kind": kind,
                "confidence": "medium",
            }
        )
    return payload


class LearningAssessmentContractTests(unittest.TestCase):
    def test_every_lesson_has_a_randomizable_three_to_six_question_bank(self):
        self.assertEqual(len(LESSONS), 45)
        for lesson in LESSONS:
            bank = lesson["question_bank"]
            self.assertGreaterEqual(len(bank), 3)
            self.assertLessEqual(len(bank), 6)
            self.assertTrue(any(question["applied"] for question in bank))

    def test_strong_practice_with_application_and_reflection_is_demonstrated(self):
        record, result = apply_assessment_result(
            {},
            answers(3),
            "I changed my mind after comparing the goal with the downside.",
            "2026-08-09",
        )
        self.assertTrue(result["demonstrated"])
        self.assertFalse(result["needs_review"])
        self.assertEqual(result["next_review_on"], "2026-08-12")
        self.assertGreater(
            dict(result["xp_parts"])["reflection"],
            dict(result["xp_parts"])["completed_practice"],
        )
        self.assertGreater(
            dict(result["xp_parts"])["application"],
            dict(result["xp_parts"])["completed_practice"],
        )
        self.assertEqual(learning_state(record, "2026-08-09"), "demonstrated")

    def test_core_demonstration_needs_transfer_or_numerical_when_present(self):
        record, result = apply_assessment_result(
            {},
            answers(3, kinds=["concept", "term", "transfer"]),
            "I can restate the idea and apply it to a new case.",
            "2026-08-09",
            require_depth=True,
        )
        self.assertTrue(result["demonstrated"])
        self.assertEqual(result["depth_correct"], 1)

        weak, weak_result = apply_assessment_result(
            {},
            [
                {
                    "question_id": "transfer",
                    "correct": False,
                    "applied": True,
                    "kind": "transfer",
                    "confidence": "high",
                },
                {
                    "question_id": "a",
                    "correct": True,
                    "applied": True,
                    "kind": "applied",
                    "confidence": "medium",
                },
                {
                    "question_id": "b",
                    "correct": True,
                    "applied": False,
                    "kind": "concept",
                    "confidence": "medium",
                },
            ],
            "I can restate the idea and apply it to a new case.",
            "2026-08-09",
            require_depth=True,
        )
        self.assertFalse(weak_result["demonstrated"])
        self.assertEqual(weak["depth_correct"], 0)

    def test_due_review_uses_later_date_and_never_removes_prior_evidence(self):
        first, _ = apply_assessment_result(
            {}, answers(3), "Evidence changed my view.", "2026-08-09"
        )
        self.assertEqual(learning_state(first, "2026-08-12"), "needs_review")
        reviewed, result = apply_assessment_result(
            first, answers(2), "I now check the alternative case.", "2026-08-12"
        )
        self.assertTrue(result["was_due"])
        self.assertFalse(result["needs_review"])
        self.assertTrue(reviewed["delayed_review_passed"])
        self.assertTrue(reviewed["demonstrated_at"])
        self.assertGreaterEqual(result["xp_awarded"], 0)
        # After a passed delayed review, spacing widens beyond the first 3-day slot.
        self.assertGreaterEqual(
            (
                __import__("datetime").date.fromisoformat(reviewed["next_review_on"])
                - __import__("datetime").date.fromisoformat("2026-08-12")
            ).days,
            REVIEW_INTERVAL_DAYS[2],
        )

    def test_due_review_requires_depth_when_depth_items_were_asked(self):
        first, _ = apply_assessment_result(
            {},
            answers(3, kinds=["transfer", "applied", "concept"]),
            "Evidence changed my view.",
            "2026-08-09",
        )
        failed, result = apply_assessment_result(
            first,
            [
                {
                    "question_id": "t",
                    "correct": False,
                    "applied": True,
                    "kind": "transfer",
                    "confidence": "medium",
                },
                {
                    "question_id": "a",
                    "correct": True,
                    "applied": True,
                    "kind": "applied",
                    "confidence": "medium",
                },
                {
                    "question_id": "c",
                    "correct": True,
                    "applied": False,
                    "kind": "concept",
                    "confidence": "medium",
                },
            ],
            "I now check the alternative case.",
            "2026-08-12",
        )
        self.assertTrue(result["was_due"])
        self.assertTrue(result["needs_review"])
        self.assertFalse(failed["delayed_review_passed"])

    def test_weak_attempt_completes_practice_but_marks_review_without_penalty(self):
        record, result = apply_assessment_result(
            {}, answers(1), "The explanation showed what I overlooked.", "2026-08-09"
        )
        self.assertFalse(result["demonstrated"])
        self.assertTrue(result["needs_review"])
        self.assertEqual(learning_state(record, "2026-08-09"), "needs_review")
        second, second_result = apply_assessment_result(
            record, answers(0), "I need to revisit the evidence.", "2026-08-09"
        )
        self.assertGreaterEqual(second_result["xp_awarded"], 0)
        self.assertGreaterEqual(second["sessions"], record["sessions"])

    def test_legacy_completions_are_practiced_not_mastered(self):
        overview = assessment_overview({}, [1], len(LESSONS), "2026-08-09")
        self.assertEqual(overview["states"]["1"], "practiced")
        self.assertEqual(overview["counts"]["practiced"], 1)
        self.assertNotIn("mastered", overview["counts"])

    def test_capstone_bank_supports_transfer_numerical_and_process_scoring(self):
        self.assertGreaterEqual(len(CAPSTONE_QUESTIONS), 7)
        kinds = {question.get("kind") for question in CAPSTONE_QUESTIONS}
        self.assertIn("transfer", kinds)
        self.assertIn("numerical", kinds)
        self.assertIn("process", kinds)
        for question in CAPSTONE_QUESTIONS:
            self.assertTrue(question["applied"])
            self.assertIn("english", question)
            self.assertIn("thai", question)
        self.assertGreaterEqual(
            CAPSTONE_SCORING["demonstrated_requires"]["min_transfer_or_numerical_correct"],
            1,
        )
        _, result = apply_assessment_result(
            {},
            answers(
                5,
                total=5,
                kinds=["transfer", "numerical", "applied", "process", "applied"],
            ),
            "I separate process quality from short-term luck in unfamiliar cases.",
            "2026-08-09",
            mode="capstone",
        )
        self.assertTrue(result["demonstrated"])
        self.assertGreaterEqual(result["depth_correct"], 1)
        self.assertGreaterEqual(result["process_correct"], 1)
        self.assertIn("process", dict(result["xp_parts"]))


if __name__ == "__main__":
    unittest.main()
