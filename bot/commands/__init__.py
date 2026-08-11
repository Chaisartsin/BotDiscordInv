"""Slash-command registration helpers.

Main.py remains the composition root. Extract one learner journey at a time into
this package; keep Discord registration thin and import domain modules for logic.
"""

from . import settings as settings_command

__all__ = ["settings_command"]
