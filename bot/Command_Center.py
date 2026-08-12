"""Single source of truth for the bot's user-facing command documentation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class CommandCategory:
    id: str
    emoji: str
    title: str
    description: str


@dataclass(frozen=True)
class CommandEntry:
    name: str
    category: str
    summary: str
    usage: str
    details: str
    keywords: tuple[str, ...] = ()
    admin_only: bool = False


CATEGORIES = (
    CommandCategory(
        "getting_started",
        "🚀",
        "เริ่มต้นและช่วยเหลือ",
        "ทำความรู้จักบอตและเริ่มเส้นทางสำหรับผู้ใช้ใหม่",
    ),
    CommandCategory(
        "learning",
        "🎓",
        "การเรียนและความก้าวหน้า",
        "บทเรียน ภารกิจ คำศัพท์ และเหรียญการเรียนรู้",
    ),
    CommandCategory(
        "simulation",
        "🧪",
        "การฝึกและตลาดจำลอง",
        "ฝึกตัดสินใจและเล่นสถานการณ์ลงทุนโดยไม่ใช้เงินจริง",
    ),
    CommandCategory(
        "knowledge",
        "📚",
        "ข้อมูลและคลังความรู้",
        "ถามความรู้ที่มีแหล่งอ้างอิงและอ่านข่าวตลาด",
    ),
    CommandCategory(
        "community",
        "👥",
        "โปรไฟล์และชุมชน",
        "ดูสถิติส่วนตัวและอันดับในเซิร์ฟเวอร์",
    ),
    CommandCategory(
        "administration",
        "🛠️",
        "เครื่องมือผู้ดูแล",
        "บทบาท การดูแลนักเรียน ข้อมูล และเครื่องมือระบบ",
    ),
)


COMMANDS = (
    CommandEntry(
        "help",
        "getting_started",
        "เปิดศูนย์รวมคำสั่ง ข้อมูลบอต และทางลัดการตั้งค่า",
        "/help [command:ชื่อคำสั่ง]",
        "ไม่ระบุชื่อเพื่อดูสิบคำสั่งหลักและเลือกหมวดจากเมนู ปุ่มในหน้าจอเปิดข้อมูลบอต การตั้งค่า และแบบฟอร์มผลตอบรับ Closed Beta แบบส่วนตัวได้ ค้นชื่อคำสั่งเดิม เช่น `invest` เพื่อดูว่าฟีเจอร์ย้ายไปศูนย์ใด",
        (
            "ช่วยเหลือ",
            "คำสั่ง",
            "command center",
            "menu",
            "about",
            "เกี่ยวกับ",
            "version",
            "feedback",
            "beta",
        ),
    ),
    CommandEntry(
        "about",
        "getting_started",
        "ดูภาพรวม ภารกิจ ความสามารถ ความปลอดภัย และเวอร์ชันของบอต",
        "/about",
        "แสดงว่า Invest Learning Bot คืออะไร สิ่งที่ผู้ใช้จะได้เรียนรู้ ฟีเจอร์จำลอง คำเตือนว่าไม่ใช่เงินจริง วิธีเริ่มต้น และเวอร์ชันปัจจุบัน",
        (
            "เกี่ยวกับ",
            "bot information",
            "overview",
            "version",
            "ข้อมูลบอต",
        ),
    ),
    CommandEntry(
        "settings",
        "getting_started",
        "Choose language, reading style, charts, privacy, and personal-data controls",
        "/settings",
        "English is the default. Choose English or Thai for generated teaching content, simple or standard detail, charts or text only, and private or public replies. Learning progress is global across servers; ranking visibility stays per server. You can privately export or permanently delete your global data, or leave one server without deleting progress.",
        (
            "ตั้งค่า",
            "language",
            "english",
            "thai",
            "accessibility",
            "privacy",
            "text only",
            "export",
            "delete data",
            "อ่านง่าย",
        ),
    ),
    CommandEntry(
        "server-settings",
        "getting_started",
        "Optional server defaults for join acknowledgement and leaderboards",
        "/server-settings",
        "Servers work with zero configuration. Manage Server members may optionally set join acknowledgement to compact, silent, or full, and enable the opt-in learning board (off by default). Learners still control their own ranking visibility, and boards stay hidden until enough learners opt in.",
        (
            "server settings",
            "join message",
            "leaderboard",
            "ตั้งค่าเซิร์ฟเวอร์",
        ),
    ),
    CommandEntry(
        "start",
        "getting_started",
        "Begin learning and open the new-user tutorial",
        "/start",
        "No Student role or administrator action is required. Creates or opens your global learner profile, then continues the tutorial. Portfolio and simulation unlock after tutorial completion.",
        ("เริ่ม", "onboarding", "beginner", "tutorial", "สมัครเรียน"),
    ),
    CommandEntry(
        "learn",
        "learning",
        "เปิด Learning Hub สำหรับเลือกบทเรียน ภารกิจ เหรียญ และคำศัพท์",
        "/learn",
        "ใช้เมนูเลือกบทเป็นทางนำหลัก ผู้ใช้เลือกบทใดก็ได้ด้วยตนเอง เลือกหรือลบจุดประสงค์เพื่อดูป้ายบทที่เกี่ยวข้อง และกด Continue where I stopped เพื่อกลับไปยังบทที่ยังเรียนไม่จบ ส่วนปุ่มเสริมใช้ดูเส้นทาง ภารกิจ เหรียญ ค้นคำศัพท์ และเปิด ℹ️ Info เพื่อดูวิธีใช้แบบส่วนตัว",
        (
            "เรียน",
            "หลักสูตร",
            "progress",
            "lesson",
            "missions",
            "achievements",
            "ภารกิจ",
            "เหรียญ",
        ),
    ),
    CommandEntry(
        "portfolio",
        "simulation",
        "เปิด Portfolio Center แบบแบ่งส่วนเพื่อลดจำนวนปุ่ม",
        "/portfolio [user:ผู้ใช้]",
        "หน้าหลักมี ตลาด, ซื้อขาย, ทบทวน, ข้ามเวลา และ ℹ️ Info ส่วนทบทวนกระทบยอด P&L จากราคา ค่าธรรมเนียม Spread, Slippage เงินปันผล ยอดขายที่รับรู้ และสถานะคงเหลือ พร้อมจำนวนเงินและเปอร์เซ็นต์ แสดงการจัดสรรตามภาคส่วน/ประเภท เตือนชื่อที่ต่างแต่มีปัจจัยร่วม ทดสอบบริษัทใหญ่สุดลดลง 10%, 25% หรือ 50% เทียบดัชนีตลาดกว้าง และสร้างรายงานรายเดือนเมื่อผู้ใช้เลือก ข้ามเวลาได้ถึง 1 ปีพร้อมดอกเบี้ยและการแตกหุ้นแบบมูลค่าไม่เปลี่ยน การดูพอร์ตผู้อื่นไม่มีปุ่มควบคุม",
        (
            "พอร์ต",
            "holdings",
            "allocation",
            "market",
            "buy",
            "sell",
            "riskcheck",
            "journal",
            "ตลาด",
            "ซื้อ",
            "ขาย",
        ),
    ),
    CommandEntry(
        "simulate",
        "simulation",
        "เริ่มสถานการณ์ห้าวันกับบริษัทจากตลาดจำลอง",
        "/simulate",
        "คำสั่งเปิดแบบฟอร์มขนาดสถานะและเมล็ดแบบฝึกชั้นเรียนที่ไม่บังคับ เมล็ดเดียวกันจะทำซ้ำบริษัท ข่าวหลัก กราฟ ภาวะตลาด และผลห้าวัน ผู้ใช้จะเห็นเหตุการณ์แยกระดับบริษัท กลุ่ม และตลาด พร้อมเทียบดัชนีตลาดกว้าง Drawdown ความผันผวน และผลตอบแทนปรับความเสี่ยง แล้วเลือก Buy พักเงินสด หรือขอข้อมูลเพิ่ม ปุ่ม ℹ️ Info อธิบายความหมายก่อนตัดสินใจ",
        (
            "ลงทุน",
            "trade",
            "simulation",
            "amount",
            "invest",
            "five day",
            "ห้าวัน",
        ),
    ),
    CommandEntry(
        "research",
        "knowledge",
        "เปิด Research Center สำหรับคำถามที่มีแหล่งอ้างอิง ห้องปฏิบัติการข่าวสมมติ คำศัพท์ และหัวข้อไทย",
        "/research",
        "ใช้ปุ่มถามคลังความรู้ที่มีเวอร์ชันและวันที่ทบทวน คำตอบแสดงสถานะอ้างอิงและให้คะแนน Helpful, Unclear หรือ Incorrect แบบส่วนตัวได้ ห้องปฏิบัติการข่าวสมมติแยกจากความรู้มีแหล่งอ้างอิงอย่างชัดเจน ระบบไม่เดาเมื่อหลักฐานไม่พอ",
        (
            "ถาม",
            "rag",
            "knowledge",
            "อ้างอิง",
            "SET",
            "ก.ล.ต.",
            "SEC",
            "askinvest",
            "dailynews",
            "glossary",
            "ข่าว",
            "ศัพท์",
        ),
    ),
    CommandEntry(
        "profile",
        "community",
        "ดูโปรไฟล์ ความก้าวหน้า และอันดับการเรียน",
        "/profile [user:ผู้ใช้]",
        "ไม่ระบุผู้ใช้เพื่อดูโปรไฟล์ตัวเองพร้อมอันดับหลักจากบทเรียน การทบทวน แผนความเสี่ยง การกระจาย และการมีส่วนร่วม เลือกหมวดได้อย่างอิสระ มูลค่าจำลองเป็นมุมมองเสริมเพื่อความบันเทิงเท่านั้นและไม่มีผลต่ออันดับการเรียน ซ่อนหรือแสดงตัวเองในทุกอันดับได้ทุกเมื่อผ่าน /settings",
        ("โปรไฟล์", "stats", "xp", "leaderboard", "อันดับ", "ranking"),
    ),
    CommandEntry(
        "dashboard",
        "administration",
        "จัดการนักเรียน บทบาท ข้อมูล และดัชนีความรู้",
        "/dashboard [student:สมาชิก]",
        "Discord ซ่อนคำสั่งนี้จากผู้ใช้ทั่วไป และบอตตรวจ Discord ID กับไฟล์ BOT_ADMINS.txt อีกชั้น File Admin จัดการข้อมูลและบทบาท ดู audit log ผลตอบรับ Closed Beta รายงานหมวด RAG ที่ตอบไม่ได้ พื้นที่ค้นคืนอ่อน ผลแยกภาษา และสถานะทบทวนหรือลิงก์อ้างอิงได้ การรีเซ็ตต้องยืนยันทุกครั้ง",
        (
            "admin",
            "teacher",
            "dashboard",
            "learning activity",
            "ผู้เรียน",
            "roles",
            "student data",
            "money",
            "reset",
            "audit",
            "rebuildkb",
            "index",
            "feedback",
            "beta",
            "คลังความรู้",
        ),
        admin_only=True,
    ),
)


CATEGORY_BY_ID = {category.id: category for category in CATEGORIES}
COMMAND_BY_NAME = {command.name: command for command in COMMANDS}


def commands_for_category(category_id: str) -> tuple[CommandEntry, ...]:
    return tuple(
        command
        for command in COMMANDS
        if command.category == category_id
    )


def find_command(query: str | None) -> CommandEntry | None:
    normalized = (query or "").strip().lower().lstrip("/")
    if not normalized:
        return None
    if normalized in COMMAND_BY_NAME:
        return COMMAND_BY_NAME[normalized]
    matches = search_commands(normalized, limit=1)
    return matches[0] if matches else None


def search_commands(query: str | None, limit: int = 25) -> list[CommandEntry]:
    normalized = (query or "").strip().lower().lstrip("/")
    if not normalized:
        return list(COMMANDS[:limit])

    scored = []
    for command in COMMANDS:
        searchable = " ".join(
            (
                command.name,
                command.summary,
                command.details,
                *command.keywords,
            )
        ).lower()
        if normalized == command.name:
            score = 100
        elif command.name.startswith(normalized):
            score = 80
        elif any(
            normalized == keyword.lower()
            for keyword in command.keywords
        ):
            score = 70
        elif normalized in command.name:
            score = 60
        elif normalized in searchable:
            score = 40
        else:
            continue
        scored.append((score, command.name, command))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [item[2] for item in scored[: max(0, limit)]]


def validate_command_coverage(
    registered_names: Iterable[str],
) -> tuple[set[str], set[str]]:
    registered = set(registered_names)
    documented = set(COMMAND_BY_NAME)
    return registered - documented, documented - registered
