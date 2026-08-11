"""Protected diagnostic traces with redaction and retention (Priority 22)."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from .Error_Handling import StructuredEventLogger

SENSITIVE_PATTERN = re.compile(
    r"(?i)(token|password|authorization|api[_-]?key|secret|bearer)\s*[:=]\s*([^\s,;]+)"
)
DEFAULT_RETENTION_HOURS = 72


def redact_text(value: object) -> str:
    text = str(value or "")
    return SENSITIVE_PATTERN.sub(r"\1=[REDACTED]", text)


def redact_mapping(payload: dict[str, Any]) -> dict[str, Any]:
    redacted: dict[str, Any] = {}
    for key, value in payload.items():
        key_l = str(key).lower()
        if any(token in key_l for token in ("token", "password", "secret", "authorization", "api_key")):
            redacted[key] = "[REDACTED]"
        elif isinstance(value, dict):
            redacted[key] = redact_mapping(value)
        else:
            redacted[key] = redact_text(value)
    return redacted


class DiagnosticTraceStore:
    def __init__(self, path: Path, retention_hours: int = DEFAULT_RETENTION_HOURS):
        self.path = Path(path)
        self.retention_hours = max(1, int(retention_hours))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._logger = StructuredEventLogger(self.path)

    def record(self, event_type: str, **payload: Any) -> None:
        safe = redact_mapping({"event_type": event_type, **payload})
        self._logger.log("diagnostic_trace", **safe)

    def purge_expired(self, *, now: float | None = None) -> int:
        current = now if now is not None else time.time()
        cutoff = current - (self.retention_hours * 3600)
        if not self.path.exists():
            return 0
        kept: list[str] = []
        removed = 0
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                stamp = float(row.get("ts") or row.get("timestamp") or 0)
            except (TypeError, ValueError, json.JSONDecodeError):
                removed += 1
                continue
            if stamp and stamp < cutoff:
                removed += 1
                continue
            kept.append(line)
        self.path.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")
        return removed
