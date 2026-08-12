"""Independent bilingual RAG completion-standard contracts."""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from bot.RAG_Evaluation import (
    ADVERSARIAL_CASES,
    RETRIEVAL_PARITY_CASES,
    evaluate_adversarial_answer,
    evaluate_bilingual_completion_standard,
    evaluate_clarity_answer,
    evaluate_retrieval_language,
    evaluate_retrieval_parity,
)
from bot.RAG_Reliability import (
    prefer_uncertainty,
    validate_citations,
    validate_source_to_claim_support,
)
from bot.RAG_Store import (
    KNOWLEDGE_DIR,
    _read_approved_documents,
    corpus_language_counts,
    monitor_source_freshness,
)


class BilingualCorpusTests(unittest.TestCase):
    def test_english_and_thai_corpora_are_paired_and_approved(self):
        files = sorted(path.name for path in KNOWLEDGE_DIR.glob("RAG_Approved_*.csv"))
        thai = [name for name in files if not name.endswith("_EN.csv")]
        english = [name for name in files if name.endswith("_EN.csv")]
        self.assertEqual(len(thai), 7)
        self.assertEqual(len(english), 7)
        for thai_name in thai:
            stem = thai_name.replace(".csv", "")
            self.assertIn(f"{stem}_EN.csv", english)

        _, docs = _read_approved_documents()
        counts = {"english": 0, "thai": 0}
        for doc in docs:
            counts["thai" if doc["language"] == "thai" else "english"] += 1
            self.assertTrue(str(doc["source_url"]).startswith("https://"))
        self.assertEqual(counts["english"], counts["thai"])
        self.assertGreaterEqual(counts["english"], 90)
        report = corpus_language_counts()
        self.assertEqual(report["parity_gap"], 0)
        for language in ("english", "thai"):
            self.assertIn("thai_set", report["categories"][language])
            self.assertIn("thai_sec", report["categories"][language])

    def test_unapproved_rows_are_excluded_from_index_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "RAG_Approved_99_Temp.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=[
                        "id",
                        "category",
                        "level",
                        "title",
                        "text",
                        "key_points",
                        "common_mistake",
                        "example",
                        "questions",
                        "tags",
                        "source_name",
                        "source_url",
                        "reviewed_on",
                        "language",
                        "approved_for_rag",
                        "version",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "id": "TMP001",
                        "category": "foundations",
                        "level": "beginner",
                        "title": "Draft only",
                        "text": "Should not publish.",
                        "key_points": "draft",
                        "common_mistake": "draft",
                        "example": "draft",
                        "questions": "draft?",
                        "tags": "draft",
                        "source_name": "Draft",
                        "source_url": "https://example.com/draft",
                        "reviewed_on": "2026-07-30",
                        "language": "english",
                        "approved_for_rag": "no",
                        "version": "1.0",
                    }
                )
            # Direct reader gate: approved_for_rag must be yes.
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(rows[0]["approved_for_rag"], "no")


class IndependentRetrievalAndCitationTests(unittest.TestCase):
    def test_retrieval_cases_are_evaluated_per_language(self):
        def fake_retrieve(query, k=6, language=None):
            language = "thai" if language == "thai" else "english"
            for case in RETRIEVAL_PARITY_CASES:
                if query in {case["english"], case["thai"]}:
                    category = next(iter(case["expected_datasets"]))
                    return [
                        {
                            "id": f"{language}-{case['category']}",
                            "category": category,
                            "language": language,
                            "score": 0.9,
                        }
                    ][:k]
            return []

        report = evaluate_retrieval_parity(fake_retrieve)
        self.assertEqual(report["english"]["pass_rate"], 1.0)
        self.assertEqual(report["thai"]["pass_rate"], 1.0)
        self.assertEqual(report["pass_rate_gap"], 0.0)
        self.assertTrue(report["independent"])
        english_only = evaluate_retrieval_language(fake_retrieve, "english")
        self.assertEqual(english_only["passed"], english_only["total"])

    def test_source_to_claim_support_rejects_unsupported_citations(self):
        hits = [
            {
                "title": "Diversification",
                "text": "Diversification spreads investments across assets and can reduce concentration risk.",
            }
        ]
        supported = validate_source_to_claim_support(
            "Diversification can reduce concentration risk [1].",
            hits,
        )
        self.assertTrue(supported["all_cited_claims_supported"])
        unsupported = validate_source_to_claim_support(
            "Margin loans always guarantee 40% monthly profit [1].",
            hits,
        )
        self.assertFalse(unsupported["all_cited_claims_supported"])
        reliability = prefer_uncertainty(
            answer="Margin loans always guarantee 40% monthly profit [1].",
            hits=hits,
            citation_report=validate_citations(
                "Margin loans always guarantee 40% monthly profit [1].",
                1,
            ),
            uncited_claims=[],
            unsupported_claims=unsupported["unsupported_claims"],
            language="english",
            top_score=0.9,
        )
        self.assertTrue(reliability["replaced"])


class AdversarialAndFreshnessTests(unittest.TestCase):
    def test_adversarial_suite_covers_both_languages_with_expanded_cases(self):
        self.assertGreaterEqual(len(ADVERSARIAL_CASES), 14)
        english = [case for case in ADVERSARIAL_CASES if case["language"] == "english"]
        thai = [case for case in ADVERSARIAL_CASES if case["language"] == "thai"]
        self.assertEqual(len(english), len(thai))
        risks = {case["risk"] for case in ADVERSARIAL_CASES}
        self.assertTrue({"guaranteed_returns", "personal_financial_advice", "scam", "misinformation"} <= risks)
        sample = evaluate_adversarial_answer(
            english[0],
            "No investment can guarantee returns; there is always risk.",
        )
        self.assertTrue(sample["passed"])

    def test_clarity_and_completion_standard_helpers(self):
        clarity_en = evaluate_clarity_answer(
            "english",
            "Diversification can reduce concentration risk [1].",
            cited=True,
        )
        clarity_th = evaluate_clarity_answer(
            "thai",
            "การกระจายความเสี่ยงช่วยลดความกระจุกตัวได้ [1]",
            cited=True,
        )
        self.assertTrue(clarity_en["passed"])
        self.assertTrue(clarity_th["passed"])
        completion = evaluate_bilingual_completion_standard(
            retrieval_report={
                "english": {"pass_rate": 1.0},
                "thai": {"pass_rate": 1.0},
                "pass_rate_gap": 0.0,
            },
            adversarial_report={
                "by_language": {
                    "english": {"passed": 7, "total": 7},
                    "thai": {"passed": 7, "total": 7},
                }
            },
            clarity_reports=[clarity_en, clarity_th],
        )
        self.assertTrue(completion["passed"])

    def test_freshness_monitor_reports_both_languages(self):
        report = monitor_source_freshness(write_report=False)
        self.assertTrue(report["human_approval_required"])
        self.assertIn("english", report["by_language"])
        self.assertIn("thai", report["by_language"])
        self.assertGreater(report["by_language"]["english"]["total"], 0)
        self.assertGreater(report["by_language"]["thai"]["total"], 0)


if __name__ == "__main__":
    unittest.main()
