"""Thread-safe administrator audit log storage and retention."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
ADMIN_AUDIT_PATH = DATA_DIR / "admin_audit.jsonl"
ADMIN_AUDIT_RETENTION_DAYS = 365
_ADMIN_AUDIT_LOCK = threading.Lock()


def record_admin_audit_entry(entry: dict) -> dict:
    """Append one normalized administrator action to the local audit log."""
    normalized = dict(entry if isinstance(entry, dict) else {})
    normalized.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    with _ADMIN_AUDIT_LOCK:
        ADMIN_AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with ADMIN_AUDIT_PATH.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(normalized, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    return normalized


def recent_admin_audit_entries(
    limit: int = 10,
    *,
    guild_id: int | None = None,
) -> list[dict]:
    """Return the newest valid audit records for one optional server."""
    if not ADMIN_AUDIT_PATH.exists():
        return []
    with _ADMIN_AUDIT_LOCK:
        try:
            lines = ADMIN_AUDIT_PATH.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
    entries = []
    for line in lines:
        try:
            entry = json.loads(line)
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(entry, dict):
            continue
        if guild_id is not None and entry.get("guild_id") != int(guild_id):
            continue
        entries.append(entry)
    return entries[-max(1, min(200, int(limit))):]


def purge_old_admin_audit(
    retention_days: int = ADMIN_AUDIT_RETENTION_DAYS,
    *,
    now: datetime | None = None,
) -> int:
    """Remove invalid or expired audit records using an atomic file replace."""
    if not ADMIN_AUDIT_PATH.exists():
        return 0
    current = now or datetime.now(timezone.utc)
    cutoff = current - timedelta(days=max(1, int(retention_days)))
    with _ADMIN_AUDIT_LOCK:
        kept = []
        removed = 0
        for line in ADMIN_AUDIT_PATH.read_text(encoding="utf-8").splitlines():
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
        temp_path = ADMIN_AUDIT_PATH.with_suffix(".jsonl.tmp")
        with temp_path.open("w", encoding="utf-8") as handle:
            for entry in kept:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, ADMIN_AUDIT_PATH)
    return removed
