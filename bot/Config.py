"""Startup configuration loading and validation.

This module is intentionally independent from Discord and the bot runtime so a
configuration can be checked before network clients or background tasks start.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from dotenv import load_dotenv


DEFAULT_MODEL_ID = "typhoon-v1.5"
DEFAULT_NEWS_REFRESH = "08:00"


@dataclass(frozen=True)
class StartupConfig:
    project_root: Path
    bot_token: str
    typhoon_key: str
    typhoon_model: str
    news_refresh_hhmm: str
    news_hour: int
    news_minute: int


@dataclass(frozen=True)
class StartupValidation:
    checks: dict[str, str] = field(default_factory=dict)
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.errors

    @property
    def status(self) -> str:
        if self.errors:
            return "unhealthy"
        return "attention" if self.warnings else "healthy"

    def require_valid(self) -> None:
        if self.errors:
            raise ConfigurationError("; ".join(self.errors))

    def public_summary(self) -> dict:
        """Return health-screen data without any credential values."""
        return {
            "status": self.status,
            "checks": dict(self.checks),
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }


class ConfigurationError(RuntimeError):
    """Raised when startup would be unsafe or incomplete."""


def _parse_refresh(value: str) -> tuple[int, int] | None:
    try:
        hour_text, minute_text = value.split(":", 1)
        hour = int(hour_text)
        minute = int(minute_text)
    except (AttributeError, TypeError, ValueError):
        return None
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        return None
    return hour, minute


def load_startup_config(
    project_root: str | Path,
    environ: Mapping[str, str] | None = None,
) -> tuple[StartupConfig, StartupValidation]:
    root = Path(project_root).resolve()
    if environ is None:
        load_dotenv(root / "config" / ".env")
        values: Mapping[str, str] = os.environ
    else:
        values = environ

    bot_token = str(values.get("Bot_Token", "")).strip()
    typhoon_key = str(values.get("Typhoon_Key", "")).strip()
    model = str(values.get("Typhoon_Model", DEFAULT_MODEL_ID)).strip()
    refresh = str(values.get("NEWS_REFRESH_HHMM", DEFAULT_NEWS_REFRESH)).strip()
    parsed_refresh = _parse_refresh(refresh)

    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, str] = {}

    checks["discord_token"] = "configured" if bot_token else "missing"
    checks["ai_key"] = "configured" if typhoon_key else "degraded mode"
    checks["ai_model"] = model or "missing"
    if not bot_token:
        errors.append("Missing Bot_Token in config/.env or the environment.")
    if not typhoon_key:
        warnings.append(
            "Typhoon_Key is missing; Discord, lessons, portfolios, deterministic "
            "simulations, and knowledge retrieval remain available without AI generation."
        )
    if not model:
        errors.append("Typhoon_Model cannot be empty.")

    if parsed_refresh is None:
        errors.append("NEWS_REFRESH_HHMM must use 24-hour HH:MM format.")
        hour, minute = 8, 0
        checks["news_refresh"] = "invalid"
    else:
        hour, minute = parsed_refresh
        checks["news_refresh"] = f"{hour:02d}:{minute:02d} Asia/Bangkok"

    admin_file = root / "config" / "BOT_ADMINS.txt"
    if not admin_file.exists():
        warnings.append("config/BOT_ADMINS.txt is missing; administrator tools fail closed.")
        checks["administrator_allowlist"] = "missing"
    else:
        try:
            configured_admins = sum(
                1
                for line in admin_file.read_text(encoding="utf-8").splitlines()
                if line.split("#", 1)[0].strip().isdigit()
            )
        except OSError:
            configured_admins = 0
        checks["administrator_allowlist"] = f"{configured_admins} account(s)"
        if configured_admins == 0:
            warnings.append("BOT_ADMINS.txt contains no valid Discord user IDs.")

    requirements = root / "requirements.txt"
    lockfile = root / "requirements.lock"
    checks["dependency_lock"] = (
        "present"
        if lockfile.exists()
        else "requirements-only"
        if requirements.exists()
        else "missing"
    )
    if not requirements.exists():
        warnings.append("requirements.txt is missing; installs are not reproducible.")
    if not lockfile.exists():
        warnings.append(
            "requirements.lock is missing; transitive dependency versions are not fully pinned."
        )
    elif requirements.exists():
        def _pins(path: Path) -> dict[str, str]:
            values: dict[str, str] = {}
            for raw in path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "==" not in line:
                    continue
                name, version = line.split("==", 1)
                values[name.strip().lower().replace("_", "-")] = version.strip()
            return values

        direct = _pins(requirements)
        locked = _pins(lockfile)
        locked_aliases = {
            key.replace(".", "-"): version for key, version in locked.items()
        }
        missing_direct = []
        for name, version in direct.items():
            locked_version = locked.get(name)
            if locked_version is None:
                locked_version = locked_aliases.get(name.replace(".", "-"))
            if locked_version is None:
                missing_direct.append(name)
            elif locked_version != version:
                warnings.append(
                    f"requirements.lock version for {name} ({locked_version}) "
                    f"differs from requirements.txt ({version})."
                )
        if missing_direct:
            warnings.append(
                "requirements.lock is missing direct pins: "
                + ", ".join(sorted(missing_direct))
            )
        elif len(locked) < max(20, len(direct) * 2):
            warnings.append(
                "requirements.lock looks too small to be a full transitive lock."
            )
        else:
            checks["dependency_lock"] = f"present ({len(locked)} pins)"

    required_paths = {
        "run_entrypoint": root / "run.py",
        "requirements": requirements,
        "localization_catalog": root / "bot" / "Localization.py",
        "user_data_module": root / "bot" / "User_Data.py",
        "rag_index_dir": root / "data" / "rag",
    }
    for check_name, required_path in required_paths.items():
        if required_path.exists():
            checks[check_name] = "present"
        else:
            checks[check_name] = "missing"
            warnings.append(f"Required path missing: {required_path}")

    data_directory = root / "data"
    checks["data_directory"] = "present" if data_directory.exists() else "will be created"

    database_url = str(values.get("DATABASE_URL", "")).strip()
    if database_url.lower().startswith(("postgres://", "postgresql://")):
        checks["database_backend"] = "postgresql"
    elif database_url:
        checks["database_backend"] = "unsupported"
        warnings.append("DATABASE_URL must be a postgresql:// URL when set.")
    else:
        checks["database_backend"] = "sqlite-local"
    object_backend = str(values.get("OBJECT_STORAGE_BACKEND", "local")).strip().lower() or "local"
    checks["object_storage"] = object_backend
    if object_backend == "s3" and not str(values.get("OBJECT_STORAGE_BUCKET", "")).strip():
        warnings.append("OBJECT_STORAGE_BACKEND=s3 requires OBJECT_STORAGE_BUCKET.")
    if str(values.get("ALERT_WEBHOOK_URL", "")).strip():
        checks["alert_webhook"] = "configured"
    else:
        checks["alert_webhook"] = "disabled"

    config = StartupConfig(
        project_root=root,
        bot_token=bot_token,
        typhoon_key=typhoon_key,
        typhoon_model=model or DEFAULT_MODEL_ID,
        news_refresh_hhmm=refresh,
        news_hour=hour,
        news_minute=minute,
    )
    return config, StartupValidation(
        checks=checks,
        errors=tuple(errors),
        warnings=tuple(warnings),
    )
