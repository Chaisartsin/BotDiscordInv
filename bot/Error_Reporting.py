"""Local diagnostic IDs for failed Discord interactions."""

from __future__ import annotations

import json
import os
import re
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .Log_Storage import (
    DEFAULT_MAX_LOG_BYTES,
    rotate_file_if_needed,
)


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
ERROR_LOG_PATH = DATA_DIR / "interaction_errors.jsonl"
_ERROR_LOCK = threading.Lock()


_SECRET_PATTERNS = (
    re.compile(
        r"(?i)\b(api[_ -]?key|authorization|bearer|token|secret|password)\b"
        r"\s*[:=]\s*[^\s,;]+"
    ),
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
)


def new_error_id() -> str:
    return f"ERR-{uuid.uuid4().hex[:8].upper()}"


def redact_error_message(value: object, max_length: int = 500) -> str:
    """Remove common credential shapes before a message reaches the local log."""
    text = " ".join(str(value or "").replace("\x00", "").split())
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    return text[:max_length]


def _optional_id(value: object) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _error_context(error: Exception) -> tuple[str, str]:
    original = getattr(error, "original", None)
    actual = original if isinstance(original, Exception) else error
    return actual.__class__.__name__[:120], redact_error_message(actual)


def record_interaction_error(
    error: Exception,
    *,
    bot_version: str,
    context: str,
    user_id: int | None,
    guild_id: int | None,
) -> dict:
    """Write one redacted diagnostic event and return its public-safe ID."""
    error_type, message = _error_context(error)
    entry = {
        "error_id": new_error_id(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "bot_version": str(bot_version or "")[:40],
        "context": " ".join(str(context or "unknown").split())[:160],
        "user_id": _optional_id(user_id),
        "guild_id": _optional_id(guild_id),
        "error_type": error_type,
        "message": message,
    }
    serialized = json.dumps(entry, ensure_ascii=False) + "\n"
    with _ERROR_LOCK:
        ERROR_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        rotate_file_if_needed(
            ERROR_LOG_PATH,
            incoming_bytes=len(serialized.encode("utf-8")),
            max_bytes=DEFAULT_MAX_LOG_BYTES,
            # This log contains privacy-scoped user and guild IDs. Keep one
            # bounded active file so export/deletion and retention do not miss
            # personal records hidden in rotated archives.
            backup_count=0,
        )
        with ERROR_LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write(serialized)
            handle.flush()
            os.fsync(handle.fileno())
    return entry


def recent_interaction_errors(
    limit: int = 20,
    *,
    guild_id: int | None = None,
) -> list[dict]:
    """Return newest valid diagnostic records first."""
    if not ERROR_LOG_PATH.exists():
        return []
    requested_guild = _optional_id(guild_id)
    with _ERROR_LOCK:
        try:
            lines = ERROR_LOG_PATH.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
    entries = []
    for line in lines:
        try:
            entry = json.loads(line)
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(entry, dict) or not entry.get("error_id"):
            continue
        if requested_guild is not None and _optional_id(entry.get("guild_id")) != requested_guild:
            continue
        entries.append(entry)
    safe_limit = max(1, min(200, int(limit)))
    return list(reversed(entries[-safe_limit:]))


def interaction_errors_for_user(
    user_id: int,
    *,
    guild_id: int | None = None,
) -> list[dict]:
    if not ERROR_LOG_PATH.exists():
        return []
    requested_user = _optional_id(user_id)
    requested_guild = _optional_id(guild_id)
    matches = []
    with _ERROR_LOCK:
        try:
            lines = ERROR_LOG_PATH.read_text(encoding="utf-8").splitlines()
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


def _rewrite_errors(entries: list[dict]) -> None:
    ERROR_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = ERROR_LOG_PATH.with_suffix(".jsonl.tmp")
    with temp_path.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp_path, ERROR_LOG_PATH)


def delete_interaction_errors_for_user(
    user_id: int,
    *,
    guild_id: int | None = None,
) -> int:
    if not ERROR_LOG_PATH.exists():
        return 0
    requested_user = _optional_id(user_id)
    requested_guild = _optional_id(guild_id)
    with _ERROR_LOCK:
        kept = []
        removed = 0
        for line in ERROR_LOG_PATH.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
            except (TypeError, json.JSONDecodeError):
                continue
            same_user = _optional_id(entry.get("user_id")) == requested_user
            same_guild = requested_guild is None or _optional_id(entry.get("guild_id")) == requested_guild
            if same_user and same_guild:
                removed += 1
            else:
                kept.append(entry)
        _rewrite_errors(kept)
    return removed


def purge_old_interaction_errors(
    retention_days: int = 30,
    *,
    now: datetime | None = None,
) -> int:
    if not ERROR_LOG_PATH.exists():
        return 0
    current = now or datetime.now(timezone.utc)
    cutoff = current - timedelta(days=max(1, int(retention_days)))
    with _ERROR_LOCK:
        kept = []
        removed = 0
        for line in ERROR_LOG_PATH.read_text(encoding="utf-8").splitlines():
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
        _rewrite_errors(kept)
    return removed
