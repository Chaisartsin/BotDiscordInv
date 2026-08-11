"""/settings command helpers — first Priority 22 journey extraction."""

from __future__ import annotations

from typing import Any, Callable


def build_settings_payload(
    *,
    user_id: int,
    username: str,
    personalized_preferences: Callable[[int, str], dict],
    settings_embed: Callable[[dict], Any],
    settings_view: Callable[[int, str, dict], Any],
) -> dict[str, Any]:
    """Compose the /settings response without Discord network I/O.

    Tests can invoke this helper to prove the command path builds embed+view
    through the extracted command module rather than only through services.
    """
    preferences = personalized_preferences(user_id, username)
    embed = settings_embed(preferences)
    view = settings_view(user_id, username, preferences)
    return {
        "preferences": preferences,
        "embed": embed,
        "view": view,
        "ephemeral": True,
    }
