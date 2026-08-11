"""Shared Discord view/modal base classes and ownership checks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable

import discord
from discord.errors import HTTPException, NotFound

from .Localization import normalize_language, tr


@dataclass
class _ViewRuntime:
    activate_guild: Callable[[int | None], object] | None = None
    claim_interaction: Callable[[object], Awaitable[bool]] | None = None
    report_error: Callable[..., Awaitable[str]] | None = None
    send_private: Callable[..., Awaitable[object]] | None = None
    interaction_language: Callable[[object], str] | None = None
    is_administrator: Callable[[object], bool] | None = None


_RUNTIME = _ViewRuntime()


def configure_view_runtime(
    *,
    activate_guild,
    claim_interaction,
    report_error,
    send_private,
    interaction_language,
    is_administrator,
) -> None:
    _RUNTIME.activate_guild = activate_guild
    _RUNTIME.claim_interaction = claim_interaction
    _RUNTIME.report_error = report_error
    _RUNTIME.send_private = send_private
    _RUNTIME.interaction_language = interaction_language
    _RUNTIME.is_administrator = is_administrator


def _required(value, name: str):
    if value is None:
        raise RuntimeError(f"View runtime callback is not configured: {name}")
    return value


class ErrorHandledView(discord.ui.View):
    """Base view with duplicate protection, recovery, and safe error IDs."""

    def __init__(
        self,
        *,
        timeout: float | None = 300,
        language: str = "english",
        recovery_command: str = "help",
    ):
        super().__init__(timeout=timeout)
        self.language = normalize_language(language)
        self.recovery_command = recovery_command.lstrip("/") or "help"
        self.message = None

    async def interaction_check(self, interaction) -> bool:
        _required(_RUNTIME.activate_guild, "activate_guild")(
            getattr(getattr(interaction, "guild", None), "id", None)
        )
        return await _required(_RUNTIME.claim_interaction, "claim_interaction")(interaction)

    async def on_error(self, interaction, error: Exception, item) -> None:
        await _required(_RUNTIME.report_error, "report_error")(interaction, error, item)

    async def on_timeout(self) -> None:
        try:
            from .Learning_Analytics import record_analytics_event

            record_analytics_event("expired_controls")
        except Exception:
            pass
        for item in self.children:
            if hasattr(item, "disabled"):
                item.disabled = True
        if self.message is None:
            return
        try:
            await self.message.edit(
                content=tr(
                    "controls_expired",
                    self.language,
                    command=self.recovery_command,
                ),
                view=self,
            )
        except (NotFound, HTTPException):
            pass


class ErrorHandledModal(discord.ui.Modal):
    """Base modal with duplicate protection and safe error IDs."""

    async def interaction_check(self, interaction) -> bool:
        _required(_RUNTIME.activate_guild, "activate_guild")(
            getattr(getattr(interaction, "guild", None), "id", None)
        )
        return await _required(_RUNTIME.claim_interaction, "claim_interaction")(interaction)

    async def on_error(self, interaction, error: Exception) -> None:
        await _required(_RUNTIME.report_error, "report_error")(interaction, error, self)


class OwnedView(ErrorHandledView):
    """A view that only its original user can control."""

    def __init__(
        self,
        user_id: int,
        *,
        timeout: float = 300,
        language: str = "english",
        recovery_command: str = "help",
    ):
        super().__init__(
            timeout=timeout,
            language=language,
            recovery_command=recovery_command,
        )
        self.user_id = user_id

    async def interaction_check(self, interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if interaction.user.id == self.user_id:
            return True
        language = _required(_RUNTIME.interaction_language, "interaction_language")(
            interaction
        )
        await _required(_RUNTIME.send_private, "send_private")(
            interaction,
            content=tr("view_owned_by_another", language),
            ephemeral=True,
        )
        return False


class AdminOwnedView(OwnedView):
    """An owner-only view that rechecks the administrator allowlist."""

    async def interaction_check(self, interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if _required(_RUNTIME.is_administrator, "is_administrator")(interaction.user):
            return True
        language = _required(_RUNTIME.interaction_language, "interaction_language")(
            interaction
        )
        await _required(_RUNTIME.send_private, "send_private")(
            interaction,
            content=tr("file_admin_required", language),
            ephemeral=True,
        )
        return False


class FileAdminOwnedView(OwnedView):
    """Role-management view restricted to the administrator allowlist."""

    async def interaction_check(self, interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if _required(_RUNTIME.is_administrator, "is_administrator")(interaction.user):
            return True
        language = _required(_RUNTIME.interaction_language, "interaction_language")(
            interaction
        )
        await _required(_RUNTIME.send_private, "send_private")(
            interaction,
            content=tr("role_admin_required", language),
            ephemeral=True,
        )
        return False
