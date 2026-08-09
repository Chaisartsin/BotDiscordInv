"""Global Discord error handling and redacted structured application logs."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Awaitable, Callable

from .Error_Reporting import new_error_id, record_interaction_error
from .Log_Storage import (
    DEFAULT_LOG_BACKUPS,
    DEFAULT_MAX_LOG_BYTES,
    rotate_file_if_needed,
)
from .Localization import tr


_SENSITIVE_FIELD_PARTS = ("token", "secret", "password", "key", "authorization")


class StructuredEventLogger:
    """Append safe operational events as newline-delimited JSON."""

    def __init__(
        self,
        path: str | Path,
        *,
        max_bytes: int = DEFAULT_MAX_LOG_BYTES,
        backup_count: int = DEFAULT_LOG_BACKUPS,
    ):
        self.path = Path(path)
        self.max_bytes = max(0, int(max_bytes))
        self.backup_count = max(0, int(backup_count))
        self._lock = threading.Lock()

    @staticmethod
    def _safe_fields(fields: dict) -> dict:
        result = {}
        for key, value in fields.items():
            normalized_key = str(key)[:80]
            if any(part in normalized_key.lower() for part in _SENSITIVE_FIELD_PARTS):
                result[normalized_key] = "[REDACTED]"
            elif value is None or isinstance(value, (bool, int, float)):
                result[normalized_key] = value
            elif isinstance(value, (list, tuple, set)):
                result[normalized_key] = [str(item)[:120] for item in value][:30]
            else:
                result[normalized_key] = " ".join(str(value).split())[:300]
        return result

    def log(self, level: str, event: str, **fields) -> dict:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": str(level).upper()[:20],
            "event": str(event)[:120],
            **self._safe_fields(fields),
        }
        serialized = json.dumps(entry, ensure_ascii=False) + "\n"
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            rotate_file_if_needed(
                self.path,
                incoming_bytes=len(serialized.encode("utf-8")),
                max_bytes=self.max_bytes,
                backup_count=self.backup_count,
            )
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(serialized)
                handle.flush()
                os.fsync(handle.fileno())
        return entry

    def exception(self, event: str, error: Exception, **fields) -> str:
        """Log an exception type with a safe correlation ID, never a traceback."""
        error_id = new_error_id()
        self.log(
            "error",
            event,
            error_id=error_id,
            error_type=error.__class__.__name__,
            **fields,
        )
        return error_id


def interaction_error_context(interaction, component: object | None = None) -> str:
    command = getattr(interaction, "command", None)
    command_name = getattr(command, "qualified_name", None) or getattr(command, "name", None)
    if command_name:
        return f"command:/{command_name}"
    custom_id = getattr(component, "custom_id", None)
    if not custom_id:
        data = getattr(interaction, "data", None) or {}
        custom_id = data.get("custom_id") if isinstance(data, dict) else None
    return f"component:{custom_id}" if custom_id else "interaction:unknown"


class InteractionErrorReporter:
    """Convert internal Discord failures into private, correlation-ID responses."""

    def __init__(
        self,
        *,
        bot_version: str,
        language_for: Callable[[object], str],
        send_private: Callable[..., Awaitable[object]],
        structured_logger: StructuredEventLogger,
    ):
        self.bot_version = bot_version
        self.language_for = language_for
        self.send_private = send_private
        self.logger = structured_logger

    async def report(self, interaction, error: Exception, component=None) -> str:
        error_id = new_error_id()
        context = interaction_error_context(interaction, component)
        try:
            entry = record_interaction_error(
                error,
                bot_version=self.bot_version,
                context=context,
                user_id=getattr(getattr(interaction, "user", None), "id", None),
                guild_id=getattr(getattr(interaction, "guild", None), "id", None),
            )
            error_id = entry["error_id"]
        except Exception:
            entry = {"error_type": error.__class__.__name__}

        try:
            self.logger.log(
                "error",
                "discord_interaction_failed",
                error_id=error_id,
                context=context,
                error_type=entry.get("error_type", error.__class__.__name__),
                guild_id=getattr(getattr(interaction, "guild", None), "id", None),
            )
        except Exception:
            pass

        retry_command = str(
            getattr(getattr(component, "view", None), "recovery_command", "help")
            or "help"
        ).lstrip("/")
        if context.startswith("command:/"):
            retry_command = context.removeprefix("command:/").split()[0]
        try:
            language = self.language_for(interaction)
        except Exception:
            language = "english"
        await self.send_private(
            interaction,
            content=tr(
                "unexpected_error",
                language,
                error_id=error_id,
                command=retry_command,
            ),
            ephemeral=True,
        )
        return error_id

    def install(self, tree):
        """Register one global handler for all slash-command failures."""
        async def global_error_handler(interaction, error):
            await self.report(interaction, error)

        tree.error(global_error_handler)
        return global_error_handler
