"""Deterministic market conditions, correlations, and educational risk metrics."""

from __future__ import annotations

import hashlib
import math
import random
import statistics
from datetime import date, timedelta
from functools import lru_cache
from typing import Any, Iterable


MARKET_EPOCH = date(2026, 1, 1)
TRADING_DAYS_PER_YEAR = 252
BENCHMARK_SYMBOL = "SIMBROAD"
BENCHMARK_NAME = "Simulated Broad Market Index"
BENCHMARK_BASE_VALUE = 1_000.0

MARKET_CONDITIONS = {
    "growth": {
        "english": "Growth",
        "thai": "เศรษฐกิจเติบโต",
        "daily_drift": 0.00045,
        "daily_volatility": 0.007,
        "inflation_rate": 0.022,
        "cash_rate": 0.020,
        "explanation": "Demand and earnings are generally expanding, although individual companies can still fall.",
        "explanation_thai": "อุปสงค์และกำไรโดยรวมกำลังเติบโต แต่บริษัทแต่ละแห่งยังสามารถปรับตัวลงได้",
    },
    "recession": {
        "english": "Recession",
        "thai": "เศรษฐกิจถดถอย",
        "daily_drift": -0.00055,
        "daily_volatility": 0.011,
        "inflation_rate": 0.012,
        "cash_rate": 0.010,
        "explanation": "Demand is weakening, so cyclical businesses tend to face more pressure than defensive ones.",
        "explanation_thai": "อุปสงค์กำลังอ่อนตัว ธุรกิจตามวัฏจักรจึงมักถูกกดดันมากกว่าธุรกิจเชิงรับ",
    },
    "inflation": {
        "english": "Inflation",
        "thai": "เงินเฟ้อสูง",
        "daily_drift": -0.00010,
        "daily_volatility": 0.010,
        "inflation_rate": 0.060,
        "cash_rate": 0.050,
        "explanation": "Prices and interest rates are elevated; nominal gains may buy less in real terms.",
        "explanation_thai": "ระดับราคาและดอกเบี้ยสูงขึ้น กำไรตัวเลขจึงอาจมีกำลังซื้อน้อยลงเมื่อหักเงินเฟ้อ",
    },
    "panic": {
        "english": "Panic",
        "thai": "ภาวะตื่นตระหนก",
        "daily_drift": -0.00300,
        "daily_volatility": 0.025,
        "inflation_rate": 0.030,
        "cash_rate": 0.005,
        "explanation": "Risk aversion and forced selling can make many assets fall together for a short period.",
        "explanation_thai": "ความกลัวความเสี่ยงและแรงขายเร่งด่วนอาจทำให้สินทรัพย์หลายชนิดลดลงพร้อมกันในช่วงสั้น",
    },
    "recovery": {
        "english": "Recovery",
        "thai": "เศรษฐกิจฟื้นตัว",
        "daily_drift": 0.00100,
        "daily_volatility": 0.014,
        "inflation_rate": 0.028,
        "cash_rate": 0.020,
        "explanation": "Conditions are improving after weakness, but rebounds are uneven and volatile.",
        "explanation_thai": "สภาวะกำลังดีขึ้นหลังช่วงอ่อนแอ แต่การฟื้นตัวไม่สม่ำเสมอและยังผันผวน",
    },
}

# One deterministic 252-market-day cycle. The cycle repeats so classroom
# exercises remain stable without requiring live economic data.
CONDITION_CYCLE = (
    ("growth", 70),
    ("inflation", 45),
    ("recession", 55),
    ("panic", 12),
    ("recovery", 70),
)

SECTOR_GROUP_BY_SYMBOL = {
    "SIMTECH": "innovation",
    "SIMNOVA": "innovation",
    "SIMAI": "innovation",
    "SIMCYBR": "innovation",
    "SIMGAME": "innovation",
    "SIMTEL": "innovation",
    "SIMAUTO": "cyclical",
    "SIMLOGI": "cyclical",
    "SIMMAT": "cyclical",
    "SIMAERO": "cyclical",
    "SIMRETL": "cyclical",
    "SIMFOOD": "defensive",
    "SIMMED": "defensive",
    "SIMBIO": "defensive",
    "SIMWATR": "defensive",
    "SIMGREEN": "real_assets",
    "SIMGOLD": "real_assets",
    "SIMREIT": "real_assets",
    "SIMBOND": "rates_income",
    "SIMFIN": "rates_income",
    "SIMVALUE": "diversified",
}

SECTOR_SENSITIVITY = {
    "growth": {
        "innovation": 0.00030,
        "cyclical": 0.00020,
        "defensive": -0.00005,
        "real_assets": 0.00005,
        "rates_income": 0.00005,
        "diversified": 0.0,
    },
    "inflation": {
        "innovation": -0.00030,
        "cyclical": -0.00010,
        "defensive": 0.00005,
        "real_assets": 0.00035,
        "rates_income": -0.00015,
        "diversified": 0.0,
    },
    "recession": {
        "innovation": -0.00015,
        "cyclical": -0.00040,
        "defensive": 0.00015,
        "real_assets": -0.00010,
        "rates_income": 0.00020,
        "diversified": 0.0,
    },
    "panic": {
        "innovation": -0.00050,
        "cyclical": -0.00060,
        "defensive": 0.00015,
        "real_assets": -0.00010,
        "rates_income": 0.00025,
        "diversified": 0.0,
    },
    "recovery": {
        "innovation": 0.00035,
        "cyclical": 0.00050,
        "defensive": -0.00005,
        "real_assets": 0.00010,
        "rates_income": -0.00005,
        "diversified": 0.0,
    },
}

MARKET_BETA = {
    "innovation": 1.18,
    "cyclical": 1.10,
    "defensive": 0.72,
    "real_assets": 0.82,
    "rates_income": 0.45,
    "diversified": 0.92,
}

COMPANY_EVENT_LABELS = (
    ("wins a major customer contract", "ได้สัญญาลูกค้ารายใหญ่", 1.0),
    ("reports a product delay", "รายงานความล่าช้าของผลิตภัณฑ์", -1.0),
    ("improves its operating margin", "ปรับอัตรากำไรจากการดำเนินงานดีขึ้น", 1.0),
    ("faces an unexpected regulatory review", "เผชิญการตรวจสอบจากหน่วยงานกำกับที่ไม่คาดคิด", -1.0),
    ("launches a well-received product", "เปิดตัวผลิตภัณฑ์ที่ได้รับการตอบรับดี", 1.0),
    ("warns that input costs are rising", "เตือนว่าต้นทุนวัตถุดิบกำลังเพิ่มขึ้น", -1.0),
)


def stable_seed(value: Any) -> int | None:
    """Normalize a numeric or text classroom seed to a reproducible 32-bit int."""
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    try:
        parsed = int(text, 10)
    except ValueError:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        parsed = int.from_bytes(digest[:8], "big")
    return parsed % (2**32)


def seeded_random(namespace: str, current: date) -> random.Random:
    digest = hashlib.sha256(
        f"{namespace}:{current.isoformat()}".encode("utf-8")
    ).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def iter_market_days(start_exclusive: date, end_inclusive: date) -> Iterable[date]:
    current = start_exclusive + timedelta(days=1)
    while current <= end_inclusive:
        if current.weekday() < 5:
            yield current
        current += timedelta(days=1)


@lru_cache(maxsize=4096)
def trading_day_index(current: date) -> int:
    if current <= MARKET_EPOCH:
        return 0
    return sum(1 for _ in iter_market_days(MARKET_EPOCH, current))


@lru_cache(maxsize=4096)
def market_condition(current: date) -> dict[str, Any]:
    offset = trading_day_index(current) % sum(days for _, days in CONDITION_CYCLE)
    cumulative = 0
    key = "growth"
    for candidate, days in CONDITION_CYCLE:
        cumulative += days
        if offset < cumulative:
            key = candidate
            break
    return {"key": key, **MARKET_CONDITIONS[key]}


def sector_group(symbol: str, sector: str = "") -> str:
    return SECTOR_GROUP_BY_SYMBOL.get(str(symbol).upper(), "diversified")


@lru_cache(maxsize=4096)
def daily_market_return(current: date) -> float:
    condition = market_condition(current)
    rng = seeded_random("broad-market", current)
    result = condition["daily_drift"] + condition["daily_volatility"] * rng.gauss(0.0, 1.0)
    cap = 0.18 if condition["key"] == "panic" else 0.10
    return max(-cap, min(cap, result))


@lru_cache(maxsize=16384)
def daily_sector_return(group: str, current: date) -> float:
    condition = market_condition(current)
    normalized = group if group in MARKET_BETA else "diversified"
    rng = seeded_random(f"sector:{normalized}", current)
    shared_noise = 0.0045 * rng.gauss(0.0, 1.0)
    return SECTOR_SENSITIVITY[condition["key"]][normalized] + shared_noise


@lru_cache(maxsize=32768)
def company_event(symbol: str, current: date, is_company: bool) -> dict[str, Any] | None:
    if not is_company:
        return None
    rng = seeded_random(f"company-event:{str(symbol).upper()}", current)
    if rng.random() >= 0.028:
        return None
    label, label_thai, direction = COMPANY_EVENT_LABELS[
        rng.randrange(len(COMPANY_EVENT_LABELS))
    ]
    impact = direction * rng.uniform(0.012, 0.045)
    return {
        "scope": "company",
        "symbol": str(symbol).upper(),
        "date": current.isoformat(),
        "label": label,
        "label_thai": label_thai,
        "impact": impact,
    }


@lru_cache(maxsize=65536)
def daily_asset_components(
    symbol: str,
    sector: str,
    annual_drift: float,
    annual_volatility: float,
    is_company: bool,
    current: date,
) -> dict[str, Any]:
    group = sector_group(symbol, sector)
    market_component = MARKET_BETA[group] * daily_market_return(current)
    sector_component = 0.55 * daily_sector_return(group, current)
    idiosyncratic_rng = seeded_random(f"asset:{str(symbol).upper()}", current)
    idiosyncratic = (
        max(0.0, float(annual_volatility))
        * 0.42
        / math.sqrt(TRADING_DAYS_PER_YEAR)
        * idiosyncratic_rng.gauss(0.0, 1.0)
    )
    alpha = (float(annual_drift) - 0.06) / TRADING_DAYS_PER_YEAR
    event = company_event(symbol, current, is_company)
    event_component = float(event["impact"]) if event else 0.0
    total = market_component + sector_component + idiosyncratic + alpha + event_component
    condition = market_condition(current)
    cap = 0.22 if condition["key"] == "panic" else 0.16
    return {
        "market": market_component,
        "sector": sector_component,
        "company": idiosyncratic + event_component,
        "event": event,
        "total": max(-cap, min(cap, total)),
        "sector_group": group,
        "condition": condition,
    }


@lru_cache(maxsize=4096)
def benchmark_daily_return(current: date) -> float:
    sector_average = statistics.fmean(
        daily_sector_return(group, current)
        for group in MARKET_BETA
        if group != "diversified"
    )
    result = daily_market_return(current) + 0.20 * sector_average
    condition = market_condition(current)
    cap = 0.18 if condition["key"] == "panic" else 0.10
    return max(-cap, min(cap, result))


@lru_cache(maxsize=4096)
def benchmark_value(current: date) -> float:
    value = BENCHMARK_BASE_VALUE
    for market_day in iter_market_days(MARKET_EPOCH, current):
        value *= 1.0 + benchmark_daily_return(market_day)
    return round(max(1.0, value), 4)


def scenario_condition(seed: int, tone: str = "mixed") -> str:
    rng = random.Random(int(seed) ^ 0x5EEDBEEF)
    tone_key = str(tone).lower()
    if "bull" in tone_key:
        weights = [0.42, 0.08, 0.12, 0.08, 0.30]
    elif "bear" in tone_key:
        weights = [0.08, 0.38, 0.18, 0.28, 0.08]
    else:
        weights = [0.22, 0.20, 0.22, 0.16, 0.20]
    return rng.choices(
        ["growth", "recession", "inflation", "panic", "recovery"],
        weights=weights,
        k=1,
    )[0]


def inflation_factor(start_exclusive: date, end_inclusive: date) -> float:
    factor = 1.0
    for market_day in iter_market_days(start_exclusive, end_inclusive):
        annual_rate = market_condition(market_day)["inflation_rate"]
        factor *= 1.0 + annual_rate / TRADING_DAYS_PER_YEAR
    return factor


def path_risk_metrics(
    daily_returns: Iterable[float],
    daily_cash_rates: Iterable[float] | None = None,
) -> dict[str, float | None]:
    returns = [float(value) for value in daily_returns]
    cash_rates = [float(value) for value in (daily_cash_rates or [])]
    if not returns:
        return {
            "max_drawdown": 0.0,
            "annualized_volatility": 0.0,
            "risk_adjusted_return": None,
        }

    value = 1.0
    peak = 1.0
    max_drawdown = 0.0
    for daily_return in returns:
        value *= 1.0 + daily_return
        peak = max(peak, value)
        max_drawdown = min(max_drawdown, value / peak - 1.0)

    daily_volatility = statistics.pstdev(returns) if len(returns) > 1 else 0.0
    annualized_volatility = daily_volatility * math.sqrt(TRADING_DAYS_PER_YEAR)
    average_cash = statistics.fmean(cash_rates) if cash_rates else 0.0
    risk_adjusted = None
    if daily_volatility > 1e-12:
        risk_adjusted = (
            (statistics.fmean(returns) - average_cash)
            / daily_volatility
            * math.sqrt(TRADING_DAYS_PER_YEAR)
        )
    return {
        "max_drawdown": max_drawdown,
        "annualized_volatility": annualized_volatility,
        "risk_adjusted_return": risk_adjusted,
    }
