"""Automatic alerts and lightweight recovery hooks for scale/reliability."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from .Infra_Database import infra_connection
from .Scale_Config import load_scale_config


_LAST_ALERT_AT: dict[str, float] = {}
_ALERT_COOLDOWN_SECONDS = 60.0


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def record_alert(
    alert_type: str,
    message: str,
    *,
    severity: str = "warning",
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Persist an alert event and optionally post to ALERT_WEBHOOK_URL."""
    stamp = _utc_now()
    payload = {
        "alert_type": str(alert_type),
        "severity": str(severity or "warning"),
        "message": str(message or "")[:2000],
        "details": details or {},
        "created_at": stamp,
        "instance_id": load_scale_config().instance_id,
    }
    with infra_connection() as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO alert_events(alert_type, severity, message, details_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload["alert_type"],
                    payload["severity"],
                    payload["message"],
                    json.dumps(payload["details"], ensure_ascii=False),
                    stamp,
                ),
            )
    _maybe_post_webhook(payload)
    return payload


def mark_alert_recovered(alert_type: str) -> int:
    stamp = _utc_now()
    with infra_connection() as connection:
        with connection:
            cursor = connection.execute(
                """
                UPDATE alert_events
                SET recovered_at = ?
                WHERE alert_type = ? AND recovered_at IS NULL
                """,
                (stamp, str(alert_type)),
            )
            try:
                return int(cursor.rowcount or 0)
            except Exception:
                return 0


def _maybe_post_webhook(payload: dict[str, Any]) -> None:
    config = load_scale_config()
    url = config.alert_webhook_url
    if not url:
        return
    key = str(payload.get("alert_type") or "alert")
    now = time.monotonic()
    last = _LAST_ALERT_AT.get(key, 0.0)
    if now - last < _ALERT_COOLDOWN_SECONDS:
        return
    _LAST_ALERT_AT[key] = now
    body = json.dumps(
        {
            "text": f"[{payload['severity']}] {payload['alert_type']}: {payload['message']}",
            "alert": payload,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5):
            return
    except (urllib.error.URLError, TimeoutError, OSError):
        return


def alert_ai_circuit_open(status: dict[str, Any] | None = None) -> dict[str, Any]:
    return record_alert(
        "ai.circuit_open",
        "AI circuit breaker opened; unrelated learners continue without AI.",
        severity="error",
        details=status or {},
    )


def alert_job_dead(job_id: str, job_type: str, error: str) -> dict[str, Any]:
    return record_alert(
        "job.dead",
        f"Background job {job_type} exhausted retries.",
        severity="error",
        details={"job_id": job_id, "job_type": job_type, "error": error[:500]},
    )


def alert_chart_failure(error: str) -> dict[str, Any]:
    return record_alert(
        "chart.failure",
        "Chart generation failed; other interactions remain available.",
        severity="warning",
        details={"error": str(error)[:500]},
    )


def recover_stale_jobs(*, older_than_seconds: float = 300.0) -> int:
    """Re-queue jobs stuck in running state after a worker crash."""
    cutoff = time.time() - max(30.0, float(older_than_seconds))
    stamp = _utc_now()
    with infra_connection() as connection:
        with connection:
            cursor = connection.execute(
                """
                UPDATE background_jobs
                SET status = 'queued', locked_by = NULL, locked_at = NULL,
                    available_at = ?, updated_at = ?
                WHERE status = 'running' AND locked_at IS NOT NULL AND locked_at < ?
                """,
                (time.time(), stamp, cutoff),
            )
            try:
                return int(cursor.rowcount or 0)
            except Exception:
                return 0


def recent_unrecovered_alerts(limit: int = 20) -> list[dict[str, Any]]:
    with infra_connection() as connection:
        rows = connection.execute(
            """
            SELECT alert_type, severity, message, details_json, created_at
            FROM alert_events
            WHERE recovered_at IS NULL
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (max(1, int(limit)),),
        ).fetchall()
    results: list[dict[str, Any]] = []
    for row in rows:
        try:
            details = json.loads(row["details_json"] or "{}")
        except (TypeError, json.JSONDecodeError):
            details = {}
        results.append(
            {
                "alert_type": row["alert_type"],
                "severity": row["severity"],
                "message": row["message"],
                "details": details if isinstance(details, dict) else {},
                "created_at": row["created_at"],
            }
        )
    return results
