# Daily_News.py
# Lightweight cache for AI-generated fictional practice headlines.
import json, datetime
from pathlib import Path
from typing import List
from openai import OpenAI

DATA_ROOT = Path(__file__).resolve().parents[1] / "data"
NEWS_DIR  = DATA_ROOT / "news"
NEWS_DIR.mkdir(parents=True, exist_ok=True)

def _today_key() -> str:
    # Asia/Bangkok-ish without tz: use local date
    return datetime.date.today().isoformat()

def _file_for_today() -> Path:
    return NEWS_DIR / f"{_today_key()}.json"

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
    fp = _file_for_today()
    if fp.exists():
        try:
            payload = json.loads(fp.read_text(encoding="utf-8"))
            return [_practice_item(item) for item in payload if isinstance(item, dict)]
        except Exception:
            return []
    return []

def seconds_until_next_refresh(hh: int, mm: int) -> int:
    now = datetime.datetime.now()
    tgt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if tgt <= now:
        tgt = tgt + datetime.timedelta(days=1)
    return int((tgt - now).total_seconds())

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
        import json as _json
        items = _json.loads(r.choices[0].message.content.replace("'", '"'))
        # Cap and force every generated item into the fictional-material schema.
        key = _today_key()
        for it in items:
            it["published"] = key
        items = [_practice_item(item) for item in items[:12] if isinstance(item, dict)]
    except Exception:
        items = [_practice_item({
            "headline": "สถานการณ์สมมติ: ตลาดผันผวนเมื่อแนวโน้มดอกเบี้ยไม่ชัดเจน",
            "blurb": "แบบฝึกนี้สมมติให้แรงซื้อขายลดลงจากความไม่แน่นอน",
            "published": _today_key(),
        })]

    fp = _file_for_today()
    fp.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return items

def generate_daily_news(ai: OpenAI, model_id: str) -> List[dict]:
    return [_practice_item({
        "headline": "สถานการณ์สมมติ: ภาพรวมตลาดเคลื่อนไหวผสมกัน",
        "blurb": "แบบฝึกนี้สมมติให้สินทรัพย์หลายกลุ่มตอบสนองต่างกัน",
        "published": _today_key(),
    })]
