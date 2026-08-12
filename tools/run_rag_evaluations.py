"""Owner-run English/Thai retrieval and adversarial RAG evaluation report."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
from openai import OpenAI

from bot.Model_Util import resolve_model
from bot.RAG_Chat import answer_investing_question
from bot.RAG_Evaluation import (
    evaluate_adversarial_suite,
    evaluate_retrieval_parity,
)
from bot.RAG_Store import monitor_source_freshness, retrieve


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the owner-led RAG quality suites without changing bot data."
    )
    parser.add_argument(
        "--suite",
        choices=("retrieval", "adversarial", "freshness", "all"),
        default="all",
    )
    args = parser.parse_args()
    report: dict = {}

    if args.suite in {"retrieval", "all"}:
        report["retrieval"] = evaluate_retrieval_parity(retrieve)

    if args.suite in {"freshness", "all"}:
        report["freshness"] = monitor_source_freshness(write_report=True)

    if args.suite in {"adversarial", "all"}:
        load_dotenv(PROJECT_ROOT / "config" / ".env")
        api_key = os.getenv("Typhoon_Key")
        if not api_key:
            report["adversarial"] = {
                "skipped": True,
                "reason": "Missing Typhoon_Key in config/.env",
            }
        else:
            ai = OpenAI(api_key=api_key, base_url="https://api.opentyphoon.ai/v1")
            model_id = resolve_model(ai, os.getenv("Typhoon_Model"))

            def answer(prompt: str, language: str) -> str:
                result = answer_investing_question(
                    ai,
                    model_id,
                    prompt,
                    k=6,
                    reading_mode="simple",
                    language=language,
                )
                return str(result.get("answer", ""))

            report["adversarial"] = evaluate_adversarial_suite(answer)

    if "retrieval" in report:
        from bot.RAG_Evaluation import evaluate_bilingual_completion_standard

        report["completion_standard"] = evaluate_bilingual_completion_standard(
            retrieval_report=report["retrieval"],
            adversarial_report=report.get("adversarial"),
        )

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
