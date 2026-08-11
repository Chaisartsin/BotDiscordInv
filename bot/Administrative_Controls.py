"""Administrator health collection and presentation."""

from __future__ import annotations

from datetime import datetime, timezone

import discord

from .Data_Management import latest_database_backup, verify_database
from .Error_Reporting import recent_interaction_errors
from .Localization import normalize_language, tr
from .RAG_Store import get_knowledge_governance_status
from .User_Data import DATABASE_SCHEMA_VERSION, active_database_path


def _backup_health() -> dict:
    try:
        latest = latest_database_backup()
    except OSError:
        return {"status": "attention", "detail_key": "health_backup_unavailable"}
    if latest is None:
        return {"status": "attention", "detail_key": "health_backup_missing"}
    try:
        modified = datetime.fromtimestamp(latest.stat().st_mtime, timezone.utc)
    except OSError:
        return {"status": "attention", "detail_key": "health_backup_unreadable"}
    age_hours = max(0.0, (datetime.now(timezone.utc) - modified).total_seconds() / 3600)
    return {
        "status": "healthy" if age_hours <= 36 else "attention",
        "detail_key": "health_backup_age",
        "hours": age_hours,
        "path": latest.name,
    }


def collect_admin_health(
    *,
    startup_validation,
    command_health,
    permission_health: dict,
    latency_ms: float,
    ai_initialized: bool,
) -> dict:
    """Collect operational health without returning credentials or learner balances."""
    try:
        database = verify_database(active_database_path())
    except Exception as exc:
        database = {"valid": False, "reason": exc.__class__.__name__}
    try:
        governance = get_knowledge_governance_status()
        rag_status = "healthy" if governance.get("ready") else "attention"
    except Exception as exc:
        governance = {"ready": False, "reason": exc.__class__.__name__}
        rag_status = "attention"

    recent_errors = recent_interaction_errors(100)
    cutoff = datetime.now(timezone.utc).timestamp() - 86400
    error_count = 0
    for entry in recent_errors:
        try:
            if datetime.fromisoformat(entry["timestamp"]).timestamp() >= cutoff:
                error_count += 1
        except (KeyError, TypeError, ValueError):
            continue

    backup = _backup_health()
    checks = {
        "configuration": startup_validation.status,
        "database": "healthy" if database.get("valid") else "unhealthy",
        "commands": "healthy" if command_health.healthy else "attention",
        "rag": rag_status,
        "backup": backup["status"],
        "ai_client": "healthy" if ai_initialized else "attention",
        "permissions": (
            "healthy"
            if permission_health.get("allowlist_count", 0) > 0
            else "attention"
        ),
    }
    overall = "healthy"
    if "unhealthy" in checks.values():
        overall = "unhealthy"
    elif "attention" in checks.values() or error_count:
        overall = "attention"
    return {
        "status": overall,
        "checks": checks,
        "configuration": startup_validation.public_summary(),
        "database": database,
        "expected_schema": DATABASE_SCHEMA_VERSION,
        "commands": command_health,
        "rag": governance,
        "backup": backup,
        "permissions": permission_health,
        "latency_ms": max(0.0, float(latency_ms)),
        "errors_24h": error_count,
    }


def admin_health_embed(snapshot: dict, language: str = "english") -> discord.Embed:
    language = normalize_language(language)
    status = snapshot["status"]
    colors = {
        "healthy": discord.Color.green(),
        "attention": discord.Color.orange(),
        "unhealthy": discord.Color.red(),
    }
    embed = discord.Embed(
        title=tr("health_title", language),
        description=tr(f"health_status_{status}", language),
        color=colors[status],
    )
    config = snapshot["configuration"]
    embed.add_field(
        name=tr("health_configuration", language),
        value=tr(
            "health_configuration_value",
            language,
            status=config["status"],
            errors=len(config["errors"]),
            warnings=len(config["warnings"]),
        ),
        inline=False,
    )
    database = snapshot["database"]
    database_status = "healthy" if database.get("valid") else "unhealthy"
    embed.add_field(
        name=tr("health_database", language),
        value=tr(
            "health_database_value",
            language,
            status=tr(f"health_label_{database_status}", language),
            schema=database.get("schema_version", "?"),
            expected=snapshot["expected_schema"],
            users=database.get("user_count", "?"),
        ),
        inline=False,
    )
    commands = snapshot["commands"]
    embed.add_field(
        name=tr("health_commands", language),
        value=tr(
            "health_commands_value",
            language,
            count=len(commands.registered),
            undocumented=len(commands.undocumented),
            unavailable=len(commands.unavailable),
        ),
        inline=True,
    )
    rag = snapshot["rag"]
    rag_status = "ready" if rag.get("ready") else "attention"
    embed.add_field(
        name=tr("health_rag", language),
        value=tr(
            "health_rag_value",
            language,
            status=tr(f"health_label_{rag_status}", language),
            entries=rag.get(
                "entries",
                rag.get("entry_count", rag.get("total_entries", "?")),
            ),
        ),
        inline=True,
    )
    backup = snapshot["backup"]
    backup_values = {"hours": float(backup.get("hours", 0.0))}
    embed.add_field(
        name=tr("health_backup", language),
        value=tr(backup["detail_key"], language, **backup_values)[:1024],
        inline=True,
    )
    permissions = snapshot["permissions"]
    ai_status = snapshot["checks"].get("ai_client", "attention")
    embed.add_field(
        name=tr("health_runtime", language),
        value=tr(
            "health_runtime_value",
            language,
            latency=snapshot["latency_ms"],
            errors=snapshot["errors_24h"],
            ai=tr(f"health_label_{ai_status}", language),
            admins=permissions.get("allowlist_count", 0),
        ),
        inline=False,
    )
    embed.set_footer(text=tr("health_privacy_footer", language))
    return embed
