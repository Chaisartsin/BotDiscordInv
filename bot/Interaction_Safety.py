"""Exactly-once interaction claims and transactional fixed-window rate limits.

Shared across bot processes when DATABASE_URL points at PostgreSQL; otherwise
uses the local learner SQLite store (schema v4+).
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from .Async_Offload import run_blocking
from .Infra_Database import infra_connection


INTERACTION_RETENTION_DAYS = 7


def claim_interaction(
    interaction_id: int | str | None,
    *,
    guild_id: int | None,
    user_id: int | None,
    action: str,
) -> bool:
    """Return False when Discord delivers the same interaction more than once."""
    if interaction_id is None or not str(interaction_id).strip():
        return True
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=INTERACTION_RETENTION_DAYS)).isoformat()
    try:
        normalized_guild = max(0, int(guild_id or 0))
        normalized_user = max(0, int(user_id or 0))
    except (TypeError, ValueError):
        normalized_guild = 0
        normalized_user = 0
    with infra_connection() as connection:
        try:
            with connection:
                connection.execute(
                    "DELETE FROM processed_interactions WHERE processed_at < ?",
                    (cutoff,),
                )
                connection.execute(
                    """
                    INSERT INTO processed_interactions(
                        interaction_id, guild_id, user_id, action, processed_at
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        str(interaction_id),
                        normalized_guild,
                        normalized_user,
                        str(action or "interaction")[:120],
                        now.isoformat(),
                    ),
                )
        except connection.IntegrityError:
            return False
    return True


def consume_rate_limit(
    scope_key: str,
    action: str,
    *,
    limit: int,
    window_seconds: int,
    now: float | None = None,
) -> dict:
    """Atomically consume one allowance from a fixed rolling time window."""
    limit = max(1, int(limit))
    window_seconds = max(1, int(window_seconds))
    current = float(time.time() if now is None else now)
    cutoff = current - window_seconds
    scope_key = str(scope_key or "global")[:160]
    action = str(action or "unknown")[:120]
    with infra_connection() as connection:
        with connection:
            connection.execute(
                "DELETE FROM rate_limit_events WHERE occurred_at < ?",
                (cutoff,),
            )
            timestamps = [
                float(row["occurred_at"])
                for row in connection.execute(
                    """
                    SELECT occurred_at FROM rate_limit_events
                    WHERE scope_key = ? AND action = ? AND occurred_at >= ?
                    ORDER BY occurred_at ASC
                    """,
                    (scope_key, action, cutoff),
                ).fetchall()
            ]
            if len(timestamps) >= limit:
                retry_after = max(
                    1,
                    int(window_seconds - (current - timestamps[0]) + 0.999),
                )
                return {
                    "allowed": False,
                    "remaining": 0,
                    "retry_after": retry_after,
                    "limit": limit,
                    "window_seconds": window_seconds,
                }
            connection.execute(
                """
                INSERT INTO rate_limit_events(scope_key, action, occurred_at)
                VALUES (?, ?, ?)
                """,
                (scope_key, action, current),
            )
    return {
        "allowed": True,
        "remaining": max(0, limit - len(timestamps) - 1),
        "retry_after": 0,
        "limit": limit,
        "window_seconds": window_seconds,
    }


async def claim_interaction_async(
    interaction_id: int | str | None,
    *,
    guild_id: int | None,
    user_id: int | None,
    action: str,
) -> bool:
    return await run_blocking(
        claim_interaction,
        interaction_id,
        guild_id=guild_id,
        user_id=user_id,
        action=action,
    )


async def consume_rate_limit_async(
    scope_key: str,
    action: str,
    *,
    limit: int,
    window_seconds: int,
    now: float | None = None,
) -> dict:
    return await run_blocking(
        consume_rate_limit,
        scope_key,
        action,
        limit=limit,
        window_seconds=window_seconds,
        now=now,
    )
