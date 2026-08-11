# Daily_News.py
# Lightweight cache for AI-generated fictional practice headlines.
import ast
import datetime
import json
import math
from pathlib import Path
from typing import List
from zoneinfo import ZoneInfo

from openai import OpenAI

DATA_ROOT = Path(__file__).resolve().parents[1] / "data"
NEWS_DIR  = DATA_ROOT / "news"
NEWS_DIR.mkdir(parents=True, exist_ok=True)
BANGKOK_TIMEZONE = ZoneInfo("Asia/Bangkok")

def _today_key() -> str:
    return datetime.datetime.now(BANGKOK_TIMEZONE).date().isoformat()

def _news_directory(data_dir: Path | None = None) -> Path:
    base = Path(data_dir) if data_dir is not None else DATA_ROOT
    directory = base if base.name.casefold() == "news" else base / "news"
    directory.mkdir(parents=True, exist_ok=True)
    return directory

def _file_for_today(data_dir: Path | None = None) -> Path:
    return _news_directory(data_dir) / f"{_today_key()}.json"

def _parse_news_payload(content: object) -> list:
    """Parse JSON or a safe Python-style list without corrupting apostrophes."""
    text = str(content or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        payload = ast.literal_eval(text)
    if not isinstance(payload, list):
        raise ValueError("generated news payload must be a list")
    return payload

def _practice_item(raw: dict) -> dict:
    return {
        "headline": str(raw.get("headline", "หัวข้อฝึกวิเคราะห์ตลาด"))[:180],
        "blurb": str(raw.get("blurb", "สถานการณ์สมมติสำหรับฝึกวิเคราะห์"))[:500],
        "source": "AI-generated fictional practice material",
        "published": str(raw.get("published", _today_key()))[:10],
        "material_type": "generated_practice_news",
        "is_sourced": False,
    }

def load_today_news(data_dir: Path) -> List[dict]:
    fp = _file_for_today(data_dir)
    if fp.exists():
        try:
            payload = json.loads(fp.read_text(encoding="utf-8"))
            return [_practice_item(item) for item in payload if isinstance(item, dict)]
        except Exception:
            return []
    return []

def seconds_until_next_refresh(
    hh: int,
    mm: int,
    now: datetime.datetime | None = None,
) -> int:
    if not 0 <= int(hh) <= 23 or not 0 <= int(mm) <= 59:
        raise ValueError("refresh time must be a valid 24-hour hour and minute")
    now = now or datetime.datetime.now(BANGKOK_TIMEZONE)
    if now.tzinfo is None:
        now = now.replace(tzinfo=BANGKOK_TIMEZONE)
    else:
        now = now.astimezone(BANGKOK_TIMEZONE)
    tgt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if tgt <= now:
        tgt = tgt + datetime.timedelta(days=1)
    return max(1, math.ceil((tgt - now).total_seconds()))

def refresh_daily_news_real(ai: OpenAI, model_id: str, data_dir: Path) -> List[dict]:
    # Backward-compatible function name; the content is deliberately not live news.
    sys = (
        "สร้างหัวข้อข่าวตลาดสมมติสำหรับแบบฝึกการลงทุนเป็นภาษาไทย "
        "ห้ามกล่าวว่าเป็นข่าวจริง ข่าวสด หรือเหตุการณ์ที่เกิดขึ้นจริง"
    )
    user = (
        "สร้างสถานการณ์ข่าวสมมติ 8-12 ชิ้นเกี่ยวกับหุ้น ตราสารหนี้ สินค้าโภคภัณฑ์ "
        "หรือดอกเบี้ยเพื่อฝึกวิเคราะห์ ตอบ JSON: "
        "[{'headline':..., 'blurb':..., 'published':'YYYY-MM-DD'}]"
    )
    try:
        r = ai.chat.completions.create(
            model=model_id,
            messages=[{"role":"system","content":sys},{"role":"user","content":user}],
            temperature=0.5,
            max_tokens=700
        )
        items = _parse_news_payload(r.choices[0].message.content)
        # Cap and force every generated item into the fictional-material schema.
        key = _today_key()
        normalized = []
        for item in items[:12]:
            if not isinstance(item, dict):
                continue
            item = dict(item)
            item["published"] = key
            normalized.append(_practice_item(item))
        if not normalized:
            raise ValueError("generated news payload contains no usable items")
        items = normalized
    except Exception:
        items = [_practice_item({
            "headline": "สถานการณ์สมมติ: ตลาดผันผวนเมื่อแนวโน้มดอกเบี้ยไม่ชัดเจน",
            "blurb": "แบบฝึกนี้สมมติให้แรงซื้อขายลดลงจากความไม่แน่นอน",
            "published": _today_key(),
        })]

    fp = _file_for_today(data_dir)
    fp.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return items

def generate_daily_news(ai: OpenAI, model_id: str) -> List[dict]:
    return [_practice_item({
        "headline": "สถานการณ์สมมติ: ภาพรวมตลาดเคลื่อนไหวผสมกัน",
        "blurb": "แบบฝึกนี้สมมติให้สินทรัพย์หลายกลุ่มตอบสนองต่างกัน",
        "published": _today_key(),
    })]
