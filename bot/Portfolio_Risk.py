"""Transparent educational portfolio-risk and diversification feedback."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any


BEHAVIOR_GROUP_LABELS = {
    "innovation": "นวัตกรรม/เทคโนโลยี",
    "cyclical": "ธุรกิจตามวัฏจักร",
    "defensive": "ธุรกิจเชิงรับ",
    "real_assets": "สินทรัพย์จริง",
    "rates_income": "ดอกเบี้ยและรายได้",
    "diversified": "กระจายหลายกลุ่ม",
}


def _number(value: Any, default: float = 0.0) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return float(default)
    return parsed if math.isfinite(parsed) else float(default)


def _allocation_breakdown(
    positions: list[dict],
    key: str,
    total_market_value: float,
) -> list[dict]:
    totals = defaultdict(float)
    for position in positions:
        label = str(position.get(key, "") or "ไม่ระบุ")
        totals[label] += max(0.0, _number(position.get("market_value")))
    return sorted(
        (
            {
                "name": label,
                "market_value": market_value,
                "weight_pct": (
                    market_value / total_market_value * 100.0
                    if total_market_value > 0
                    else 0.0
                ),
            }
            for label, market_value in totals.items()
        ),
        key=lambda item: item["market_value"],
        reverse=True,
    )


def analyze_portfolio_risk(snapshot: dict) -> dict:
    """Return rule-based feedback without forecasting returns."""
    positions = [
        position
        for position in snapshot.get("positions", [])
        if _number(position.get("market_value")) > 0
    ]
    total_market_value = sum(
        _number(position.get("market_value"))
        for position in positions
    )
    net_worth = max(0.0, _number(snapshot.get("net_worth")))
    cash_pct = (
        _number(snapshot.get("cash")) / net_worth * 100.0
        if net_worth > 0
        else 0.0
    )

    if not positions or total_market_value <= 0:
        return {
            "has_positions": False,
            "score": 0,
            "score_label": "ยังประเมินไม่ได้",
            "position_count": 0,
            "asset_class_count": 0,
            "sector_count": 0,
            "effective_positions": 0.0,
            "largest_position": None,
            "largest_position_pct": 0.0,
            "largest_account_pct": 0.0,
            "weighted_volatility": 0.0,
            "volatility_tier": "not_available",
            "high_volatility_weight_pct": 0.0,
            "cash_pct": cash_pct,
            "asset_classes": [],
            "sectors": [],
            "behavior_groups": [],
            "single_company_stress": None,
            "benchmark_comparison": {
                "portfolio_return": _number(snapshot.get("daily_return")),
                "benchmark_return": _number(
                    snapshot.get("benchmark", {}).get("change_pct")
                ) / 100.0,
                "relative_return": _number(snapshot.get("benchmark_relative_daily")),
                "relative_money": net_worth
                * _number(snapshot.get("benchmark_relative_daily")),
            },
            "observations": [
                {
                    "severity": "info",
                    "title": "ยังไม่มีสินทรัพย์",
                    "detail": (
                        "ต้องมีอย่างน้อยหนึ่งสถานะก่อนจึงจะวิเคราะห์ "
                        "การกระจายและการกระจุกตัวได้"
                    ),
                }
            ],
            "learning_actions": [
                "เปิด `/portfolio` แล้วเลือกตลาดเพื่อเปรียบเทียบสินทรัพย์ก่อนเริ่มซื้อ",
                "เริ่มด้วยจำนวนที่เข้าใจได้และบันทึกเหตุผลกับแผนความเสี่ยง",
            ],
        }

    weighted_positions = []
    for position in positions:
        market_value = _number(position.get("market_value"))
        invested_weight = market_value / total_market_value
        weighted_positions.append(
            {
                **position,
                "invested_weight": invested_weight,
            }
        )
    weighted_positions.sort(
        key=lambda item: item["invested_weight"],
        reverse=True,
    )

    concentration_sum = sum(
        position["invested_weight"] ** 2
        for position in weighted_positions
    )
    effective_positions = (
        1.0 / concentration_sum
        if concentration_sum > 0
        else 0.0
    )
    largest = weighted_positions[0]
    largest_position_pct = largest["invested_weight"] * 100.0
    largest_account_pct = (
        _number(largest.get("market_value")) / net_worth * 100.0
        if net_worth > 0
        else 0.0
    )
    weighted_volatility = sum(
        position["invested_weight"]
        * max(0.0, _number(position.get("annual_volatility")))
        for position in weighted_positions
    )
    high_volatility_weight_pct = (
        sum(
            position["invested_weight"]
            for position in weighted_positions
            if _number(position.get("annual_volatility")) >= 0.30
        )
        * 100.0
    )

    asset_classes = _allocation_breakdown(
        weighted_positions,
        "asset_class",
        total_market_value,
    )
    sectors = _allocation_breakdown(
        weighted_positions,
        "sector",
        total_market_value,
    )
    asset_class_count = len(asset_classes)
    sector_count = len(sectors)

    behavior_totals = defaultdict(lambda: {"market_value": 0.0, "symbols": []})
    for position in weighted_positions:
        group = str(position.get("sector_group", "diversified") or "diversified")
        behavior_totals[group]["market_value"] += _number(position.get("market_value"))
        behavior_totals[group]["symbols"].append(str(position.get("symbol", "")))
    behavior_groups = sorted(
        (
            {
                "key": group,
                "name": BEHAVIOR_GROUP_LABELS.get(group, group),
                "symbols": data["symbols"],
                "holding_count": len(data["symbols"]),
                "market_value": data["market_value"],
                "weight_pct": (
                    data["market_value"] / total_market_value * 100.0
                    if total_market_value > 0
                    else 0.0
                ),
            }
            for group, data in behavior_totals.items()
            if len(data["symbols"]) >= 2
        ),
        key=lambda item: item["market_value"],
        reverse=True,
    )

    position_component = min(40.0, effective_positions / 4.0 * 40.0)
    class_component = min(25.0, asset_class_count / 3.0 * 25.0)
    sector_component = min(20.0, sector_count / 4.0 * 20.0)
    concentration_component = 15.0 * max(
        0.0,
        min(1.0, (100.0 - largest_position_pct) / 75.0),
    )
    score = int(
        round(
            position_component
            + class_component
            + sector_component
            + concentration_component
        )
    )
    score = max(0, min(100, score))
    if score >= 80:
        score_label = "กระจายกว้าง"
    elif score >= 60:
        score_label = "กระจายปานกลาง"
    elif score >= 40:
        score_label = "ยังค่อนข้างกระจุก"
    else:
        score_label = "กระจุกตัวสูง"

    if weighted_volatility < 0.10:
        volatility_tier = "low"
    elif weighted_volatility < 0.20:
        volatility_tier = "moderate"
    elif weighted_volatility < 0.30:
        volatility_tier = "high"
    else:
        volatility_tier = "very_high"

    observations = []
    if largest_position_pct >= 60.0:
        observations.append(
            {
                "severity": "high",
                "title": "กระจุกตัวในสินทรัพย์เดียวสูง",
                "detail": (
                    f"{largest['symbol']} คิดเป็น "
                    f"{largest_position_pct:.1f}% ของเงินที่ลงทุน "
                    "ผลของสินทรัพย์นี้จึงมีอิทธิพลต่อพอร์ตมาก"
                ),
            }
        )
    elif largest_position_pct >= 40.0:
        observations.append(
            {
                "severity": "watch",
                "title": "ควรเฝ้าดูขนาดสถานะใหญ่สุด",
                "detail": (
                    f"{largest['symbol']} คิดเป็น "
                    f"{largest_position_pct:.1f}% ของเงินที่ลงทุน"
                ),
            }
        )
    else:
        observations.append(
            {
                "severity": "good",
                "title": "ไม่มีสถานะเดียวครองพอร์ตส่วนใหญ่",
                "detail": (
                    f"สถานะใหญ่สุดคือ {largest['symbol']} ที่ "
                    f"{largest_position_pct:.1f}% ของเงินที่ลงทุน"
                ),
            }
        )

    largest_class = asset_classes[0]
    if asset_class_count == 1:
        observations.append(
            {
                "severity": "watch",
                "title": "มีสินทรัพย์เพียงประเภทเดียว",
                "detail": (
                    f"เงินลงทุนทั้งหมดอยู่ในประเภท "
                    f"{largest_class['name']}"
                ),
            }
        )
    elif largest_class["weight_pct"] >= 75.0:
        observations.append(
            {
                "severity": "watch",
                "title": "ประเภทสินทรัพย์ยังกระจุกตัว",
                "detail": (
                    f"{largest_class['name']} มีสัดส่วน "
                    f"{largest_class['weight_pct']:.1f}% ของเงินที่ลงทุน"
                ),
            }
        )

    if high_volatility_weight_pct >= 50.0:
        observations.append(
            {
                "severity": "high",
                "title": "พึ่งพาสินทรัพย์ผันผวนสูงมาก",
                "detail": (
                    f"{high_volatility_weight_pct:.1f}% ของเงินที่ลงทุน "
                    "อยู่ในสินทรัพย์ที่มีค่าความผันผวนจำลองสูง"
                ),
            }
        )
    elif high_volatility_weight_pct >= 25.0:
        observations.append(
            {
                "severity": "watch",
                "title": "มีความผันผวนสูงบางส่วน",
                "detail": (
                    f"{high_volatility_weight_pct:.1f}% ของเงินที่ลงทุน "
                    "อยู่ในกลุ่มความผันผวนสูง"
                ),
            }
        )

    for group in behavior_groups:
        if group["weight_pct"] < 20.0:
            continue
        observations.append(
            {
                "severity": "watch" if group["weight_pct"] < 50.0 else "high",
                "title": "หลายชื่ออาจเคลื่อนไหวคล้ายกัน",
                "detail": (
                    f"{', '.join(group['symbols'])} อยู่ในปัจจัยร่วม "
                    f"{group['name']} รวม {group['weight_pct']:.1f}% ของเงินที่ลงทุน "
                    "ชื่อแตกต่างกันจึงไม่ได้แปลว่ากระจายพฤติกรรมแล้ว"
                ),
            }
        )
    if cash_pct < 5.0:
        observations.append(
            {
                "severity": "watch",
                "title": "เงินสดสำรองในบัญชีจำลองต่ำ",
                "detail": (
                    f"เงินสดเหลือ {cash_pct:.1f}% ของมูลค่ารวม "
                    "จึงมีความยืดหยุ่นน้อยหากต้องการทดลองแผนใหม่"
                ),
            }
        )
    elif cash_pct > 70.0:
        observations.append(
            {
                "severity": "info",
                "title": "พอร์ตส่วนใหญ่ยังเป็นเงินสด",
                "detail": (
                    f"เงินสดมีสัดส่วน {cash_pct:.1f}% "
                    "คะแนนการกระจายวัดเฉพาะเงินที่ลงทุนแล้ว"
                ),
            }
        )

    learning_actions = []
    if largest_position_pct >= 40.0:
        learning_actions.append(
            "เปรียบเทียบผลของการลดขนาดสถานะใหญ่สุด แทนการคาดเดาราคาครั้งถัดไป"
        )
    if asset_class_count < 2:
        learning_actions.append(
            "ศึกษาความแตกต่างระหว่างหุ้น ตราสารหนี้ ทองคำ และอสังหาริมทรัพย์จำลอง"
        )
    if sector_count < 3:
        learning_actions.append(
            "ทดลองจัดพอร์ตตัวอย่างที่กระจายอย่างน้อย 3 ภาคส่วน แล้วเปรียบเทียบผล"
        )
    if high_volatility_weight_pct >= 25.0:
        learning_actions.append(
            "เปิดสมุดบันทึกใน `/portfolio` แล้วเขียนขาดทุนสูงสุดและระยะเวลาถือ"
        )
    if cash_pct < 5.0:
        learning_actions.append(
            "ทบทวนว่าเงินสดสำรองสอดคล้องกับแผนทดลองครั้งต่อไปหรือไม่"
        )
    if not learning_actions:
        learning_actions.append(
            "ใช้ช่วงเวลาข้ามหลายแบบเพื่อตรวจว่าการกระจายช่วยลดการพึ่งพาสินทรัพย์เดียวหรือไม่"
        )
    learning_actions.append(
        "ตรวจพอร์ตอีกครั้งหลังซื้อ ขาย หรือข้ามเวลา เพราะสัดส่วนจะเปลี่ยนตามราคา"
    )

    company_positions = [
        position for position in weighted_positions if bool(position.get("is_company"))
    ]
    stressed_company = company_positions[0] if company_positions else None
    single_company_stress = None
    if stressed_company:
        company_value = _number(stressed_company.get("market_value"))
        scenarios = []
        for drop_pct in (10, 25, 50):
            loss = company_value * drop_pct / 100.0
            scenarios.append(
                {
                    "drop_pct": drop_pct,
                    "loss": loss,
                    "portfolio_impact_pct": loss / net_worth * 100.0 if net_worth > 0 else 0.0,
                    "stressed_net_worth": max(0.0, net_worth - loss),
                }
            )
        single_company_stress = {
            "symbol": stressed_company["symbol"],
            "name": stressed_company.get("name", stressed_company["symbol"]),
            "market_value": company_value,
            "account_pct": company_value / net_worth * 100.0 if net_worth > 0 else 0.0,
            "scenarios": scenarios,
        }

    benchmark_return = _number(snapshot.get("benchmark", {}).get("change_pct")) / 100.0
    portfolio_return = _number(snapshot.get("daily_return"))
    benchmark_comparison = {
        "portfolio_return": portfolio_return,
        "benchmark_return": benchmark_return,
        "relative_return": portfolio_return - benchmark_return,
        "relative_money": net_worth * (portfolio_return - benchmark_return),
        "benchmark_symbol": str(snapshot.get("benchmark", {}).get("symbol", "SIMBROAD")),
    }

    return {
        "has_positions": True,
        "score": score,
        "score_label": score_label,
        "position_count": len(weighted_positions),
        "asset_class_count": asset_class_count,
        "sector_count": sector_count,
        "effective_positions": effective_positions,
        "largest_position": largest["symbol"],
        "largest_position_pct": largest_position_pct,
        "largest_account_pct": largest_account_pct,
        "weighted_volatility": weighted_volatility,
        "volatility_tier": volatility_tier,
        "high_volatility_weight_pct": high_volatility_weight_pct,
        "cash_pct": cash_pct,
        "asset_classes": asset_classes,
        "sectors": sectors,
        "behavior_groups": behavior_groups,
        "single_company_stress": single_company_stress,
        "benchmark_comparison": benchmark_comparison,
        "observations": observations,
        "learning_actions": learning_actions[:5],
    }
