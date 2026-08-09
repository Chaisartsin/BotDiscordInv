"""Discord role configuration and bot authorization policy."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PermissionService:
    role_config_path: Path
    administrator_file: Path
    administrator_role_name: str
    student_role_name: str

    def load_role_config(self) -> dict:
        if not self.role_config_path.exists():
            return {}
        try:
            data = json.loads(self.role_config_path.read_text(encoding="utf-8"))
        except (OSError, TypeError, json.JSONDecodeError):
            return {}
        return data if isinstance(data, dict) else {}

    def save_role_config(self, config: dict) -> None:
        self.role_config_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.role_config_path.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps(config, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temp_path, self.role_config_path)

    def configured_role_id(self, guild, role_name: str) -> int | None:
        if guild is None:
            return None
        key = (
            "admin_role_id"
            if role_name == self.administrator_role_name
            else "student_role_id"
        )
        role_id = self.load_role_config().get(str(guild.id), {}).get(key)
        try:
            return int(role_id) if role_id else None
        except (TypeError, ValueError):
            return None

    def management_role(self, guild, role_name: str):
        role_id = self.configured_role_id(guild, role_name)
        return guild.get_role(role_id) if guild is not None and role_id else None

    @staticmethod
    def is_discord_administrator(member) -> bool:
        permissions = getattr(member, "guild_permissions", None)
        return bool(permissions and permissions.administrator)

    def load_administrator_ids(self) -> set[int]:
        """Load the fail-closed dashboard allowlist."""
        if not self.administrator_file.exists():
            return set()
        try:
            lines = self.administrator_file.read_text(encoding="utf-8").splitlines()
        except OSError:
            return set()
        result: set[int] = set()
        for line in lines:
            value = line.split("#", 1)[0].strip()
            try:
                user_id = int(value)
            except (TypeError, ValueError):
                continue
            if user_id > 0:
                result.add(user_id)
        return result

    def is_bot_administrator(self, member) -> bool:
        try:
            return int(member.id) in self.load_administrator_ids()
        except (AttributeError, TypeError, ValueError):
            return False

    def is_student(self, member) -> bool:
        role = self.management_role(
            getattr(member, "guild", None),
            self.student_role_name,
        )
        return bool(role and role in getattr(member, "roles", ()))

    def has_command_access(self, member) -> bool:
        return self.is_bot_administrator(member) or self.is_student(member)

    def managed_student(self, guild, member_id: int):
        if guild is None:
            return None
        member = guild.get_member(int(member_id))
        if member is None or member.bot:
            return None
        role = self.management_role(guild, self.student_role_name)
        if self.configured_role_id(guild, self.student_role_name) is not None and (
            role is None or not self.is_student(member)
        ):
            return None
        return member

    def health(self, guild=None) -> dict:
        allowlist_count = len(self.load_administrator_ids())
        result = {
            "allowlist_count": allowlist_count,
            "administrator_role": "not checked",
            "student_role": "not checked",
        }
        if guild is not None:
            admin_id = self.configured_role_id(guild, self.administrator_role_name)
            student_id = self.configured_role_id(guild, self.student_role_name)
            result["administrator_role"] = (
                "ready" if admin_id and guild.get_role(admin_id) else "missing"
            )
            result["student_role"] = (
                "ready" if student_id and guild.get_role(student_id) else "missing"
            )
        return result
