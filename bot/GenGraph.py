# GenGraph.py

import os

import numpy as np
from datetime import date, datetime, timedelta
import random, time
import matplotlib
matplotlib.use("Agg")  # headless, low RAM
import matplotlib.pyplot as plt
from pathlib import Path
from .Paper_Portfolio import ASSETS
from .Market_Realism import stable_seed

from .Accessibility_Journey import CHART_COLORS

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "graphs"
DATA_DIR.mkdir(parents=True, exist_ok=True)

seed = int(time.time() * 1000) % 2**32
np.random.seed(seed)
random.seed(seed)

MARKET_COMPANIES = tuple(asset for asset in ASSETS if asset.is_company)

def random_stock_name():
    """Choose a company that also exists in the paper-portfolio market."""
    asset = random.choice(MARKET_COMPANIES)
    return f"{asset.name} ({asset.symbol})", asset.sector

def trading_days(days=252, end_date: date | None = None):
    end = end_date or datetime.utcnow().date()
    start_date = end - timedelta(days=int(days * 1.5))
    dates = []
    cur = np.datetime64(start_date)
    while len(dates) < days:
        weekday = (cur.astype('datetime64[D]').astype(int) + 4) % 7  # 0=Mon
        if weekday < 5:
            dates.append(cur)
        cur = cur + np.timedelta64(1, 'D')
    return np.array(dates[-days:], dtype='datetime64[D]')

def simulate_stock(start_price=100.0, days=252, mu=0.10, sigma=0.25,
                   jump_prob=0.02, jump_mu=-0.02, jump_sigma=0.08,
                   rng=None):
    rng = rng or np.random.default_rng()
    dt = 1 / 252
    mu_d = mu * dt
    sigma_d = sigma * np.sqrt(dt)

    # Vectorized random components
    shocks = rng.standard_normal(days) * sigma_d
    jumps = np.where(
        rng.random(days) < jump_prob,
        rng.normal(jump_mu, jump_sigma, days),
        0.0
    )

    # Pre-compute base log returns (without momentum)
    base_log_r = (mu_d - 0.5 * sigma_d**2) + shocks + jumps

    # Momentum requires sequential computation, but we can still optimize
    prices = np.empty(days, dtype=np.float32)
    prices[0] = start_price
    last_ret = 0.0
    for t in range(1, days):
        momentum = 0.25 * last_ret
        if rng.random() < 0.05:
            momentum *= -1
        log_r = base_log_r[t] + momentum
        prices[t] = prices[t-1] * np.exp(log_r)
        last_ret = log_r

    return prices

def generate_stock_graph(days=252, scenario_seed: int | str | None = None):
    normalized_seed = stable_seed(scenario_seed)
    chooser = random.Random(normalized_seed) if normalized_seed is not None else random
    numeric_rng = np.random.default_rng(normalized_seed)
    asset = chooser.choice(MARKET_COMPANIES)
    company_name = f"{asset.name} ({asset.symbol})"
    sector = asset.sector
    start_price = float(numeric_rng.uniform(20, 500))
    mu = float(numeric_rng.uniform(0.05, 0.15))
    sigma = float(numeric_rng.uniform(0.15, 0.35))
    jump_prob = float(numeric_rng.uniform(0.01, 0.04))
    jump_mu = float(numeric_rng.uniform(-0.04, 0.01))
    jump_sigma = float(numeric_rng.uniform(0.05, 0.1))

    prices = simulate_stock(
        start_price,
        days,
        mu,
        sigma,
        jump_prob,
        jump_mu,
        jump_sigma,
        rng=numeric_rng,
    ).astype(np.float32)
    fixed_end = date(2026, 12, 31) if normalized_seed is not None else None
    dates = trading_days(days, fixed_end)

    # lightweight rolling means on last window only for speed
    s = prices
    sma20 = np.convolve(s, np.ones(20)/20, mode="same")
    sma50 = np.convolve(s, np.ones(50)/50, mode="same")

    base = DATA_DIR
    base.mkdir(parents=True, exist_ok=True)
    base_name = company_name.replace(" ", "_").replace("(", "").replace(")", "").replace("/", "")
    if normalized_seed is not None:
        base_name = f"{base_name}_seed_{normalized_seed}"
    csv_path = str(base / f"{base_name}.csv")
    png_path = str(base / f"{base_name}.png")

    # write CSV (Date,Close) only to keep file tiny
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write("Date,Close\n")
        for d, p in zip(dates, prices):
            f.write(f"{np.datetime_as_string(d, unit='D')},{p:.4f}\n")

    # plot — high-contrast palette with distinct line patterns (not color alone)
    fig, ax = plt.subplots(figsize=(8, 4), dpi=110)
    ax.plot(
        dates,
        prices,
        linewidth=2.0,
        color=CHART_COLORS["close"],
        label="Close (solid)",
    )
    ax.plot(
        dates,
        sma20,
        linestyle="--",
        linewidth=1.4,
        color=CHART_COLORS["sma20"],
        label="SMA20 (dashed)",
    )
    ax.plot(
        dates,
        sma50,
        linestyle=":",
        linewidth=1.4,
        color=CHART_COLORS["sma50"],
        marker="o",
        markevery=max(1, len(dates) // 12),
        markersize=3,
        label="SMA50 (dotted)",
    )
    # Keep the raster title ASCII-safe; Discord shows the localized sector.
    ax.set_title(f"{company_name} — FICTIONAL DATA")
    ax.set_xlabel("Date"); ax.set_ylabel("Price")
    ax.grid(alpha=0.35, linestyle="-")
    ax.legend(fontsize=8)
    ax.text(
        0.98,
        0.02,
        "FICTIONAL DATA",
        transform=ax.transAxes,
        fontsize=8,
        color=CHART_COLORS["watermark"],
        alpha=0.9,
        ha="right",
        va="bottom",
        fontweight="bold",
    )
    fig.tight_layout()
    fig.savefig(png_path, bbox_inches="tight")
    plt.close(fig)  # release RAM

    result = {
        "company": company_name,
        "symbol": asset.symbol,
        "sector": sector,
        "business": asset.description,
        "csv_path": csv_path,
        "png_path": png_path,
        "png_storage_key": "",
        "csv_storage_key": "",
        "scenario_seed": normalized_seed,
    }
    try:
        from .Object_Storage import publish_chart_artifacts

        published = publish_chart_artifacts(png_path=png_path, csv_path=csv_path)
        result["png_storage_key"] = published.get("png_storage_key", "")
        result["csv_storage_key"] = published.get("csv_storage_key", "")
    except Exception:
        # Local paths remain usable; object-storage failure must not block charts.
        pass
    return result

def trend_from_csv(csv_path: str) -> str:
    try:
        # read last ~200 rows only
        with open(csv_path, "r", encoding="utf-8") as f:
            lines = f.readlines()[-201:]  # header + 200
        if len(lines) < 3:
            return "sideways"
        closes = []
        for ln in lines[1:]:
            parts = ln.strip().split(",")
            if len(parts) >= 2:
                try:
                    closes.append(float(parts[1]))
                except:
                    pass
        arr = np.array(closes, dtype=np.float32)
        if arr.size < 10:
            return "sideways"
        x = np.arange(arr.size, dtype=np.float32)
        xm = x.mean(); ym = arr.mean()
        denom = np.square(x - xm).sum() or 1.0
        slope = ((x - xm) * (arr - ym)).sum() / denom
        sma_fast = np.convolve(arr, np.ones(10)/10, mode="valid")[-1]
        sma_slow = np.convolve(arr, np.ones(30)/30, mode="valid")[-1] if arr.size >= 30 else arr[-1]
        if slope > 0 and sma_fast >= sma_slow:
            return "uptrend"
        if slope < 0 and sma_fast <= sma_slow:
            return "downtrend"
        return "sideways"
    except Exception:
        return "sideways"
