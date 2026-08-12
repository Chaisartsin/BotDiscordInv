"""Command-tree policy and command registration health helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable

from discord import app_commands

from .Localization import tr


_ACTIVATE_GUILD = None
_CLAIM_INTERACTION = None
_ONBOARDING_GATE = None


# Commands that never require an existing learner profile.
PUBLIC_COMMANDS = frozenset(
    {
        "start",
        "help",
        "about",
        "settings",
        "server-settings",
    }
)


def configure_command_runtime(
    *,
    activate_guild,
    claim_interaction,
    onboarding_gate,
) -> None:
    global _ACTIVATE_GUILD, _CLAIM_INTERACTION, _ONBOARDING_GATE
    _ACTIVATE_GUILD = activate_guild
    _CLAIM_INTERACTION = claim_interaction
    _ONBOARDING_GATE = onboarding_gate


class LearningCommandTree(app_commands.CommandTree):
    """Apply duplicate protection and the enrollment gate to every command."""

    async def interaction_check(self, interaction) -> bool:
        if not all((_ACTIVATE_GUILD, _CLAIM_INTERACTION, _ONBOARDING_GATE)):
            raise RuntimeError("Command runtime has not been configured.")
        _ACTIVATE_GUILD(getattr(getattr(interaction, "guild", None), "id", None))
        if not await _CLAIM_INTERACTION(interaction):
            return False
        return await _ONBOARDING_GATE(interaction)


@dataclass(frozen=True)
class CommandTreeHealth:
    registered: tuple[str, ...]
    undocumented: tuple[str, ...]
    unavailable: tuple[str, ...]

    @property
    def healthy(self) -> bool:
        return not self.undocumented and not self.unavailable


def inspect_command_tree(tree, coverage_validator) -> CommandTreeHealth:
    registered = tuple(sorted(command.name for command in tree.get_commands()))
    undocumented, unavailable = coverage_validator(registered)
    return CommandTreeHealth(
        registered=registered,
        undocumented=tuple(sorted(undocumented)),
        unavailable=tuple(sorted(unavailable)),
    )


async def enforce_onboarding_gate(
    interaction,
    *,
    has_access: Callable[[object], bool],
    send_private: Callable[..., Awaitable[object]],
    student_role_name: str,
    language: str = "english",
) -> bool:
    """Allow all slash commands; tutorial gating happens inside feature commands."""
    # Student-role enrollment is retired. Keep the hook so the command tree can
    # still activate guild scope and reject duplicate interactions upstream.
    _ = (has_access, send_private, student_role_name, language, tr, PUBLIC_COMMANDS)
    interaction_type = getattr(interaction, "type", None)
    if getattr(interaction_type, "name", "").lower() == "autocomplete":
        return True
    return True
