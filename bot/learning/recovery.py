"""Reusable learner recovery controls for autonomous Learning Home flows."""

from __future__ import annotations

import discord
from discord import Interaction

from ..Localization import normalize_language, tr


store_path = None
get_learning_progress = None
get_user_preferences = None
set_user_preference = None
learning_path_embed = None
LearningHomeView = None
TutorialView = None
GlossarySearchModal = None
complex_command_info_embed = None
topics_to_review_embed = None
safe_followup = None
interaction_language = None


def configure_learning_recovery(**kwargs) -> None:
    globals().update(kwargs)


def private_progress_explanation(language: str = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return (
            "ความก้าวหน้า บทเรียน การประเมิน พอร์ตจำลอง และเป้าหมายเป็นข้อมูลส่วนตัวของบัญชีโกลบอล "
            "ติดตามคุณไปทุกเซิร์ฟเวอร์ เซิร์ฟเวอร์อื่นและสมาชิกอื่นมองไม่เห็น "
            "มีเพียงอันดับที่คุณเลือกแสดงในเซิร์ฟเวอร์นั้นเท่านั้นที่อาจปรากฏสาธารณะ"
        )
    return (
        "Lessons, assessments, simulated portfolio, and goals are private global progress. "
        "They follow you across servers and are not visible to other members. "
        "Only ranking visibility you opt into on a server can appear publicly there."
    )


class LearnerSupportSelect(discord.ui.Select):
    """Compact Home / help / simplify / glossary / privacy recovery control."""

    def __init__(
        self,
        user_id: int,
        username: str,
        *,
        command_name: str = "learn",
        language: str = "english",
        row: int | None = 4,
    ):
        self.user_id = int(user_id)
        self.username = username
        self.command_name = (command_name or "learn").lstrip("/") or "learn"
        language = normalize_language(language)
        self.language = language
        if language == "thai":
            options = [
                discord.SelectOption(
                    label="🏠 หน้าหลักการเรียน",
                    value="home",
                    description="กลับ Learning Home หรือบทแนะนำที่ค้างไว้",
                ),
                discord.SelectOption(
                    label="ℹ️ นี่คืออะไร?",
                    value="what",
                    description="คำอธิบายสั้น ๆ ของหน้าจอนี้",
                ),
                discord.SelectOption(
                    label="🔁 อธิบายแบบง่ายกว่า",
                    value="simplify",
                    description="สลับโหมดอ่านง่ายแล้วรีเฟรช",
                ),
                discord.SelectOption(
                    label="📚 คำศัพท์",
                    value="glossary",
                    description="ค้นคำศัพท์การลงทุน",
                ),
                discord.SelectOption(
                    label="📋 หัวข้อที่ควรทบทวน",
                    value="topics",
                    description="รายการส่วนตัวของบทที่ครบกำหนดทบทวน",
                ),
                discord.SelectOption(
                    label="🔒 ความคืบหน้าเป็นส่วนตัวอย่างไร",
                    value="privacy",
                    description="อธิบายว่าใครเห็นความคืบหน้าของคุณ",
                ),
            ]
        else:
            options = [
                discord.SelectOption(
                    label="🏠 Learning Home",
                    value="home",
                    description="Return home or resume the tutorial",
                ),
                discord.SelectOption(
                    label="ℹ️ What is this?",
                    value="what",
                    description="Short explanation of this screen",
                ),
                discord.SelectOption(
                    label="🔁 Repeat more simply",
                    value="simplify",
                    description="Switch to simple reading and refresh",
                ),
                discord.SelectOption(
                    label="📚 Glossary",
                    value="glossary",
                    description="Search investing terms",
                ),
                discord.SelectOption(
                    label="📋 Topics to review",
                    value="topics",
                    description="Private list of lessons due for review",
                ),
                discord.SelectOption(
                    label="🔒 Why is progress private?",
                    value="privacy",
                    description="Who can see your learning data",
                ),
            ]
        super().__init__(
            placeholder=(
                "ช่วยเหลือ / กลับหน้าหลัก"
                if language == "thai"
                else "Help / Home / Simplify"
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id=f"learner-support-{self.command_name}",
            row=row,
        )

    async def callback(self, interaction: Interaction):
        if interaction.user.id != self.user_id:
            await safe_followup(
                interaction,
                content=tr(
                    "view_owned_by_another",
                    interaction_language(interaction),
                ),
                ephemeral=True,
            )
            return
        choice = self.values[0]
        if choice == "glossary":
            await interaction.response.send_modal(
                GlossarySearchModal(self.language)
            )
            return
        if choice == "privacy":
            await interaction.response.send_message(
                content=private_progress_explanation(self.language),
                ephemeral=True,
            )
            return
        if choice == "topics":
            progress = get_learning_progress(
                self.user_id,
                self.username,
                store_path,
            )
            await interaction.response.send_message(
                embed=topics_to_review_embed(progress),
                ephemeral=True,
            )
            return
        if choice == "what":
            await safe_followup(
                interaction,
                embed=complex_command_info_embed(
                    self.command_name,
                    self.language,
                ),
                ephemeral=True,
            )
            return
        if choice == "simplify":
            set_user_preference(
                self.user_id,
                self.username,
                store_path,
                "reading_mode",
                "simple",
            )
            parent = self.view
            if parent is not None and hasattr(parent, "apply_simplified"):
                await parent.apply_simplified(interaction)
                return
            await interaction.response.send_message(
                content=(
                    "สลับเป็นโหมดอ่านง่ายแล้ว เปิดหน้าจอนี้ใหม่หรือเลือก Learning Home"
                    if self.language == "thai"
                    else "Switched to simple reading. Reopen this screen or choose Learning Home."
                ),
                ephemeral=True,
            )
            return

        # home
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        if progress.get("onboarding_complete"):
            await interaction.response.edit_message(
                content=None,
                embed=learning_path_embed(progress),
                view=LearningHomeView(
                    self.user_id,
                    self.username,
                    progress,
                ),
            )
            return
        preferences = get_user_preferences(
            self.user_id,
            self.username,
            store_path,
        )
        tutorial = TutorialView(
            self.user_id,
            self.username,
            progress.get("experience_level", "beginner"),
            preferences.get("language", self.language),
            preferences.get("reading_mode", "simple"),
        )
        await interaction.response.edit_message(
            content=None,
            embed=tutorial._current_embed(),
            view=tutorial,
        )
