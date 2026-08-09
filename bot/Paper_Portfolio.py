"""Deterministic fictional market and paper-portfolio calculations."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from typing import Any, Dict
from zoneinfo import ZoneInfo

from .Market_Realism import (
    BENCHMARK_NAME,
    BENCHMARK_SYMBOL,
    MARKET_EPOCH,
    TRADING_DAYS_PER_YEAR,
    benchmark_value,
    daily_asset_components,
    inflation_factor,
    iter_market_days,
    market_condition,
    path_risk_metrics,
    sector_group,
)
from .Market_Content import asset_content


BANGKOK_TIMEZONE = ZoneInfo("Asia/Bangkok")
MARKET_START_DATE = MARKET_EPOCH
MINIMUM_TRADE = 10
COMMISSION_RATE = 0.001
MAX_TIME_SKIP_MARKET_DAYS = 252


class PortfolioError(ValueError):
    """A user-correctable paper-portfolio error."""


@dataclass(frozen=True)
class SimulatedAsset:
    symbol: str
    name: str
    asset_class: str
    sector: str
    base_price: float
    annual_drift: float
    annual_volatility: float
    spread_bps: int
    description: str
    is_company: bool = False


ASSETS = (
    SimulatedAsset(
        "SIMTECH",
        "Future Tech Learning Fund",
        "หุ้น",
        "เทคโนโลยี",
        120.0,
        0.08,
        0.32,
        20,
        "กองหุ้นเทคโนโลยีจำลองที่เติบโตสูงและผันผวนสูง",
    ),
    SimulatedAsset(
        "SIMVALUE",
        "Broad Value Learning Fund",
        "หุ้น",
        "หลายอุตสาหกรรม",
        100.0,
        0.06,
        0.18,
        10,
        "กองหุ้นคุณค่าจำลองที่กระจายหลายอุตสาหกรรม",
    ),
    SimulatedAsset(
        "SIMGREEN",
        "Siam Green Energy",
        "หุ้น",
        "พลังงานสะอาด",
        65.0,
        0.07,
        0.35,
        25,
        "พัฒนาโซลาร์ฟาร์ม ระบบกักเก็บพลังงาน และขายไฟฟ้าสะอาด",
        True,
    ),
    SimulatedAsset(
        "SIMBOND",
        "Stable Bond Learning Fund",
        "ตราสารหนี้",
        "พันธบัตรคุณภาพสูง",
        80.0,
        0.03,
        0.06,
        6,
        "กองตราสารหนี้จำลองที่ผันผวนน้อยกว่าหุ้น",
    ),
    SimulatedAsset(
        "SIMGOLD",
        "Gold Learning Fund",
        "สินค้าโภคภัณฑ์",
        "ทองคำ",
        90.0,
        0.035,
        0.16,
        15,
        "กองทองคำจำลองสำหรับเรียนรู้สินทรัพย์ทางเลือก",
    ),
    SimulatedAsset(
        "SIMREIT",
        "Property Income Learning Fund",
        "อสังหาริมทรัพย์",
        "อาคารและคลังสินค้า",
        70.0,
        0.05,
        0.22,
        18,
        "กองอสังหาริมทรัพย์จำลองที่มีทั้งรายได้และความผันผวน",
    ),
    SimulatedAsset(
        "SIMNOVA",
        "Nova Cloud Systems",
        "หุ้น",
        "ซอฟต์แวร์คลาวด์",
        115.0,
        0.09,
        0.31,
        22,
        "พัฒนาซอฟต์แวร์คลาวด์ บัญชี และระบบจัดการสำหรับธุรกิจขนาดเล็ก",
        True,
    ),
    SimulatedAsset(
        "SIMFOOD",
        "Chao Phraya Foods",
        "หุ้น",
        "อาหารและเครื่องดื่ม",
        48.0,
        0.055,
        0.21,
        14,
        "ผลิตอาหารพร้อมรับประทาน เครื่องดื่ม และผลิตภัณฑ์โปรตีนทางเลือก",
        True,
    ),
    SimulatedAsset(
        "SIMMED",
        "Meridian Health Devices",
        "หุ้น",
        "อุปกรณ์การแพทย์",
        92.0,
        0.075,
        0.28,
        19,
        "ผลิตเครื่องตรวจวินิจฉัย อุปกรณ์ติดตามผู้ป่วย และระบบคลินิกดิจิทัล",
        True,
    ),
    SimulatedAsset(
        "SIMAUTO",
        "Atlas Mobility",
        "หุ้น",
        "ยานยนต์ไฟฟ้า",
        74.0,
        0.08,
        0.34,
        26,
        "ผลิตรถโดยสารไฟฟ้า แบตเตอรี่ และระบบชาร์จสำหรับขนส่งสาธารณะ",
        True,
    ),
    SimulatedAsset(
        "SIMTEL",
        "Horizon Networks",
        "หุ้น",
        "โทรคมนาคม",
        58.0,
        0.045,
        0.19,
        12,
        "ให้บริการโครงข่ายไฟเบอร์ ศูนย์ข้อมูล และการเชื่อมต่อสำหรับองค์กร",
        True,
    ),
    SimulatedAsset(
        "SIMLOGI",
        "RiverLink Logistics",
        "หุ้น",
        "โลจิสติกส์",
        66.0,
        0.06,
        0.24,
        16,
        "ให้บริการคลังสินค้า ห้องเย็น และขนส่งพัสดุช่วงสุดท้าย",
        True,
    ),
    SimulatedAsset(
        "SIMAI",
        "Vertex AI Services",
        "หุ้น",
        "ปัญญาประดิษฐ์",
        138.0,
        0.11,
        0.39,
        30,
        "สร้างระบบวิเคราะห์ข้อมูล ผู้ช่วย AI และระบบอัตโนมัติสำหรับองค์กร",
        True,
    ),
    SimulatedAsset(
        "SIMRETL",
        "UrbanCart Retail",
        "หุ้น",
        "ค้าปลีก",
        44.0,
        0.05,
        0.23,
        15,
        "ดำเนินร้านค้าปลีกและแพลตฟอร์มออนไลน์พร้อมบริการรับสินค้าที่สาขา",
        True,
    ),
    SimulatedAsset(
        "SIMMAT",
        "Terra Materials",
        "หุ้น",
        "วัสดุก่อสร้าง",
        81.0,
        0.052,
        0.25,
        17,
        "ผลิตปูนซีเมนต์คาร์บอนต่ำ ฉนวน และวัสดุก่อสร้างรีไซเคิล",
        True,
    ),
    SimulatedAsset(
        "SIMAERO",
        "Orion Aerospace",
        "หุ้น",
        "อากาศยาน",
        127.0,
        0.07,
        0.33,
        24,
        "ผลิตโดรนสำรวจ ชิ้นส่วนอากาศยาน และระบบควบคุมการบิน",
        True,
    ),
    SimulatedAsset(
        "SIMFIN",
        "BrightPay Finance",
        "หุ้น",
        "บริการทางการเงิน",
        53.0,
        0.065,
        0.29,
        20,
        "ให้บริการชำระเงินดิจิทัล สินเชื่อธุรกิจขนาดเล็ก และตรวจจับการทุจริต",
        True,
    ),
    SimulatedAsset(
        "SIMBIO",
        "Helix Biotech",
        "หุ้น",
        "เทคโนโลยีชีวภาพ",
        101.0,
        0.085,
        0.41,
        32,
        "วิจัยชุดตรวจทางห้องปฏิบัติการ เมล็ดพันธุ์ทนแล้ง และชีววัตถุ",
        True,
    ),
    SimulatedAsset(
        "SIMWATR",
        "AquaWorks Utilities",
        "หุ้น",
        "สาธารณูปโภคน้ำ",
        69.0,
        0.04,
        0.17,
        11,
        "ออกแบบระบบกรองน้ำ บำบัดน้ำเสีย และบริหารเครือข่ายประปา",
        True,
    ),
    SimulatedAsset(
        "SIMCYBR",
        "Sentinel Cybersecurity",
        "หุ้น",
        "ความปลอดภัยไซเบอร์",
        109.0,
        0.095,
        0.36,
        27,
        "ให้บริการเฝ้าระวังภัยไซเบอร์ ป้องกันข้อมูล และตอบสนองเหตุฉุกเฉิน",
        True,
    ),
    SimulatedAsset(
        "SIMGAME",
        "PixelWave Media",
        "หุ้น",
        "เกมและสื่อดิจิทัล",
        37.0,
        0.072,
        0.38,
        29,
        "พัฒนาเกมมือถือ สื่อสตรีมมิง และทรัพย์สินทางปัญญาดิจิทัล",
        True,
    ),
)

ASSET_BY_SYMBOL = {asset.symbol: asset for asset in ASSETS}

DIVIDEND_YIELDS = {
    "SIMTECH": 0.010,
    "SIMVALUE": 0.026,
    "SIMGREEN": 0.018,
    "SIMBOND": 0.036,
    "SIMGOLD": 0.0,
    "SIMREIT": 0.048,
    "SIMNOVA": 0.006,
    "SIMFOOD": 0.022,
    "SIMMED": 0.014,
    "SIMAUTO": 0.008,
    "SIMTEL": 0.032,
    "SIMLOGI": 0.016,
    "SIMAI": 0.0,
    "SIMRETL": 0.018,
    "SIMMAT": 0.024,
    "SIMAERO": 0.010,
    "SIMFIN": 0.025,
    "SIMBIO": 0.0,
    "SIMWATR": 0.030,
    "SIMCYBR": 0.0,
    "SIMGAME": 0.0,
}

# Fixed fictional actions make accounting exercises reproducible. A split changes
# units and per-unit price, never the position's underlying value at the split.
STOCK_SPLITS = (
    {"symbol": "SIMGREEN", "date": date(2026, 9, 10), "ratio": 1.5},
    {"symbol": "SIMAI", "date": date(2026, 10, 15), "ratio": 2.0},
    {"symbol": "SIMNOVA", "date": date(2026, 11, 16), "ratio": 2.0},
    {"symbol": "SIMCYBR", "date": date(2027, 3, 15), "ratio": 2.0},
)


def _market_date(value: str | date | None = None) -> date:
    if isinstance(value, date):
        current = value
    elif value:
        try:
            current = date.fromisoformat(str(value))
        except ValueError as exc:
            raise PortfolioError("วันที่ตลาดต้องอยู่ในรูปแบบ YYYY-MM-DD") from exc
    else:
        current = datetime.now(BANGKOK_TIMEZONE).date()
    return max(current, MARKET_START_DATE)


def current_market_date() -> str:
    """Return today's Bangkok date as the default simulated market date."""
    return _market_date().isoformat()


def normalize_market_date(value: str | date | None = None) -> str:
    """Validate and normalize a simulated market date for persistence."""
    return _market_date(value).isoformat()


def advance_market_date(
    as_of: str | date | None,
    market_days: int = 1,
) -> str:
    """Advance by trading days, skipping Saturday and Sunday."""
    try:
        remaining = int(market_days)
    except (TypeError, ValueError) as exc:
        raise PortfolioError("จำนวนวันตลาดต้องเป็นตัวเลขจำนวนเต็ม") from exc
    if remaining < 1:
        raise PortfolioError("ต้องข้ามเวลาอย่างน้อย 1 วันตลาด")
    if remaining > MAX_TIME_SKIP_MARKET_DAYS:
        raise PortfolioError(
            f"ข้ามเวลาได้สูงสุดครั้งละ {MAX_TIME_SKIP_MARKET_DAYS} วันตลาด"
        )

    current = _market_date(as_of)
    while remaining:
        current += timedelta(days=1)
        if current.weekday() < 5:
            remaining -= 1
    return current.isoformat()


def _previous_business_day(current: date) -> date:
    previous = current - timedelta(days=1)
    while previous.weekday() >= 5:
        previous -= timedelta(days=1)
    return max(previous, MARKET_START_DATE)


def _quarterly_distribution_date(year: int, month: int) -> date:
    current = date(year, month, 15)
    while current.weekday() >= 5:
        current += timedelta(days=1)
    return current


def _dividend_rate_on(asset: SimulatedAsset, current: date) -> float:
    annual_yield = DIVIDEND_YIELDS.get(asset.symbol, 0.0)
    if annual_yield <= 0 or current.month not in {3, 6, 9, 12}:
        return 0.0
    distribution_date = _quarterly_distribution_date(
        current.year,
        current.month,
    )
    return annual_yield / 4.0 if current == distribution_date else 0.0


def _split_ratio_on(symbol: str, current: date) -> float:
    ratio = 1.0
    for action in STOCK_SPLITS:
        if action["symbol"] == symbol and action["date"] == current:
            ratio *= float(action["ratio"])
    return ratio


@lru_cache(maxsize=65536)
def _price_on(asset: SimulatedAsset, target: date) -> float:
    price = asset.base_price
    current = MARKET_START_DATE + timedelta(days=1)
    while current <= target:
        if current.weekday() < 5:
            components = daily_asset_components(
                asset.symbol,
                asset.sector,
                asset.annual_drift,
                asset.annual_volatility,
                asset.is_company,
                current,
            )
            price = max(0.25, price * (1.0 + components["total"]))
            dividend_rate = _dividend_rate_on(asset, current)
            if dividend_rate > 0:
                price = max(0.25, price * (1.0 - dividend_rate))
            split_ratio = _split_ratio_on(asset.symbol, current)
            if split_ratio > 1.0:
                price = max(0.25, price / split_ratio)
        current += timedelta(days=1)
    return round(price, 4)


def get_asset(symbol: str) -> SimulatedAsset:
    normalized = str(symbol or "").strip().upper()
    asset = ASSET_BY_SYMBOL.get(normalized)
    if asset is None:
        available = ", ".join(ASSET_BY_SYMBOL)
        raise PortfolioError(
            f"ไม่พบสินทรัพย์ {normalized or '(ว่าง)'} เลือกจาก: {available}"
        )
    return asset


def quote_asset(
    symbol: str,
    as_of: str | date | None = None,
) -> Dict[str, Any]:
    asset = get_asset(symbol)
    market_date = _market_date(as_of)
    previous_date = _previous_business_day(market_date)
    price = _price_on(asset, market_date)
    previous_price = _price_on(asset, previous_date)
    change = price - previous_price
    change_pct = (change / previous_price * 100.0) if previous_price else 0.0
    components = daily_asset_components(
        asset.symbol,
        asset.sector,
        asset.annual_drift,
        asset.annual_volatility,
        asset.is_company,
        market_date,
    )
    condition = market_condition(market_date)
    localized = {
        language: asset_content(asset, language)
        for language in ("english", "thai")
    }
    return {
        "symbol": asset.symbol,
        "name": asset.name,
        "asset_class": asset.asset_class,
        "sector": asset.sector,
        "description": asset.description,
        "is_company": asset.is_company,
        "date": market_date.isoformat(),
        "price": price,
        "previous_price": previous_price,
        "change": change,
        "change_pct": change_pct,
        "spread_bps": asset.spread_bps,
        "annual_volatility": asset.annual_volatility,
        "dividend_yield": DIVIDEND_YIELDS.get(asset.symbol, 0.0),
        "sector_group": sector_group(asset.symbol, asset.sector),
        "market_condition": condition,
        "return_components": {
            "market": components["market"],
            "sector": components["sector"],
            "company": components["company"],
        },
        "company_event": components["event"],
        "localized": localized,
    }


def market_snapshot(as_of: str | date | None = None) -> list[Dict[str, Any]]:
    return [quote_asset(asset.symbol, as_of) for asset in ASSETS]


def benchmark_quote(as_of: str | date | None = None) -> Dict[str, Any]:
    market_date = _market_date(as_of)
    previous_date = _previous_business_day(market_date)
    value = benchmark_value(market_date)
    previous_value = benchmark_value(previous_date)
    change = value - previous_value
    return {
        "symbol": BENCHMARK_SYMBOL,
        "name": BENCHMARK_NAME,
        "date": market_date.isoformat(),
        "value": value,
        "previous_value": previous_value,
        "change": change,
        "change_pct": change / previous_value * 100.0 if previous_value else 0.0,
        "market_condition": market_condition(market_date),
    }


def normalize_holdings(raw: Any) -> Dict[str, Dict[str, float]]:
    if not isinstance(raw, dict):
        return {}
    normalized: Dict[str, Dict[str, float]] = {}
    for symbol, position in raw.items():
        normalized_symbol = str(symbol).upper()
        if normalized_symbol not in ASSET_BY_SYMBOL or not isinstance(position, dict):
            continue
        try:
            quantity = float(position.get("quantity", 0.0))
            cost_basis = float(position.get("cost_basis", 0.0))
            fee_basis = float(position.get("fee_basis", 0.0))
            spread_basis = float(position.get("spread_basis", 0.0))
            slippage_basis = float(position.get("slippage_basis", 0.0))
        except (TypeError, ValueError):
            continue
        if quantity <= 1e-8:
            continue
        cost_basis = max(0.0, cost_basis)
        fee_basis = max(0.0, min(cost_basis, fee_basis))
        spread_basis = max(
            0.0,
            min(max(0.0, cost_basis - fee_basis), spread_basis),
        )
        slippage_basis = max(
            0.0,
            min(
                max(0.0, cost_basis - fee_basis - spread_basis),
                slippage_basis,
            ),
        )
        try:
            price_basis = float(
                position.get(
                    "price_basis",
                    cost_basis - fee_basis - spread_basis - slippage_basis,
                )
            )
        except (TypeError, ValueError):
            price_basis = cost_basis - fee_basis - spread_basis - slippage_basis
        price_basis = max(0.0, price_basis)
        accounted = price_basis + fee_basis + spread_basis + slippage_basis
        # Legacy positions did not retain cost components. Any difference is
        # classified as opening mid-price basis so the accounting still ties.
        price_basis = max(0.0, price_basis + cost_basis - accounted)
        normalized[normalized_symbol] = {
            "quantity": max(0.0, quantity),
            "cost_basis": cost_basis,
            "price_basis": price_basis,
            "fee_basis": fee_basis,
            "spread_basis": spread_basis,
            "slippage_basis": slippage_basis,
        }
    return normalized


def _commission(amount: float) -> int:
    return max(1, int(round(amount * COMMISSION_RATE)))


def _slippage_bps(annual_volatility: float) -> float:
    """Small deterministic execution slippage separate from the quoted spread."""
    return max(1.0, min(6.0, 1.0 + float(annual_volatility) * 10.0))


def buy_asset(
    holdings: Any,
    cash: int,
    symbol: str,
    amount: int,
    as_of: str | date | None = None,
) -> tuple[Dict[str, Dict[str, float]], int, Dict[str, Any]]:
    quote = quote_asset(symbol, as_of)
    cash = int(cash)
    amount = int(amount)
    if amount < MINIMUM_TRADE:
        raise PortfolioError(f"ยอดซื้อขั้นต่ำคือ ${MINIMUM_TRADE}")
    if amount > cash:
        raise PortfolioError(
            f"เงินสดไม่พอ: มี ${cash:,} แต่พยายามใช้ ${amount:,}"
        )

    commission = _commission(amount)
    investable = amount - commission
    if investable <= 0:
        raise PortfolioError("ยอดซื้อไม่พอหลังหักค่าธรรมเนียม")

    spread_fraction = quote["spread_bps"] / 20_000.0
    slippage_bps = _slippage_bps(quote["annual_volatility"])
    slippage_fraction = slippage_bps / 10_000.0
    execution_price = quote["price"] * (
        1.0 + spread_fraction + slippage_fraction
    )
    quantity = investable / execution_price
    mid_price_value = quantity * quote["price"]
    spread_cost = mid_price_value * spread_fraction
    slippage_cost = mid_price_value * slippage_fraction
    updated = deepcopy(normalize_holdings(holdings))
    position = updated.get(
        quote["symbol"],
        {
            "quantity": 0.0,
            "cost_basis": 0.0,
            "price_basis": 0.0,
            "fee_basis": 0.0,
            "spread_basis": 0.0,
            "slippage_basis": 0.0,
        },
    )
    position["quantity"] = float(position["quantity"]) + quantity
    position["cost_basis"] = float(position["cost_basis"]) + amount
    position["price_basis"] = float(position["price_basis"]) + mid_price_value
    position["fee_basis"] = float(position["fee_basis"]) + commission
    position["spread_basis"] = float(position["spread_basis"]) + spread_cost
    position["slippage_basis"] = (
        float(position["slippage_basis"]) + slippage_cost
    )
    updated[quote["symbol"]] = position
    new_cash = cash - amount

    return updated, new_cash, {
        "side": "BUY",
        **quote,
        "execution_price": execution_price,
        "quantity": quantity,
        "commission": commission,
        "slippage_bps": slippage_bps,
        "spread_cost": spread_cost,
        "slippage_cost": slippage_cost,
        "execution_impact": spread_cost + slippage_cost,
        "mid_price_value": mid_price_value,
        "cost_basis_added": float(amount),
        "price_basis_added": mid_price_value,
        "fee_basis_added": float(commission),
        "spread_basis_added": spread_cost,
        "slippage_basis_added": slippage_cost,
        "gross_amount": investable,
        "total_cash_amount": amount,
        "net_cash_change": -amount,
        "new_cash": new_cash,
        "remaining_quantity": position["quantity"],
        "realized_pnl": 0.0,
    }


def sell_asset(
    holdings: Any,
    cash: int,
    symbol: str,
    amount: int | None = None,
    as_of: str | date | None = None,
) -> tuple[Dict[str, Dict[str, float]], int, Dict[str, Any]]:
    quote = quote_asset(symbol, as_of)
    updated = deepcopy(normalize_holdings(holdings))
    position = updated.get(quote["symbol"])
    if not position:
        raise PortfolioError(f"คุณยังไม่ได้ถือ {quote['symbol']}")

    spread_fraction = quote["spread_bps"] / 20_000.0
    slippage_bps = _slippage_bps(quote["annual_volatility"])
    slippage_fraction = slippage_bps / 10_000.0
    execution_price = quote["price"] * (
        1.0 - spread_fraction - slippage_fraction
    )
    held_quantity = float(position["quantity"])
    maximum_gross = held_quantity * execution_price
    sell_all = amount is None
    if sell_all:
        gross_amount = maximum_gross
        quantity = held_quantity
    else:
        amount = int(amount)
        if amount < MINIMUM_TRADE:
            raise PortfolioError(f"ยอดขายขั้นต่ำคือ ${MINIMUM_TRADE}")
        if amount > maximum_gross + 0.01:
            raise PortfolioError(
                f"มูลค่าที่ขายได้สูงสุดประมาณ ${maximum_gross:,.2f}"
            )
        gross_amount = float(amount)
        quantity = gross_amount / execution_price

    commission = _commission(gross_amount)
    net_proceeds = max(0, int(round(gross_amount - commission)))
    rounding_adjustment = net_proceeds - (gross_amount - commission)
    fraction_sold = min(1.0, quantity / held_quantity)
    sold_cost_basis = float(position["cost_basis"]) * fraction_sold
    sold_price_basis = float(position["price_basis"]) * fraction_sold
    sold_fee_basis = float(position["fee_basis"]) * fraction_sold
    sold_spread_basis = float(position["spread_basis"]) * fraction_sold
    sold_slippage_basis = float(position["slippage_basis"]) * fraction_sold
    mid_price_proceeds = quantity * quote["price"]
    sale_spread_cost = mid_price_proceeds * spread_fraction
    sale_slippage_cost = mid_price_proceeds * slippage_fraction
    realized_price_movement = mid_price_proceeds - sold_price_basis
    realized_pnl = net_proceeds - sold_cost_basis
    remaining_quantity = max(0.0, held_quantity - quantity)
    remaining_cost = max(
        0.0,
        float(position["cost_basis"]) - sold_cost_basis,
    )
    remaining_price_basis = max(
        0.0,
        float(position["price_basis"]) - sold_price_basis,
    )
    remaining_fee_basis = max(
        0.0,
        float(position["fee_basis"]) - sold_fee_basis,
    )
    remaining_spread_basis = max(
        0.0,
        float(position["spread_basis"]) - sold_spread_basis,
    )
    remaining_slippage_basis = max(
        0.0,
        float(position["slippage_basis"]) - sold_slippage_basis,
    )

    if sell_all or remaining_quantity <= 1e-8:
        updated.pop(quote["symbol"], None)
        remaining_quantity = 0.0
    else:
        updated[quote["symbol"]] = {
            "quantity": remaining_quantity,
            "cost_basis": remaining_cost,
            "price_basis": remaining_price_basis,
            "fee_basis": remaining_fee_basis,
            "spread_basis": remaining_spread_basis,
            "slippage_basis": remaining_slippage_basis,
        }

    new_cash = int(cash) + net_proceeds
    return updated, new_cash, {
        "side": "SELL",
        **quote,
        "execution_price": execution_price,
        "quantity": quantity,
        "commission": commission,
        "slippage_bps": slippage_bps,
        "spread_cost": sale_spread_cost,
        "slippage_cost": sale_slippage_cost,
        "execution_impact": sale_spread_cost + sale_slippage_cost,
        "mid_price_proceeds": mid_price_proceeds,
        "sold_cost_basis": sold_cost_basis,
        "sold_price_basis": sold_price_basis,
        "sold_fee_basis": sold_fee_basis,
        "sold_spread_basis": sold_spread_basis,
        "sold_slippage_basis": sold_slippage_basis,
        "realized_price_movement": realized_price_movement,
        "rounding_adjustment": rounding_adjustment,
        "gross_amount": gross_amount,
        "net_cash_change": net_proceeds,
        "new_cash": new_cash,
        "remaining_quantity": remaining_quantity,
        "realized_pnl": realized_pnl,
    }


def portfolio_snapshot(
    holdings: Any,
    cash: int | float,
    as_of: str | date | None = None,
    income_totals: dict | None = None,
) -> Dict[str, Any]:
    normalized = normalize_holdings(holdings)
    cash_value = float(cash)
    market_date = _market_date(as_of)
    positions = []
    total_market_value = 0.0
    total_cost_basis = 0.0
    total_price_basis = 0.0
    total_fee_basis = 0.0
    total_spread_basis = 0.0
    total_slippage_basis = 0.0
    daily_change = 0.0

    for symbol, position in normalized.items():
        quote = quote_asset(symbol, market_date)
        quantity = float(position["quantity"])
        cost_basis = float(position["cost_basis"])
        price_basis = float(position["price_basis"])
        fee_basis = float(position["fee_basis"])
        spread_basis = float(position["spread_basis"])
        slippage_basis = float(position["slippage_basis"])
        market_value = quantity * quote["price"]
        split_ratio = _split_ratio_on(symbol, market_date)
        comparison_quantity = (
            quantity / split_ratio if split_ratio > 1.0 else quantity
        )
        previous_value = comparison_quantity * quote["previous_price"]
        unrealized_pnl = market_value - cost_basis
        unrealized_price_movement = market_value - price_basis
        unrealized_pct = (
            unrealized_pnl / cost_basis * 100.0
            if cost_basis > 0
            else 0.0
        )
        total_market_value += market_value
        total_cost_basis += cost_basis
        total_price_basis += price_basis
        total_fee_basis += fee_basis
        total_spread_basis += spread_basis
        total_slippage_basis += slippage_basis
        daily_change += market_value - previous_value
        positions.append(
            {
                **quote,
                "quantity": quantity,
                "comparison_quantity": comparison_quantity,
                "cost_basis": cost_basis,
                "price_basis": price_basis,
                "fee_basis": fee_basis,
                "spread_basis": spread_basis,
                "slippage_basis": slippage_basis,
                "market_value": market_value,
                "unrealized_price_movement": unrealized_price_movement,
                "unrealized_pnl": unrealized_pnl,
                "unrealized_pct": unrealized_pct,
            }
        )

    positions.sort(key=lambda item: item["market_value"], reverse=True)
    net_worth = cash_value + total_market_value
    for position in positions:
        position["allocation_pct"] = (
            position["market_value"] / net_worth * 100.0
            if net_worth > 0
            else 0.0
        )

    previous_net_worth = cash_value + sum(
        float(position["comparison_quantity"])
        * float(position["previous_price"])
        for position in positions
    )
    portfolio_daily_return = (
        (net_worth / previous_net_worth - 1.0)
        if previous_net_worth > 0
        else 0.0
    )
    income_totals = income_totals or {}
    benchmark = benchmark_quote(market_date)
    realized_pnl = float(
        income_totals.get(
            "realized_pnl",
            income_totals.get("portfolio_realized_pnl", 0.0),
        )
    )
    realized_price_movement = float(
        income_totals.get(
            "realized_price_movement",
            income_totals.get(
                "portfolio_realized_price_movement",
                realized_pnl,
            ),
        )
    )
    realized_cost_basis = float(
        income_totals.get(
            "realized_cost_basis",
            income_totals.get("portfolio_realized_cost_basis", 0.0),
        )
    )
    fees_paid = float(
        income_totals.get(
            "fees_paid",
            income_totals.get("portfolio_fees_paid", total_fee_basis),
        )
    )
    spread_paid = float(
        income_totals.get(
            "spread_paid",
            income_totals.get("portfolio_spread_paid", total_spread_basis),
        )
    )
    slippage_paid = float(
        income_totals.get(
            "slippage_paid",
            income_totals.get("portfolio_slippage_paid", total_slippage_basis),
        )
    )
    rounding_adjustment = float(
        income_totals.get(
            "rounding_adjustment",
            income_totals.get("portfolio_rounding_adjustment", 0.0),
        )
    )
    dividends_received = float(
        income_totals.get(
            "dividends_received",
            income_totals.get("portfolio_dividends_received", 0.0),
        )
    )
    cash_interest_received = float(
        income_totals.get(
            "cash_interest_received",
            income_totals.get("portfolio_cash_interest_received", 0.0),
        )
    )
    attribution_basis = max(
        net_worth,
        total_cost_basis + max(0.0, realized_cost_basis),
    )
    gross_price_movement = (
        realized_price_movement + total_market_value - total_price_basis
    )
    investment_result = (
        realized_pnl
        + total_market_value
        - total_cost_basis
        + dividends_received
        + cash_interest_received
    )
    source_result = (
        gross_price_movement
        - fees_paid
        - spread_paid
        - slippage_paid
        + rounding_adjustment
        + dividends_received
        + cash_interest_received
    )

    sector_totals: Dict[str, float] = {}
    asset_type_totals: Dict[str, float] = {}
    localized_sector_totals: Dict[str, Dict[str, float]] = {
        "english": {},
        "thai": {},
    }
    localized_asset_type_totals: Dict[str, Dict[str, float]] = {
        "english": {},
        "thai": {},
    }
    for position in positions:
        market_value = float(position["market_value"])
        sector_totals[position["sector"]] = (
            sector_totals.get(position["sector"], 0.0)
            + market_value
        )
        asset_type_totals[position["asset_class"]] = (
            asset_type_totals.get(position["asset_class"], 0.0)
            + market_value
        )
        for language in ("english", "thai"):
            content = position["localized"][language]
            sector_name = content["sector"]
            asset_type_name = content["asset_class"]
            localized_sector_totals[language][sector_name] = (
                localized_sector_totals[language].get(sector_name, 0.0)
                + market_value
            )
            localized_asset_type_totals[language][asset_type_name] = (
                localized_asset_type_totals[language].get(asset_type_name, 0.0)
                + market_value
            )

    def allocation_rows(totals: Dict[str, float]) -> list[Dict[str, float | str]]:
        return sorted(
            (
                {
                    "name": name,
                    "market_value": value,
                    "invested_pct": (
                        value / total_market_value * 100.0
                        if total_market_value > 0
                        else 0.0
                    ),
                    "account_pct": value / net_worth * 100.0 if net_worth > 0 else 0.0,
                }
                for name, value in totals.items()
            ),
            key=lambda item: float(item["market_value"]),
            reverse=True,
        )
    return {
        "date": market_date.isoformat(),
        "cash": cash_value,
        "positions": positions,
        "position_count": len(positions),
        "market_value": total_market_value,
        "cost_basis": total_cost_basis,
        "price_basis": total_price_basis,
        "fee_basis": total_fee_basis,
        "spread_basis": total_spread_basis,
        "slippage_basis": total_slippage_basis,
        "unrealized_pnl": total_market_value - total_cost_basis,
        "unrealized_price_movement": total_market_value - total_price_basis,
        "daily_change": daily_change,
        "daily_return": portfolio_daily_return,
        "net_worth": net_worth,
        "benchmark": benchmark,
        "benchmark_relative_daily": (
            portfolio_daily_return - benchmark["change_pct"] / 100.0
        ),
        "market_condition": market_condition(market_date),
        "dividends_received": dividends_received,
        "cash_interest_received": cash_interest_received,
        "stock_split_count": int(
            income_totals.get(
                "stock_split_count",
                income_totals.get("portfolio_stock_split_count", 0),
            )
        ),
        "cash_allocation_pct": (
            cash_value / net_worth * 100.0
            if net_worth > 0
            else 0.0
        ),
        "sector_allocation": allocation_rows(sector_totals),
        "asset_type_allocation": allocation_rows(asset_type_totals),
        "localized_allocations": {
            language: {
                "sector": allocation_rows(localized_sector_totals[language]),
                "asset_type": allocation_rows(
                    localized_asset_type_totals[language]
                ),
            }
            for language in ("english", "thai")
        },
        "pnl_attribution": {
            "basis": attribution_basis,
            "price_movement": gross_price_movement,
            "fees": -fees_paid,
            "spread": -spread_paid,
            "slippage": -slippage_paid,
            "execution_impact": -(spread_paid + slippage_paid),
            "rounding_adjustment": rounding_adjustment,
            "dividends": dividends_received,
            "cash_interest": cash_interest_received,
            "realized_sales": realized_pnl,
            "realized_cost_basis": realized_cost_basis,
            "remaining_unrealized": total_market_value - total_cost_basis,
            "remaining_cost_basis": total_cost_basis,
            "investment_result": investment_result,
            "source_result": source_result,
            "reconciliation_difference": investment_result - source_result,
        },
    }


def advance_portfolio_account(
    holdings: Any,
    cash: int | float,
    as_of: str | date | None,
    market_days: int,
) -> Dict[str, Any]:
    """Advance prices and atomically calculate income and corporate actions."""
    start_date = _market_date(as_of)
    end_date = _market_date(advance_market_date(start_date, market_days))
    working_holdings = deepcopy(normalize_holdings(holdings))
    starting_cash = float(cash)
    working_cash = starting_cash
    dividend_events = []
    interest_events = []
    split_events = []
    company_events = []
    market_events = []
    daily_returns = []
    daily_cash_rates = []

    previous_snapshot = portfolio_snapshot(
        working_holdings,
        working_cash,
        start_date,
    )
    previous_condition = market_condition(start_date)["key"]

    for market_day in iter_market_days(start_date, end_date):
        previous_day = _previous_business_day(market_day)

        for symbol, position in list(working_holdings.items()):
            asset = get_asset(symbol)
            dividend_rate = _dividend_rate_on(asset, market_day)
            if dividend_rate > 0:
                reference_price = _price_on(asset, previous_day)
                amount = (
                    float(position["quantity"])
                    * reference_price
                    * dividend_rate
                )
                if amount > 0:
                    working_cash += amount
                    dividend_events.append(
                        {
                            "date": market_day.isoformat(),
                            "symbol": symbol,
                            "quantity": float(position["quantity"]),
                            "per_unit": reference_price * dividend_rate,
                            "amount": amount,
                        }
                    )

            split_ratio = _split_ratio_on(symbol, market_day)
            if split_ratio > 1.0:
                quantity_before = float(position["quantity"])
                reference_price_before = _price_on(asset, previous_day)
                quantity_after = quantity_before * split_ratio
                reference_price_after = reference_price_before / split_ratio
                position["quantity"] = quantity_after
                split_events.append(
                    {
                        "date": market_day.isoformat(),
                        "symbol": symbol,
                        "ratio": split_ratio,
                        "quantity_before": quantity_before,
                        "quantity_after": quantity_after,
                        "reference_price_before": reference_price_before,
                        "reference_price_after": reference_price_after,
                        "value_before": quantity_before * reference_price_before,
                        "value_after": quantity_after * reference_price_after,
                    }
                )

        condition = market_condition(market_day)
        if condition["key"] != previous_condition:
            market_events.append(
                {
                    "date": market_day.isoformat(),
                    "scope": "market",
                    "condition": condition["key"],
                    "label": condition["english"],
                }
            )
            previous_condition = condition["key"]

        for symbol in working_holdings:
            event = quote_asset(symbol, market_day).get("company_event")
            if event:
                company_events.append(event)

        annual_cash_rate = float(condition["cash_rate"])
        daily_interest = max(0.0, working_cash) * annual_cash_rate / TRADING_DAYS_PER_YEAR
        if daily_interest > 0:
            working_cash += daily_interest
            interest_events.append(
                {
                    "date": market_day.isoformat(),
                    "condition": condition["key"],
                    "annual_rate": annual_cash_rate,
                    "amount": daily_interest,
                }
            )
        daily_cash_rates.append(annual_cash_rate / TRADING_DAYS_PER_YEAR)

        current_snapshot = portfolio_snapshot(
            working_holdings,
            working_cash,
            market_day,
        )
        previous_value = float(previous_snapshot["net_worth"])
        current_value = float(current_snapshot["net_worth"])
        daily_returns.append(
            current_value / previous_value - 1.0
            if previous_value > 0
            else 0.0
        )
        previous_snapshot = current_snapshot

    dividends_calculated = sum(event["amount"] for event in dividend_events)
    interest_calculated = sum(event["amount"] for event in interest_events)
    dividend_credit = int(round(dividends_calculated))
    interest_credit = int(round(interest_calculated))
    final_cash = int(round(starting_cash)) + dividend_credit + interest_credit
    final_snapshot = portfolio_snapshot(
        working_holdings,
        final_cash,
        end_date,
    )
    start_snapshot = portfolio_snapshot(holdings, starting_cash, start_date)
    starting_value = float(start_snapshot["net_worth"])
    ending_value = float(final_snapshot["net_worth"])
    nominal_return = (
        ending_value / starting_value - 1.0
        if starting_value > 0
        else 0.0
    )
    benchmark_start = benchmark_quote(start_date)
    benchmark_end = benchmark_quote(end_date)
    benchmark_return = (
        benchmark_end["value"] / benchmark_start["value"] - 1.0
        if benchmark_start["value"] > 0
        else 0.0
    )
    cumulative_inflation = inflation_factor(start_date, end_date)
    real_return = (
        (1.0 + nominal_return) / cumulative_inflation - 1.0
        if cumulative_inflation > 0
        else nominal_return
    )
    risk = path_risk_metrics(daily_returns, daily_cash_rates)

    condition_counts: Dict[str, int] = {}
    for market_day in iter_market_days(start_date, end_date):
        key = market_condition(market_day)["key"]
        condition_counts[key] = condition_counts.get(key, 0) + 1

    return {
        "previous_date": start_date.isoformat(),
        "market_date": end_date.isoformat(),
        "market_days": int(market_days),
        "holdings": working_holdings,
        "cash": final_cash,
        "dividend_credit": dividend_credit,
        "interest_credit": interest_credit,
        "dividend_events": dividend_events,
        "interest_events": interest_events,
        "split_events": split_events,
        "company_events": company_events,
        "market_events": market_events,
        "condition_counts": condition_counts,
        "analytics": {
            "starting_value": starting_value,
            "ending_value": ending_value,
            "nominal_return": nominal_return,
            "inflation_rate": cumulative_inflation - 1.0,
            "real_return": real_return,
            "benchmark_return": benchmark_return,
            "benchmark_relative_return": nominal_return - benchmark_return,
            **risk,
        },
    }


def portfolio_monthly_statement(
    holdings: Any,
    cash: int | float,
    as_of: str | date | None,
    account_totals: dict | None = None,
    activity_log: list[dict] | None = None,
    analysis_started: str | date | None = None,
) -> Dict[str, Any]:
    """Build an on-demand calendar-month statement from tracked activity."""
    end_date = _market_date(as_of)
    month_start = date(end_date.year, end_date.month, 1)
    tracking_start = _market_date(analysis_started or end_date)
    period_start = max(month_start, tracking_start)
    if period_start > end_date:
        period_start = end_date
    full_month_coverage = tracking_start < month_start
    baseline_date = (
        _previous_business_day(period_start)
        if full_month_coverage
        else period_start
    )

    events = []
    for index, candidate in enumerate(activity_log or []):
        if not isinstance(candidate, dict):
            continue
        try:
            event_date = date.fromisoformat(str(candidate.get("date", ""))[:10])
        except ValueError:
            continue
        if period_start <= event_date <= end_date:
            events.append((index, event_date, candidate))

    opening_holdings = deepcopy(normalize_holdings(holdings))
    opening_cash = float(cash)
    basis_keys = (
        ("cost_basis", "cost_basis_added", "sold_cost_basis"),
        ("price_basis", "price_basis_added", "sold_price_basis"),
        ("fee_basis", "fee_basis_added", "sold_fee_basis"),
        ("spread_basis", "spread_basis_added", "sold_spread_basis"),
        ("slippage_basis", "slippage_basis_added", "sold_slippage_basis"),
    )
    for _, _, event in reversed(events):
        event_type = str(event.get("type", "")).lower()
        symbol = str(event.get("symbol", "")).upper()
        if event_type in {"dividend", "interest"}:
            opening_cash -= float(event.get("amount", 0.0))
            continue
        if not symbol or symbol not in ASSET_BY_SYMBOL:
            continue
        if event_type == "split":
            ratio = max(1.0, float(event.get("ratio", 1.0)))
            if symbol in opening_holdings and ratio > 1.0:
                opening_holdings[symbol]["quantity"] /= ratio
            continue
        if event_type == "sell":
            opening_cash -= float(event.get("amount", 0.0))
            position = opening_holdings.setdefault(
                symbol,
                {
                    "quantity": 0.0,
                    "cost_basis": 0.0,
                    "price_basis": 0.0,
                    "fee_basis": 0.0,
                    "spread_basis": 0.0,
                    "slippage_basis": 0.0,
                },
            )
            position["quantity"] += max(0.0, float(event.get("quantity", 0.0)))
            for position_key, _, sold_key in basis_keys:
                position[position_key] += max(0.0, float(event.get(sold_key, 0.0)))
            continue
        if event_type == "buy" and symbol in opening_holdings:
            opening_cash += float(event.get("amount", 0.0))
            position = opening_holdings[symbol]
            position["quantity"] = max(
                0.0,
                position["quantity"] - max(0.0, float(event.get("quantity", 0.0))),
            )
            for position_key, added_key, _ in basis_keys:
                position[position_key] = max(
                    0.0,
                    position[position_key]
                    - max(0.0, float(event.get(added_key, 0.0))),
                )
            if position["quantity"] <= 1e-8:
                opening_holdings.pop(symbol, None)
        elif event_type == "buy":
            opening_cash += float(event.get("amount", 0.0))

    opening_snapshot = portfolio_snapshot(
        opening_holdings,
        opening_cash,
        baseline_date,
    )
    ending_snapshot = portfolio_snapshot(
        holdings,
        cash,
        end_date,
        account_totals,
    )
    buy_events = [event for _, _, event in events if event.get("type") == "buy"]
    sell_events = [event for _, _, event in events if event.get("type") == "sell"]
    realized_price_movement = sum(
        float(event.get("realized_price_movement", 0.0))
        for event in sell_events
    )
    gross_price_movement = (
        realized_price_movement
        + float(ending_snapshot["unrealized_price_movement"])
        - float(opening_snapshot["unrealized_price_movement"])
    )
    fees = sum(float(event.get("commission", 0.0)) for _, _, event in events)
    spread = sum(float(event.get("spread_cost", 0.0)) for _, _, event in events)
    slippage = sum(float(event.get("slippage_cost", 0.0)) for _, _, event in events)
    rounding = sum(
        float(event.get("rounding_adjustment", 0.0)) for _, _, event in events
    )
    dividends = sum(
        float(event.get("amount", 0.0))
        for _, _, event in events
        if event.get("type") == "dividend"
    )
    interest = sum(
        float(event.get("amount", 0.0))
        for _, _, event in events
        if event.get("type") == "interest"
    )
    realized_sales = sum(float(event.get("realized_pnl", 0.0)) for event in sell_events)
    sold_cost_basis = sum(
        float(event.get("sold_cost_basis", 0.0)) for event in sell_events
    )
    capital_base = max(1.0, float(opening_snapshot["net_worth"]))
    investment_result = (
        gross_price_movement
        - fees
        - spread
        - slippage
        + rounding
        + dividends
        + interest
    )
    portfolio_return = investment_result / capital_base
    benchmark_start = benchmark_quote(baseline_date)
    benchmark_end = benchmark_quote(end_date)
    benchmark_return = (
        benchmark_end["value"] / benchmark_start["value"] - 1.0
        if benchmark_start["value"] > 0
        else 0.0
    )
    benchmark_money = capital_base * benchmark_return

    return {
        "period_start": period_start.isoformat(),
        "baseline_date": baseline_date.isoformat(),
        "period_end": end_date.isoformat(),
        "full_month_coverage": full_month_coverage,
        "tracking_started": tracking_start.isoformat(),
        "event_count": len(events),
        "buy_count": len(buy_events),
        "sell_count": len(sell_events),
        "capital_base": capital_base,
        "gross_price_movement": gross_price_movement,
        "fees": -fees,
        "spread": -spread,
        "slippage": -slippage,
        "execution_impact": -(spread + slippage),
        "rounding_adjustment": rounding,
        "dividends": dividends,
        "cash_interest": interest,
        "investment_result": investment_result,
        "portfolio_return": portfolio_return,
        "realized_sales": realized_sales,
        "realized_sales_pct": (
            realized_sales / sold_cost_basis if sold_cost_basis > 0 else None
        ),
        "remaining_unrealized": float(ending_snapshot["unrealized_pnl"]),
        "remaining_unrealized_pct": (
            float(ending_snapshot["unrealized_pnl"])
            / float(ending_snapshot["cost_basis"])
            if float(ending_snapshot["cost_basis"]) > 0
            else None
        ),
        "benchmark_return": benchmark_return,
        "benchmark_money": benchmark_money,
        "benchmark_relative_return": portfolio_return - benchmark_return,
        "benchmark_relative_money": investment_result - benchmark_money,
        "opening_snapshot": opening_snapshot,
        "ending_snapshot": ending_snapshot,
    }
