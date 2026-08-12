"""Bilingual, self-directed beginner investing curriculum.

Lesson bodies and question banks live in versioned files under
``content/curriculum/``. Groups make the catalog easier to browse. They are
deliberately not levels, prerequisites, recommendations, or unlock gates.
"""

from __future__ import annotations

from collections import OrderedDict

from .Curriculum_Loader import load_curriculum
from .Localization import missing_content_marker, normalize_language


_GROUPS, _LESSONS, _LEGACY, _GOALS_FROM_CONTENT, _MANIFEST = load_curriculum()

CURRICULUM_GROUPS = _GROUPS
LESSONS = _LESSONS
LEGACY_COMPLETION_SUCCESSORS = _LEGACY
CONTENT_MANIFEST = _MANIFEST
CONTENT_VERSION = str(_MANIFEST.get("content_version", "1.0.0"))
CORE_SLUGS = tuple(_MANIFEST.get("core_slugs") or ())

LESSONS_BY_SLUG = {
    lesson["slug"]: number
    for number, lesson in enumerate(LESSONS, start=1)
}


def lesson_numbers_for_group(group_id: str) -> tuple[int, ...]:
    return tuple(
        number
        for number, lesson in enumerate(LESSONS, start=1)
        if lesson["group"] == group_id
    )


def lesson_numbers_for_slugs(*slugs) -> tuple[int, ...]:
    numbers = []
    for slug in slugs:
        if isinstance(slug, (list, tuple)):
            for nested in slug:
                number = LESSONS_BY_SLUG.get(str(nested))
                if number:
                    numbers.append(number)
            continue
        number = LESSONS_BY_SLUG.get(str(slug))
        if number:
            numbers.append(number)
    return tuple(numbers)


def core_lesson_numbers() -> tuple[int, ...]:
    return lesson_numbers_for_slugs(CORE_SLUGS)


def is_core_lesson(lesson_number: int) -> bool:
    if not 1 <= int(lesson_number) <= len(LESSONS):
        return False
    return LESSONS[int(lesson_number) - 1].get("tier") == "core"


def curriculum_group_text(group_id: str, field: str, language: str = "english") -> str:
    language = normalize_language(language)
    group = CURRICULUM_GROUPS.get(group_id)
    if not group:
        return missing_content_marker(f"curriculum.group.{group_id}.{field}", language)
    if field == "title":
        return group["thai" if language == "thai" else "english"]
    if field == "description":
        key = "description_th" if language == "thai" else "description_en"
        return group.get(key) or missing_content_marker(
            f"curriculum.group.{group_id}.description", language
        )
    return missing_content_marker(f"curriculum.group.{group_id}.{field}", language)


def lesson_text(lesson: dict, field: str, language: str = "english") -> str:
    language = normalize_language(language)
    if field == "title":
        return lesson["title" if language == "thai" else "title_en"]
    if field == "objective":
        return lesson["objective" if language == "thai" else "objective_en"]
    if field == "body":
        return lesson["body" if language == "thai" else "body_en"]
    if field == "why_it_matters":
        return lesson["why_it_matters" if language == "thai" else "why_it_matters_en"]
    return missing_content_marker(
        f"curriculum.lesson.{lesson.get('slug', 'unknown')}.{field}",
        language,
    )


def lesson_terms(lesson: dict, language: str = "english") -> dict:
    language = normalize_language(language)
    terms = lesson["terms" if language == "thai" else "terms_en"]
    return dict(terms) if isinstance(terms, dict) else {}
