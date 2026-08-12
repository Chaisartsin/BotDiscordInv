"""Multi-server scale and reliability configuration (Priority 32).

Zero-config defaults keep a single local process working without Postgres,
object storage, or a separate worker. Production sets DATABASE_URL and related
environment variables so bot processes stay stateless and share coordination.
"""

from __future__ import annotations

import os
import socket
import uuid
from dataclasses import dataclass
from functools import lru_cache
from typing import Mapping


def _env(environ: Mapping[str, str] | None, key: str, default: str = "") -> str:
    source = os.environ if environ is None else environ
    return str(source.get(key, default) or "").strip()


@dataclass(frozen=True)
class ScaleConfig:
    """Runtime scale settings shared by gateway processes and workers."""

    instance_id: str
    database_url: str
    learner_database_url: str
    object_storage_backend: str
    object_storage_bucket: str
    object_storage_endpoint: str
    object_storage_access_key: str
    object_storage_secret_key: str
    object_storage_prefix: str
    alert_webhook_url: str
    worker_enabled: bool
    job_poll_seconds: float
    max_job_attempts: int

    @property
    def uses_postgres_infra(self) -> bool:
        return self.database_url.lower().startswith(("postgres://", "postgresql://"))

    @property
    def uses_postgres_learners(self) -> bool:
        url = self.learner_database_url or self.database_url
        return url.lower().startswith(("postgres://", "postgresql://"))

    @property
    def uses_object_storage(self) -> bool:
        return self.object_storage_backend in {"local", "s3"}

    @property
    def uses_s3_object_storage(self) -> bool:
        return self.object_storage_backend == "s3" and bool(self.object_storage_bucket)


@lru_cache(maxsize=1)
def load_scale_config(environ_key: str = "") -> ScaleConfig:
    """Load scale config. Pass a non-empty environ_key only in tests after clearing cache."""
    del environ_key
    host = socket.gethostname() or "host"
    default_instance = f"{host}-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    backend = _env(None, "OBJECT_STORAGE_BACKEND", "local").lower() or "local"
    if backend not in {"local", "s3"}:
        backend = "local"
    worker_flag = _env(None, "BACKGROUND_WORKER_ENABLED", "0").lower()
    return ScaleConfig(
        instance_id=_env(None, "BOT_INSTANCE_ID", default_instance),
        database_url=_env(None, "DATABASE_URL"),
        learner_database_url=_env(None, "LEARNER_DATABASE_URL"),
        object_storage_backend=backend,
        object_storage_bucket=_env(None, "OBJECT_STORAGE_BUCKET"),
        object_storage_endpoint=_env(None, "OBJECT_STORAGE_ENDPOINT"),
        object_storage_access_key=_env(None, "OBJECT_STORAGE_ACCESS_KEY"),
        object_storage_secret_key=_env(None, "OBJECT_STORAGE_SECRET_KEY"),
        object_storage_prefix=_env(None, "OBJECT_STORAGE_PREFIX", "charts"),
        alert_webhook_url=_env(None, "ALERT_WEBHOOK_URL"),
        worker_enabled=worker_flag in {"1", "true", "yes", "on"},
        job_poll_seconds=max(0.25, float(_env(None, "JOB_POLL_SECONDS", "1.0") or "1.0")),
        max_job_attempts=max(1, int(_env(None, "JOB_MAX_ATTEMPTS", "3") or "3")),
    )


def clear_scale_config_cache() -> None:
    load_scale_config.cache_clear()
