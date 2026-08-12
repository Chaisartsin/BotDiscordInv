"""AI timeout, retry, and circuit-breaker helpers (Priority 22)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, TypeVar

T = TypeVar("T")


@dataclass
class CircuitBreaker:
    """Simple consecutive-failure circuit breaker for external AI calls."""

    failure_threshold: int = 3
    recovery_seconds: float = 60.0
    failures: int = 0
    opened_at: float | None = None
    last_error: str = ""

    def allow(self) -> bool:
        if self.opened_at is None:
            return True
        if (time.monotonic() - self.opened_at) >= self.recovery_seconds:
            self.opened_at = None
            self.failures = 0
            return True
        return False

    def record_success(self) -> None:
        was_open = self.opened_at is not None
        self.failures = 0
        self.opened_at = None
        self.last_error = ""
        if was_open:
            try:
                from .Alerts import mark_alert_recovered

                mark_alert_recovered("ai.circuit_open")
            except Exception:
                pass

    def record_failure(self, error: object = "") -> None:
        self.failures += 1
        self.last_error = str(error or "")[:240]
        if self.failures >= self.failure_threshold:
            was_open = self.opened_at is not None
            self.opened_at = time.monotonic()
            if not was_open:
                try:
                    from .Alerts import alert_ai_circuit_open

                    alert_ai_circuit_open(self.status())
                except Exception:
                    pass

    def status(self) -> dict[str, Any]:
        open_now = self.opened_at is not None and not self.allow()
        return {
            "state": "open" if open_now else "closed",
            "failures": self.failures,
            "last_error": self.last_error,
        }


@dataclass
class RetryPolicy:
    attempts: int = 2
    backoff_seconds: float = 0.4


DEFAULT_AI_BREAKER = CircuitBreaker()
DEFAULT_RETRY = RetryPolicy()


def call_with_retry(
    operation: Callable[[], T],
    *,
    breaker: CircuitBreaker | None = None,
    retry: RetryPolicy | None = None,
    retry_on: tuple[type[BaseException], ...] = (TimeoutError, ConnectionError, OSError),
) -> T:
    """Run an operation with retry/backoff and circuit-breaker gating."""
    active_breaker = breaker or DEFAULT_AI_BREAKER
    policy = retry or DEFAULT_RETRY
    if not active_breaker.allow():
        raise RuntimeError("AI circuit breaker is open")
    attempts = max(1, int(policy.attempts))
    last_error: BaseException | None = None
    for index in range(attempts):
        try:
            result = operation()
            active_breaker.record_success()
            return result
        except retry_on as exc:
            last_error = exc
            active_breaker.record_failure(exc)
            if index + 1 >= attempts:
                break
            time.sleep(policy.backoff_seconds * (index + 1))
        except Exception as exc:
            active_breaker.record_failure(exc)
            raise
    assert last_error is not None
    raise last_error
