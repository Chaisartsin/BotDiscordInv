"""Discord application-command localization backed by the central catalog."""

from __future__ import annotations

import discord
from discord import app_commands

from .Localization import tr


class DiscordCatalogTranslator(app_commands.Translator):
    """Translate locale_str values without changing stable slash-command names."""

    async def translate(
        self,
        string: app_commands.locale_str,
        locale: discord.Locale,
        context: app_commands.TranslationContext,
    ) -> str | None:
        key = str(string.extras.get("key", "") or "")
        if not key:
            return None
        if locale is discord.Locale.thai:
            return tr(key, "thai")
        return None
