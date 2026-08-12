"""Developer-facing parity and Discord-length checks for localized content."""

from __future__ import annotations

from typing import Any

from .Curriculum import CURRICULUM_GROUPS, LESSONS
from .Learning_Content import (
    LEARNING_GOALS,
    TUTORIAL_CHECKPOINTS,
    TUTORIAL_PAGES,
    TUTORIAL_PAGES_EN,
)
from .Localization import SUPPORTED_LANGUAGES, catalog_report
from .Market_Content import asset_content
from .Market_Realism import COMPANY_EVENT_LABELS
from .Paper_Portfolio import ASSETS


CONTENT_LIMITS = {
    "lesson_title": 256,
    "lesson_select_title": 100,
    "lesson_objective": 1024,
    "lesson_body": 4096,
    "term_name": 256,
    "term_definition": 1024,
    "question": 4096,
    "answer": 4096,
    "assessment_description": 4096,
    "explanation": 1024,
    "tutorial_title": 256,
    "tutorial_description": 4096,
    "goal_label": 100,
    "asset_name": 256,
    "asset_description": 4096,
    "event_label": 1024,
}


def _present(value: Any) -> bool:
    return bool(str(value or "").strip())


def _check_length(findings: list[str], key: str, value: Any, limit_name: str) -> None:
    size = len(str(value or ""))
    limit = CONTENT_LIMITS[limit_name]
    if size > limit:
        findings.append(f"LENGTH {key}: {size}/{limit}")


def curriculum_findings() -> list[str]:
    findings: list[str] = []
    for group_id, group in CURRICULUM_GROUPS.items():
        for language, title_key, description_key in (
            ("english", "english", "description_en"),
            ("thai", "thai", "description_th"),
        ):
            for field, key in (("title", title_key), ("description", description_key)):
                value = group.get(key)
                if not _present(value):
                    findings.append(f"MISSING curriculum_group.{group_id}.{field}:{language}")

    for number, lesson in enumerate(LESSONS, start=1):
        slug = str(lesson.get("slug", number))
        for language, suffix in (("english", "_en"), ("thai", "")):
            values = {
                "title": lesson.get(f"title{suffix}"),
                "objective": lesson.get(f"objective{suffix}"),
                "body": lesson.get(f"body{suffix}"),
                "why_it_matters": lesson.get(f"why_it_matters{suffix}"),
            }
            for field, value in values.items():
                key = f"lesson.{slug}.{field}:{language}"
                if not _present(value):
                    findings.append(f"MISSING {key}")
                    continue
                limit_name = "lesson_title" if field == "title" else "lesson_body" if field == "body" else "lesson_objective"
                _check_length(findings, key, value, limit_name)
                if field == "title":
                    _check_length(
                        findings,
                        f"{key}.select_label",
                        value,
                        "lesson_select_title",
                    )
            terms = lesson.get(f"terms{suffix}")
            if not isinstance(terms, dict) or not terms:
                findings.append(f"MISSING lesson.{slug}.terms:{language}")
            else:
                for index, (term, definition) in enumerate(terms.items(), start=1):
                    if not _present(term) or not _present(definition):
                        findings.append(f"MISSING lesson.{slug}.term.{index}:{language}")
                    _check_length(findings, f"lesson.{slug}.term.{index}.name:{language}", term, "term_name")
                    _check_length(findings, f"lesson.{slug}.term.{index}.definition:{language}", definition, "term_definition")

        bank = lesson.get("question_bank")
        if not isinstance(bank, (list, tuple)) or not 3 <= len(bank) <= 6:
            findings.append(f"MISSING lesson.{slug}.question_bank")
            continue
        for question in bank:
            question_id = str(question.get("id", "unknown"))
            for language in SUPPORTED_LANGUAGES:
                content = question.get(language)
                prefix = f"lesson.{slug}.question.{question_id}:{language}"
                if not isinstance(content, dict):
                    findings.append(f"MISSING {prefix}")
                    continue
                prompt = content.get("question")
                options = content.get("options")
                explanations = content.get("explanations")
                if not _present(prompt):
                    findings.append(f"MISSING {prefix}.prompt")
                else:
                    _check_length(findings, f"{prefix}.prompt", prompt, "question")
                if not isinstance(options, (list, tuple)) or len(options) < 2:
                    findings.append(f"MISSING {prefix}.answers")
                    continue
                if not isinstance(explanations, (list, tuple)) or len(explanations) != len(options):
                    findings.append(f"MISSING {prefix}.explanations")
                for index, option in enumerate(options):
                    if not _present(option):
                        findings.append(f"MISSING {prefix}.answer.{index}")
                    _check_length(findings, f"{prefix}.answer.{index}", option, "answer")
                rendered_question = (
                    f"**{prompt or ''}**\n\n"
                    + "\n\n".join(
                        f"**{label}.** {option}"
                        for label, option in zip(("A", "B", "C"), options)
                    )
                )
                # Experienced-mode prompts add a short evidence-comparison prefix.
                # Reserve room for that prefix while validating the exact surface
                # used by assessment_question_embed rather than a button-label limit.
                _check_length(
                    findings,
                    f"{prefix}.rendered_description",
                    ("Compare evidence, uncertainty, and trade-offs. " + rendered_question),
                    "assessment_description",
                )
                for index, explanation in enumerate(explanations or ()):
                    if not _present(explanation):
                        findings.append(f"MISSING {prefix}.explanation.{index}")
                    _check_length(findings, f"{prefix}.explanation.{index}", explanation, "explanation")
                correct = content.get("correct")
                if not isinstance(correct, int) or not 0 <= correct < len(options):
                    findings.append(f"INVALID {prefix}.correct")
    return findings


def learning_content_findings() -> list[str]:
    findings: list[str] = []
    tutorial_sets = {"english": TUTORIAL_PAGES_EN, "thai": TUTORIAL_PAGES}
    page_counts = {language: len(pages) for language, pages in tutorial_sets.items()}
    if len(set(page_counts.values())) != 1:
        findings.append(f"PARITY tutorial page counts differ: {page_counts}")
    for language, pages in tutorial_sets.items():
        for index, page in enumerate(pages, start=1):
            for field, limit_name in (("title", "tutorial_title"), ("description", "tutorial_description")):
                value = page.get(field)
                key = f"tutorial.{index}.{field}:{language}"
                if not _present(value):
                    findings.append(f"MISSING {key}")
                _check_length(findings, key, value, limit_name)
    checkpoint_counts = {
        language: len(TUTORIAL_CHECKPOINTS.get(language, ()))
        for language in SUPPORTED_LANGUAGES
    }
    if len(set(checkpoint_counts.values())) != 1:
        findings.append(f"PARITY tutorial checkpoint counts differ: {checkpoint_counts}")
    for goal_id, goal in LEARNING_GOALS.items():
        for language in SUPPORTED_LANGUAGES:
            value = goal.get(language)
            key = f"learning_goal.{goal_id}:{language}"
            if not _present(value):
                findings.append(f"MISSING {key}")
            _check_length(findings, key, value, "goal_label")
    return findings


def market_content_findings() -> list[str]:
    findings: list[str] = []
    for asset in ASSETS:
        for language in SUPPORTED_LANGUAGES:
            content = asset_content(asset, language)
            for field in ("name", "asset_class", "sector", "description"):
                value = content.get(field)
                key = f"asset.{asset.symbol}.{field}:{language}"
                if not _present(value) or "MISSING" in str(value):
                    findings.append(f"MISSING {key}")
                    continue
                _check_length(
                    findings,
                    key,
                    value,
                    "asset_description" if field == "description" else "asset_name",
                )
    for index, event in enumerate(COMPANY_EVENT_LABELS, start=1):
        if not isinstance(event, (list, tuple)) or len(event) != 3:
            findings.append(f"INVALID market_event.{index}")
            continue
        for language, value in zip(SUPPORTED_LANGUAGES, event[:2]):
            key = f"market_event.{index}:{language}"
            if not _present(value):
                findings.append(f"MISSING {key}")
            _check_length(findings, key, value, "event_label")
    return findings


def developer_localization_report() -> dict[str, Any]:
    catalog = catalog_report()
    content = (
        curriculum_findings()
        + learning_content_findings()
        + market_content_findings()
    )
    findings = [
        *(f"MISSING catalog.{item}" for item in catalog["missing"]),
        *(f"PLACEHOLDER {item}" for item in catalog["placeholder_mismatches"]),
        *(f"LENGTH catalog.{item}" for item in catalog["length_violations"]),
        *content,
        *(f"RUNTIME {item}" for item in catalog["runtime_missing_requests"]),
    ]
    return {
        "languages": list(SUPPORTED_LANGUAGES),
        "catalog_keys": catalog["keys"],
        "lesson_count": len(LESSONS),
        "asset_count": len(ASSETS),
        "market_event_count": len(COMPANY_EVENT_LABELS),
        "findings": findings,
        "ok": not findings,
    }


def render_developer_localization_report(report: dict[str, Any] | None = None) -> str:
    report = report or developer_localization_report()
    lines = [
        "# Localization Developer Report",
        "",
        f"Languages: {', '.join(report['languages'])}",
        f"Central interface keys: {report['catalog_keys']}",
        f"Lessons checked: {report['lesson_count']}",
        f"Market assets checked: {report['asset_count']}",
        f"Company-event labels checked: {report['market_event_count']}",
        f"Status: {'PASS' if report['ok'] else 'ACTION REQUIRED'}",
        "",
        "## Findings",
        "",
    ]
    if report["findings"]:
        lines.extend(f"- {finding}" for finding in report["findings"])
    else:
        lines.append("- No missing translations, placeholder mismatches, or Discord-length violations found.")
    return "\n".join(lines) + "\n"
