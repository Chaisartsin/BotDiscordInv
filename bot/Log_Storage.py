"""Bounded, process-safe helpers for local JSONL operational logs."""

from __future__ import annotations

import os
from pathlib import Path


DEFAULT_MAX_LOG_BYTES = 2 * 1024 * 1024
DEFAULT_LOG_BACKUPS = 5


def rotate_file_if_needed(
    path: str | Path,
    *,
    incoming_bytes: int = 0,
    max_bytes: int = DEFAULT_MAX_LOG_BYTES,
    backup_count: int = DEFAULT_LOG_BACKUPS,
) -> bool:
    """Rotate ``path`` before an append would exceed the configured limit.

    The caller must hold its own write lock. Rotation keeps ``backup_count``
    files named ``<name>.1`` through ``<name>.<backup_count>``. A non-positive
    limit disables rotation, while a non-positive backup count truncates the
    active file once it reaches the limit.
    """
    target = Path(path)
    limit = int(max_bytes)
    if limit <= 0 or not target.exists():
        return False
    try:
        current_size = target.stat().st_size
    except OSError:
        return False
    if current_size + max(0, int(incoming_bytes)) <= limit:
        return False

    target.parent.mkdir(parents=True, exist_ok=True)
    copies = max(0, int(backup_count))
    if copies == 0:
        with target.open("w", encoding="utf-8"):
            pass
        return True

    oldest = target.with_name(f"{target.name}.{copies}")
    oldest.unlink(missing_ok=True)
    for index in range(copies - 1, 0, -1):
        source = target.with_name(f"{target.name}.{index}")
        if source.exists():
            os.replace(source, target.with_name(f"{target.name}.{index + 1}"))
    os.replace(target, target.with_name(f"{target.name}.1"))
    return True


def log_storage_summary(
    path: str | Path,
    *,
    backup_count: int = DEFAULT_LOG_BACKUPS,
) -> dict:
    """Return a safe size/count summary for an active log and its rotations."""
    target = Path(path)
    candidates = [target] + [
        target.with_name(f"{target.name}.{index}")
        for index in range(1, max(0, int(backup_count)) + 1)
    ]
    existing = [candidate for candidate in candidates if candidate.exists()]
    return {
        "files": len(existing),
        "bytes": sum(candidate.stat().st_size for candidate in existing),
    }
