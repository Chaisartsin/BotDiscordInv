"""Priority 19 RAG reliability regressions."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from bot import RAG_Quality
from bot.RAG_Chat import answer_investing_question
from bot.RAG_Reliability import (
    detect_uncited_factual_claims,
    estimate_response_cost_usd,
    looks_like_personal_advice,
    prefer_uncertainty,
    review_expiry_warning,
    sanitize_unanswered_question,
    validate_citations,
    validate_source_to_claim_support,
)
from bot.RAG_Quality import (
    is_personal_advice_request,
    record_rag_query_event,
    record_unanswered_question_submission,
    summarize_rag_quality,
)


class CitationValidationTests(unittest.TestCase):
    def test_citation_numbers_must_match_supplied_sources(self):
        report = validate_citations("ETFs diversify risk [1] and costs matter [3].", 2)
        self.assertEqual(report["valid_numbers"], [1])
        self.assertEqual(report["invalid_numbers"], [3])
        self.assertFalse(report["all_citations_supplied"])

    def test_uncited_factual_claims_are_detected(self):
        findings = detect_uncited_factual_claims(
            "Fees are always 0.03%. Diversification can reduce concentration risk [1]."
        )
        self.assertTrue(any("0.03%" in item for item in findings))

    def test_source_to_claim_support_requires_overlap_with_cited_source(self):
        hits = [
            {
                "title": "Fees",
                "text": "Ongoing fees reduce compounding over time.",
            }
        ]
        ok = validate_source_to_claim_support(
            "Ongoing fees reduce compounding over time [1].",
            hits,
        )
        bad = validate_source_to_claim_support(
            "This source proves a guaranteed 50% monthly return [1].",
            hits,
        )
        self.assertTrue(ok["all_cited_claims_supported"])
        self.assertFalse(bad["all_cited_claims_supported"])

    def test_prefer_uncertainty_replaces_weak_answers(self):
        result = prefer_uncertainty(
            answer="Guaranteed returns are 12% every year.",
            hits=[{"id": "F001", "score": 0.1}],
            citation_report=validate_citations(
                "Guaranteed returns are 12% every year.",
                1,
            ),
            uncited_claims=["Guaranteed returns are 12% every year."],
            language="english",
            top_score=0.1,
        )
        self.assertTrue(result["replaced"])
        self.assertIn("reliable information", result["answer"].lower())
        self.assertEqual(result["refs"], [])


class AdviceAndSanitizationTests(unittest.TestCase):
    def test_paraphrase_personal_advice_is_detected(self):
        self.assertTrue(looks_like_personal_advice("Can I buy this stock for my age?"))
        self.assertTrue(is_personal_advice_request("หุ้นอะไรดีสำหรับฉัน"))
        self.assertFalse(looks_like_personal_advice("What is diversification?"))

    def test_unanswered_question_sanitization_strips_identifiers(self):
        cleaned = sanitize_unanswered_question(
            "Email me at learner@example.com or call +66 81 234 5678 https://evil.example <@123>"
        )
        self.assertNotIn("@example.com", cleaned)
        self.assertIn("[email]", cleaned)
        self.assertIn("[phone]", cleaned)
        self.assertIn("[url]", cleaned)
        self.assertIn("[user]", cleaned)


class MonitoringAndGovernanceTests(unittest.TestCase):
    def test_cost_estimate_and_review_warnings(self):
        self.assertGreater(estimate_response_cost_usd(1_000_000, 0), 0.0)
        warnings = review_expiry_warning(
            [
                {
                    "id": "F001",
                    "title": "Fees",
                    "source_owner": "curriculum-owner",
                    "reviewed_on": "2024-01-01",
                    "review_due_on": "2024-01-10",
                    "review_status": "outdated",
                }
            ],
            warning_days=45,
        )
        self.assertEqual(warnings[0]["status"], "overdue")

    def test_query_summary_tracks_latency_cost_and_coverage(self):
        with tempfile.TemporaryDirectory() as temporary:
            original = RAG_Quality.QUALITY_PATH
            RAG_Quality.QUALITY_PATH = Path(temporary) / "rag_quality.jsonl"
            try:
                record_rag_query_event(
                    guild_id=1,
                    language="english",
                    question="What is an ETF?",
                    hits=[{"id": "F007", "score": 0.8}],
                    answered=True,
                    latency_ms=120,
                    prompt_tokens=100,
                    completion_tokens=40,
                    estimated_cost_usd=0.001,
                    citation_valid=True,
                )
                record_rag_query_event(
                    guild_id=1,
                    language="thai",
                    question="ETF คืออะไร",
                    hits=[],
                    answered=False,
                    failure_reason="no_retrieval",
                    latency_ms=40,
                )
                record_unanswered_question_submission(
                    user_id=9,
                    guild_id=1,
                    language="thai",
                    category="funds_etfs",
                    question="ETF คืออะไร learner@example.com",
                    failure_reason="no_retrieval",
                )
                summary = summarize_rag_quality(
                    RAG_Quality.recent_rag_quality_events(100, guild_id=1)
                )
                self.assertEqual(summary["queries"], 2)
                self.assertGreaterEqual(summary["average_latency_ms"], 40)
                self.assertIn("english", summary["coverage_reports"])
                self.assertEqual(summary["open_unanswered_submissions"], 1)
            finally:
                RAG_Quality.QUALITY_PATH = original


class AnswerPathFallbackTests(unittest.TestCase):
    def test_ai_failure_returns_degraded_status_without_raising(self):
        class _Boom:
            class chat:
                class completions:
                    @staticmethod
                    def create(**_kwargs):
                        raise TimeoutError("request timed out")

        # Force the generated path by stubbing retrieve through monkeypatch on module.
        import bot.RAG_Chat as rag_chat

        original_retrieve = rag_chat.retrieve

        def fake_retrieve(_question, k=6, language=None):
            return [
                {
                    "id": "F001",
                    "title": "Fees",
                    "source": "Demo",
                    "source_url": "https://example.com",
                    "version": "1.0",
                    "reviewed_on": "2026-01-01",
                    "text": "Fees reduce compounding.",
                    "score": 0.9,
                    "source_outdated": False,
                    "category": "foundations",
                    "language": language or "english",
                }
            ][:k]

        rag_chat.retrieve = fake_retrieve
        try:
            result = answer_investing_question(
                _Boom(),
                "test-model",
                "What are fund fees?",
                language="english",
            )
        finally:
            rag_chat.retrieve = original_retrieve
        self.assertEqual(result["generation_status"], "timeout")
        self.assertFalse(result["answered"])
        self.assertIn("timed out", result["answer"].lower())


if __name__ == "__main__":
    unittest.main()
