"""Durable background job queue for AI, charts, and other heavy work."""

from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from .Infra_Database import infra_connection
from .Scale_Config import load_scale_config


JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_SUCCEEDED = "succeeded"
JOB_STATUS_FAILED = "failed"
JOB_STATUS_DEAD = "dead"

HANDLER_REGISTRY: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def register_job_handler(
    job_type: str,
    handler: Callable[[dict[str, Any]], dict[str, Any]],
) -> None:
    HANDLER_REGISTRY[str(job_type)] = handler


def enqueue_job(
    job_type: str,
    payload: dict[str, Any] | None = None,
    *,
    max_attempts: int | None = None,
    delay_seconds: float = 0.0,
    job_id: str | None = None,
) -> str:
    """Persist a queued job and return its id."""
    config = load_scale_config()
    attempts_cap = int(max_attempts if max_attempts is not None else config.max_job_attempts)
    now = time.time()
    job_id = job_id or uuid.uuid4().hex
    stamp = _utc_now()
    with infra_connection() as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO background_jobs(
                    job_id, job_type, payload_json, status, result_json, error_text,
                    attempts, max_attempts, available_at, locked_by, locked_at,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, NULL, NULL, 0, ?, ?, NULL, NULL, ?, ?)
                """,
                (
                    job_id,
                    str(job_type),
                    json.dumps(payload or {}, ensure_ascii=False),
                    JOB_STATUS_QUEUED,
                    max(1, attempts_cap),
                    now + max(0.0, float(delay_seconds)),
                    stamp,
                    stamp,
                ),
            )
    return job_id


def get_job(job_id: str) -> dict[str, Any] | None:
    with infra_connection() as connection:
        row = connection.execute(
            """
            SELECT job_id, job_type, payload_json, status, result_json, error_text,
                   attempts, max_attempts, available_at, locked_by, locked_at,
                   created_at, updated_at
            FROM background_jobs WHERE job_id = ?
            """,
            (str(job_id),),
        ).fetchone()
    if row is None:
        return None
    return _row_to_job(row)


def claim_next_job(worker_id: str | None = None) -> dict[str, Any] | None:
    """Atomically claim the oldest available queued job for this worker."""
    config = load_scale_config()
    worker = worker_id or config.instance_id
    now = time.time()
    stamp = _utc_now()
    with infra_connection() as connection:
        with connection:
            row = connection.execute(
                """
                SELECT job_id FROM background_jobs
                WHERE status = ? AND available_at <= ?
                ORDER BY available_at ASC
                LIMIT 1
                """,
                (JOB_STATUS_QUEUED, now),
            ).fetchone()
            if row is None:
                return None
            job_id = row["job_id"] if isinstance(row, dict) else row[0]
            connection.execute(
                """
                UPDATE background_jobs
                SET status = ?, locked_by = ?, locked_at = ?, updated_at = ?,
                    attempts = attempts + 1
                WHERE job_id = ? AND status = ?
                """,
                (JOB_STATUS_RUNNING, worker, now, stamp, job_id, JOB_STATUS_QUEUED),
            )
        claimed = connection.execute(
            """
            SELECT job_id, job_type, payload_json, status, result_json, error_text,
                   attempts, max_attempts, available_at, locked_by, locked_at,
                   created_at, updated_at
            FROM background_jobs WHERE job_id = ? AND locked_by = ? AND status = ?
            """,
            (job_id, worker, JOB_STATUS_RUNNING),
        ).fetchone()
    if claimed is None:
        return None
    return _row_to_job(claimed)


def complete_job(job_id: str, result: dict[str, Any] | None = None) -> None:
    stamp = _utc_now()
    with infra_connection() as connection:
        with connection:
            connection.execute(
                """
                UPDATE background_jobs
                SET status = ?, result_json = ?, error_text = NULL,
                    locked_by = NULL, locked_at = NULL, updated_at = ?
                WHERE job_id = ?
                """,
                (
                    JOB_STATUS_SUCCEEDED,
                    json.dumps(result or {}, ensure_ascii=False),
                    stamp,
                    str(job_id),
                ),
            )


def fail_job(job_id: str, error: object, *, retry_delay_seconds: float = 2.0) -> dict[str, Any]:
    """Mark a job failed and re-queue when attempts remain."""
    stamp = _utc_now()
    message = str(error or "job failed")[:2000]
    with infra_connection() as connection:
        with connection:
            row = connection.execute(
                """
                SELECT attempts, max_attempts, job_type FROM background_jobs WHERE job_id = ?
                """,
                (str(job_id),),
            ).fetchone()
            if row is None:
                return {"status": "missing"}
            attempts = int(row["attempts"])
            max_attempts = int(row["max_attempts"])
            job_type = str(row["job_type"] or "unknown")
            if attempts >= max_attempts:
                status = JOB_STATUS_DEAD
                available_at = time.time()
            else:
                status = JOB_STATUS_QUEUED
                available_at = time.time() + max(0.0, float(retry_delay_seconds))
            connection.execute(
                """
                UPDATE background_jobs
                SET status = ?, error_text = ?, result_json = NULL,
                    available_at = ?, locked_by = NULL, locked_at = NULL,
                    updated_at = ?
                WHERE job_id = ?
                """,
                (status, message, available_at, stamp, str(job_id)),
            )
    if status == JOB_STATUS_DEAD:
        try:
            from .Alerts import alert_job_dead

            alert_job_dead(str(job_id), job_type, message)
        except Exception:
            pass
    return {"status": status, "attempts": attempts, "max_attempts": max_attempts}


def process_one_job(worker_id: str | None = None) -> dict[str, Any] | None:
    """Claim and execute a single job using a registered handler."""
    job = claim_next_job(worker_id=worker_id)
    if job is None:
        return None
    handler = HANDLER_REGISTRY.get(job["job_type"])
    if handler is None:
        outcome = fail_job(job["job_id"], f"no handler for {job['job_type']}")
        return {"job": job, "outcome": outcome, "handled": False}
    try:
        result = handler(job.get("payload") or {})
        complete_job(job["job_id"], result if isinstance(result, dict) else {"result": result})
        return {"job": job, "outcome": {"status": JOB_STATUS_SUCCEEDED}, "handled": True}
    except Exception as exc:
        outcome = fail_job(job["job_id"], exc)
        return {"job": job, "outcome": outcome, "handled": True, "error": str(exc)}


def run_worker_once(worker_id: str | None = None) -> dict[str, Any] | None:
    return process_one_job(worker_id=worker_id)


def _row_to_job(row: Any) -> dict[str, Any]:
    getter = row.__getitem__
    payload_raw = getter("payload_json")
    result_raw = getter("result_json")
    try:
        payload = json.loads(payload_raw or "{}")
    except (TypeError, json.JSONDecodeError):
        payload = {}
    try:
        result = json.loads(result_raw) if result_raw else None
    except (TypeError, json.JSONDecodeError):
        result = None
    return {
        "job_id": getter("job_id"),
        "job_type": getter("job_type"),
        "payload": payload if isinstance(payload, dict) else {},
        "status": getter("status"),
        "result": result,
        "error_text": getter("error_text"),
        "attempts": int(getter("attempts") or 0),
        "max_attempts": int(getter("max_attempts") or 0),
        "available_at": float(getter("available_at") or 0),
        "locked_by": getter("locked_by"),
        "locked_at": getter("locked_at"),
        "created_at": getter("created_at"),
        "updated_at": getter("updated_at"),
    }


def default_chart_handler(payload: dict[str, Any]) -> dict[str, Any]:
    from .GenGraph import generate_stock_graph

    graph = generate_stock_graph(scenario_seed=payload.get("scenario_seed"))
    return {
        "company": graph.get("company"),
        "symbol": graph.get("symbol"),
        "png_path": graph.get("png_path"),
        "csv_path": graph.get("csv_path"),
        "png_storage_key": graph.get("png_storage_key", ""),
        "csv_storage_key": graph.get("csv_storage_key", ""),
        "scenario_seed": graph.get("scenario_seed"),
    }


def default_ai_probe_handler(payload: dict[str, Any]) -> dict[str, Any]:
    """Test/probe handler; production AI work should register a real handler."""
    if payload.get("force_fail"):
        raise RuntimeError(str(payload.get("error") or "forced AI failure"))
    return {"ok": True, "echo": payload.get("echo", "")}


register_job_handler("chart.generate", default_chart_handler)
register_job_handler("ai.probe", default_ai_probe_handler)
