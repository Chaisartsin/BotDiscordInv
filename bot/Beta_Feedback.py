"""Private, local feedback storage for the closed Discord beta."""

from __future__ import annotations

import json
import os
import threading
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
FEEDBACK_PATH = DATA_DIR / "beta_feedback.jsonl"
_FEEDBACK_LOCK = threading.Lock()


class FeedbackError(ValueError):
    """Raised when a beta feedback submission is not valid."""


def _single_line(value: object, max_length: int) -> str:
    return " ".join(str(value or "").replace("\x00", "").split())[:max_length]


def _paragraph(value: object, max_length: int) -> str:
    text = str(value or "").replace("\x00", "").strip()
    return text[:max_length]


def _optional_id(value: object) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def normalize_ease_rating(value: object) -> int | None:
    """Return an optional 1–5 ease rating or raise a user-facing error."""
    if value is None or not str(value).strip():
        return None
    try:
        rating = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise FeedbackError("Ease rating must be a whole number from 1 to 5.") from exc
    if rating not in {1, 2, 3, 4, 5}:
        raise FeedbackError("Ease rating must be between 1 and 5.")
    return rating


def record_beta_feedback(
    *,
    user_id: int,
    username: str,
    guild_id: int | None,
    guild_name: str | None,
    language: str,
    area: str,
    details: str,
    ease_rating: int | str | None,
    bot_version: str,
) -> dict:
    """Validate and append one feedback entry to a local JSONL log."""
    normalized_area = _single_line(area, 80)
    normalized_details = _paragraph(details, 1000)
    if not normalized_area:
        raise FeedbackError("A command or area is required.")
    if not normalized_details:
        raise FeedbackError("Feedback details are required.")

    entry = {
        "feedback_id": uuid.uuid4().hex[:12],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "bot_version": _single_line(bot_version, 40),
        "guild_id": _optional_id(guild_id),
        "guild_name": _single_line(guild_name, 100),
        "user_id": _optional_id(user_id),
        "username": _single_line(username, 100),
        "language": "thai" if language == "thai" else "english",
        "area": normalized_area,
        "details": normalized_details,
        "ease_rating": normalize_ease_rating(ease_rating),
        "status": "new",
    }

    with _FEEDBACK_LOCK:
        FEEDBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
        with FEEDBACK_PATH.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    return entry


def recent_beta_feedback(
    limit: int = 10,
    *,
    guild_id: int | None = None,
) -> list[dict]:
    """Return newest valid feedback first, optionally limited to one server."""
    if not FEEDBACK_PATH.exists():
        return []
    requested_guild = _optional_id(guild_id)
    entries: list[dict] = []
    with _FEEDBACK_LOCK:
        try:
            lines = FEEDBACK_PATH.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
    for line in lines:
        try:
            entry = json.loads(line)
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(entry, dict) or not entry.get("feedback_id"):
            continue
        if requested_guild is not None and _optional_id(entry.get("guild_id")) != requested_guild:
            continue
        entries.append(entry)
    safe_limit = max(1, min(200, int(limit)))
    return list(reversed(entries[-safe_limit:]))


def summarize_beta_feedback(entries: list[dict]) -> dict:
    """Build deterministic counts for the private administrator report."""
    ratings = [
        int(entry["ease_rating"])
        for entry in entries
        if entry.get("ease_rating") in {1, 2, 3, 4, 5}
    ]
    area_counts = Counter(
        _single_line(entry.get("area"), 80).lower()
        for entry in entries
        if _single_line(entry.get("area"), 80)
    )
    return {
        "total": len(entries),
        "rated": len(ratings),
        "average_ease": (sum(ratings) / len(ratings)) if ratings else None,
        "top_areas": area_counts.most_common(5),
    }


def beta_feedback_for_user(
    user_id: int,
    *,
    guild_id: int | None = None,
) -> list[dict]:
    """Return all valid feedback belonging to one user and optional server."""
    if not FEEDBACK_PATH.exists():
        return []
    requested_user = _optional_id(user_id)
    requested_guild = _optional_id(guild_id)
    matches = []
    with _FEEDBACK_LOCK:
        try:
            lines = FEEDBACK_PATH.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
    for line in lines:
        try:
            entry = json.loads(line)
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(entry, dict):
            continue
        if _optional_id(entry.get("user_id")) != requested_user:
            continue
        if requested_guild is not None and _optional_id(entry.get("guild_id")) != requested_guild:
            continue
        matches.append(entry)
    return matches


def _rewrite_feedback(entries: list[dict]) -> None:
    FEEDBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = FEEDBACK_PATH.with_suffix(".jsonl.tmp")
    with temp_path.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp_path, FEEDBACK_PATH)


def delete_beta_feedback_for_user(
    user_id: int,
    *,
    guild_id: int | None = None,
) -> int:
    """Delete feedback identity/content for one user in one server."""
    if not FEEDBACK_PATH.exists():
        return 0
    requested_user = _optional_id(user_id)
    requested_guild = _optional_id(guild_id)
    with _FEEDBACK_LOCK:
        entries = []
        removed = 0
        for line in FEEDBACK_PATH.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
            except (TypeError, json.JSONDecodeError):
                continue
            same_user = _optional_id(entry.get("user_id")) == requested_user
            same_guild = requested_guild is None or _optional_id(entry.get("guild_id")) == requested_guild
            if same_user and same_guild:
                removed += 1
            else:
                entries.append(entry)
        _rewrite_feedback(entries)
    return removed


def purge_old_beta_feedback(
    retention_days: int = 180,
    *,
    now: datetime | None = None,
) -> int:
    """Remove feedback older than the documented retention window."""
    if not FEEDBACK_PATH.exists():
        return 0
    current = now or datetime.now(timezone.utc)
    cutoff = current - timedelta(days=max(1, int(retention_days)))
    with _FEEDBACK_LOCK:
        kept = []
        removed = 0
        for line in FEEDBACK_PATH.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
                timestamp = datetime.fromisoformat(str(entry.get("timestamp", "")))
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
            except (TypeError, ValueError, json.JSONDecodeError):
                removed += 1
                continue
            if timestamp < cutoff:
                removed += 1
            else:
                kept.append(entry)
        _rewrite_feedback(kept)
    return removed
