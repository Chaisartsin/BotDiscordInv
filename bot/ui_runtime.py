"""Shared Discord UI runtime bindings.

Extracted view/embed modules read these values instead of importing Main.
Main calls configure_ui_runtime() during startup composition.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable


@dataclass
class UIRuntime:
    store_path: str | None = None
    safe_followup: Callable[..., Awaitable[Any]] | None = None
    interaction_language: Callable[[Any], str] | None = None
    stored_user_language: Callable[[int, str], str] | None = None
    personalized_preferences: Callable[[int, str], dict] | None = None
    user_personalization: Callable[[int, str], Any] | None = None
    prefers_private: Callable[[dict], bool] | None = None
    append_recovery_footer: Callable[..., Any] | None = None
    portfolio_interactions: Any = None
    simulation_interactions: Any = None
    bot_version: str = ""
    bot_name: str = ""
    bot_release_name: str = ""
    student_role_name: str = "Invest Student"
    extras: dict[str, Any] = field(default_factory=dict)


_RUNTIME = UIRuntime()


def configure_ui_runtime(**kwargs: Any) -> None:
    for key, value in kwargs.items():
        if key == "extras" and isinstance(value, dict):
            _RUNTIME.extras.update(value)
            continue
        if not hasattr(_RUNTIME, key):
            _RUNTIME.extras[key] = value
            continue
        setattr(_RUNTIME, key, value)


def runtime() -> UIRuntime:
    return _RUNTIME


def require(name: str) -> Any:
    value = getattr(_RUNTIME, name, None)
    if value is None and name in _RUNTIME.extras:
        value = _RUNTIME.extras.get(name)
    if value is None:
        raise RuntimeError(f"UI runtime is not configured: {name}")
    return value


def bind_module(module: Any, *names: str) -> None:
    """Copy selected runtime attributes onto an extracted module namespace."""
    for name in names:
        setattr(module, name, require(name) if name != "extras" else _RUNTIME.extras)
