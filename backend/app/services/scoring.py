"""
5-category scoring engine + composite Market Quality Score.

All score mappings match the spec tables exactly.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Any

import pandas as pd

from app.models import Alert, CategoryResult, MetricValue
from app.services.indicators import (
    classify_regime,
    classify_trend,
    compute_percentile,
    compute_rsi,
    compute_sma,
    estimate_put_call_from_vix,
)

logger = logging.getLogger(__name__)

SECTOR_ETFS = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]


def _status(score: float) -> str:
    """Score to status: >= 70 green, 40-69 amber, < 40 red."""
    if score >= 70:
        return "green"
    elif score >= 40:
        return "amber"
    else:
        return "red"


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, value))


def _get_close(df: pd.DataFrame) -> pd.Series:
    """Extract close price series from a DataFrame, handling various column names."""
    for col in ["Close", "close", "Adj Close"]:
        if col in df.columns:
            return df[col].dropna()
    raise KeyError("No close column found in DataFrame")


# ---------------------------------------------------------------------------
# 3.2.1  Volatility Score (weight: 25%)
# ---------------------------------------------------------------------------

def _score_vix_level(vix: float) -> float:
    if vix < 12:
        return 100
    elif vix < 15:
        return 90
    elif vix < 20:
        return 75
    elif vix < 25:
        return 50
    elif vix < 30:
        return 30
    elif vix < 40:
        return 15
    else:
        return 0


def _score_vix_trend(trend: str) -> float:
    return {"falling": 100, "flat": 60, "rising": 20}.get(trend, 60)


def _score_vvix(vvix: float) -> float:
    if vvix < 80:
        return 100
    elif vvix < 100:
        return 75
    elif vvix < 120:
        return 50
    elif vvix < 140:
        return 25
    else:
        return 0


def _score_put_call(pc: float) -> float:
    if pc < 0.7:
        return 50  # too complacent
    elif pc < 0.9:
        return 100  # healthy
    elif pc < 1.1:
        return 70
    elif pc < 1.3:
        return 40
    else:
        return 20


def score_volatility(vix_series: pd.Series, vvix_series: pd.Series, mode: str = "swing") -> CategoryResult:
    vix = float(vix_series.dropna().iloc[-1])
    vvix = float(vvix_series.dropna().iloc[-1]) if len(vvix_series.dropna()) > 0 else 90.0

    trend_period = 5 if mode == "day" else 10
    vix_trend = classify_trend(vix_series, trend_period)
    vix_pctl = compute_percentile(vix, vix_series, 252)
    est_pc = estimate_put_call_from_vix(vix)

    s_level = _score_vix_level(vix)
    s_trend = _score_vix_trend(vix_trend)
    s_pctl = 100.0 - vix_pctl  # inverse
    s_vvix = _score_vvix(vvix)
    s_pc = _score_put_call(est_pc)

    category_score = round(
        s_level * 0.30 + s_trend * 0.25 + s_pctl * 0.20 + s_vvix * 0.15 + s_pc * 0.10
    )
    category_score = int(_clamp(category_score))

    weight = 30 if mode == "day" else 25

    return CategoryResult(
        score=category_score,
        weight=weight,
        label="Volatility",
        metrics={
            "vix_level": MetricValue(value=round(vix, 1), label="VIX", status=_status(s_level)),
            "vix_trend": MetricValue(value=vix_trend, label="VIX 10d Trend", status=_status(s_trend)),
            "vix_percentile": MetricValue(value=round(vix_pctl, 0), label="VIX 1Y Percentile", status=_status(s_pctl)),
            "vvix": MetricValue(value=round(vvix, 1), label="VVIX", status=_status(s_vvix)),
            "estimated_put_call": MetricValue(value=round(est_pc, 2), label="Est. Put/Call (VIX-derived)", status=_status(s_pc)),
        },
    )


# ---------------------------------------------------------------------------
# 3.2.2  Momentum Score (weight: 25%)
# ---------------------------------------------------------------------------

def score_momentum(sector_data: dict[str, pd.DataFrame], mode: str = "swing") -> CategoryResult:
    above_20d = 0
    above_50d = 0
    higher_highs = 0
    returns_20d: list[float] = []

    for sym in SECTOR_ETFS:
        df = sector_data.get(sym)
        if df is None or df.empty:
            continue

        close = _get_close(df)
        if len(close) < 50:
            continue

        sma_20 = compute_sma(close, 20)
        sma_50 = compute_sma(close, 50)

        latest_close = close.iloc[-1]
        latest_sma20 = sma_20.dropna().iloc[-1] if len(sma_20.dropna()) > 0 else None
        latest_sma50 = sma_50.dropna().iloc[-1] if len(sma_50.dropna()) > 0 else None

        if latest_sma20 is not None and latest_close > latest_sma20:
            above_20d += 1
        if latest_sma50 is not None and latest_close > latest_sma50:
            above_50d += 1

        # 20d return
        if len(close) >= 20:
            ret = (close.iloc[-1] / close.iloc[-20] - 1) * 100
            returns_20d.append(ret)

        # Higher highs: 5d high > 20d high (excluding last 5 days)
        high_col = None
        for col in ["High", "high"]:
            if col in df.columns:
                high_col = col
                break
        if high_col and len(df) >= 25:
            high_series = df[high_col].dropna()
            recent_5d_high = high_series.iloc[-5:].max()
            prior_20d_high = high_series.iloc[-25:-5].max()
            if recent_5d_high > prior_20d_high:
                higher_highs += 1

    n = len(SECTOR_ETFS)
    s_above_20d = (above_20d / n) * 100
    s_above_50d = (above_50d / n) * 100
    s_higher_highs = (higher_highs / n) * 100

    # Top3 vs Bottom3 spread
    if len(returns_20d) >= 6:
        sorted_rets = sorted(returns_20d)
        top3_avg = sum(sorted_rets[-3:]) / 3
        bot3_avg = sum(sorted_rets[:3]) / 3
        spread = top3_avg - bot3_avg
    else:
        spread = 5.0  # default mid-range

    if spread < 2:
        s_spread = 100
    elif spread < 5:
        s_spread = 80
    elif spread < 10:
        s_spread = 60
    elif spread < 15:
        s_spread = 40
    else:
        s_spread = 20

    category_score = round(
        s_above_20d * 0.30 + s_above_50d * 0.30 + s_spread * 0.20 + s_higher_highs * 0.20
    )
    category_score = int(_clamp(category_score))

    return CategoryResult(
        score=category_score,
        weight=25,
        label="Momentum",
        metrics={
            "sectors_above_20d": MetricValue(value=f"{above_20d}/{n}", label="Sectors > 20d MA", status=_status(s_above_20d)),
            "sectors_above_50d": MetricValue(value=f"{above_50d}/{n}", label="Sectors > 50d MA", status=_status(s_above_50d)),
            "top3_vs_bottom3_spread": MetricValue(value=round(spread, 1), label="Top 3 vs Bottom 3 Spread (%)", status=_status(s_spread)),
            "higher_highs_pct": MetricValue(value=round(s_higher_highs, 1), label="Sectors Making Higher Highs (%)", status=_status(s_higher_highs)),
        },
    )


# ---------------------------------------------------------------------------
# 3.2.3  Trend Score (weight: 20%)
# ---------------------------------------------------------------------------

def _score_vs_ma(pct: float, is_200d: bool = False) -> float:
    """Score mapping for price vs MA distance."""
    if is_200d:
        if pct > 5:
            return 100
        elif pct > 0:
            return 80
        elif pct > -5:
            return 40
        else:
            return 0
    else:
        if pct > 2:
            return 100
        elif pct > 0:
            return 80
        elif pct > -2:
            return 50
        elif pct > -5:
            return 25
        else:
            return 0


def _score_rsi(rsi: float) -> float:
    if 50 <= rsi <= 60:
        return 100
    elif (40 <= rsi < 50) or (60 < rsi <= 70):
        return 75
    elif (30 <= rsi < 40) or (70 < rsi <= 80):
        return 50
    else:
        return 25


def _score_regime(regime: str) -> float:
    return {
        "strong_uptrend": 100,
        "uptrend": 80,
        "neutral": 50,
        "downtrend": 20,
        "strong_downtrend": 0,
    }.get(regime, 50)


def score_trend(spy_data: pd.DataFrame, qqq_data: pd.DataFrame, mode: str = "swing") -> CategoryResult:
    spy_close = _get_close(spy_data)
    qqq_close = _get_close(qqq_data)

    rsi_period = 7 if mode == "day" else 14
    trend_lookback = 5 if mode == "day" else 20

    spy_sma20 = compute_sma(spy_close, 20)
    spy_sma50 = compute_sma(spy_close, 50)
    spy_sma200 = compute_sma(spy_close, 200)
    qqq_sma50 = compute_sma(qqq_close, 50)

    c = float(spy_close.iloc[-1])
    s20 = float(spy_sma20.dropna().iloc[-1])
    s50 = float(spy_sma50.dropna().iloc[-1])
    s200 = float(spy_sma200.dropna().iloc[-1]) if len(spy_sma200.dropna()) > 0 else c
    q50 = float(qqq_sma50.dropna().iloc[-1])
    qc = float(qqq_close.iloc[-1])

    pct_vs_20 = (c - s20) / s20 * 100
    pct_vs_50 = (c - s50) / s50 * 100
    pct_vs_200 = (c - s200) / s200 * 100
    pct_qqq_50 = (qc - q50) / q50 * 100

    spy_rsi_series = compute_rsi(spy_close, rsi_period)
    spy_rsi = float(spy_rsi_series.dropna().iloc[-1]) if len(spy_rsi_series.dropna()) > 0 else 50.0

    regime = classify_regime(spy_close, spy_sma20, spy_sma50, spy_sma200)

    s_vs_20 = _score_vs_ma(pct_vs_20)
    s_vs_50 = _score_vs_ma(pct_vs_50)
    s_vs_200 = _score_vs_ma(pct_vs_200, is_200d=True)
    s_qqq_50 = _score_vs_ma(pct_qqq_50)
    s_rsi = _score_rsi(spy_rsi)
    s_regime = _score_regime(regime)

    category_score = round(
        s_vs_20 * 0.15 + s_vs_50 * 0.20 + s_vs_200 * 0.25
        + s_qqq_50 * 0.15 + s_rsi * 0.10 + s_regime * 0.15
    )
    category_score = int(_clamp(category_score))

    return CategoryResult(
        score=category_score,
        weight=20,
        label="Trend",
        metrics={
            "spy_vs_20d": MetricValue(value=round(pct_vs_20, 1), label="SPY vs 20d MA (%)", status=_status(s_vs_20)),
            "spy_vs_50d": MetricValue(value=round(pct_vs_50, 1), label="SPY vs 50d MA (%)", status=_status(s_vs_50)),
            "spy_vs_200d": MetricValue(value=round(pct_vs_200, 1), label="SPY vs 200d MA (%)", status=_status(s_vs_200)),
            "qqq_vs_50d": MetricValue(value=round(pct_qqq_50, 1), label="QQQ vs 50d MA (%)", status=_status(s_qqq_50)),
            "spy_rsi": MetricValue(value=round(spy_rsi, 1), label=f"SPY RSI({rsi_period})", status=_status(s_rsi)),
            "regime": MetricValue(value=regime, label="Regime", status=_status(s_regime)),
        },
    )


# ---------------------------------------------------------------------------
# 3.2.4  Breadth Score (weight: 20%)
# ---------------------------------------------------------------------------

def score_breadth(sector_data: dict[str, pd.DataFrame], mode: str = "swing") -> CategoryResult:
    above_200d = 0
    rsi_above_50 = 0
    sector_rsis: list[float] = []

    for sym in SECTOR_ETFS:
        df = sector_data.get(sym)
        if df is None or df.empty:
            continue

        close = _get_close(df)
        if len(close) < 200:
            continue

        sma_200 = compute_sma(close, 200)
        rsi_series = compute_rsi(close, 14)

        latest_close = float(close.iloc[-1])
        latest_sma200 = float(sma_200.dropna().iloc[-1]) if len(sma_200.dropna()) > 0 else None
        latest_rsi = float(rsi_series.dropna().iloc[-1]) if len(rsi_series.dropna()) > 0 else None

        if latest_sma200 is not None and latest_close > latest_sma200:
            above_200d += 1
        if latest_rsi is not None:
            sector_rsis.append(latest_rsi)
            if latest_rsi > 50:
                rsi_above_50 += 1

    n = len(SECTOR_ETFS)
    s_above_200d = (above_200d / n) * 100
    s_rsi_above_50 = (rsi_above_50 / n) * 100

    if len(sector_rsis) >= 2:
        rsi_spread = max(sector_rsis) - min(sector_rsis)
    else:
        rsi_spread = 30.0  # default mid-range

    if rsi_spread < 20:
        s_spread = 100
    elif rsi_spread < 30:
        s_spread = 80
    elif rsi_spread < 40:
        s_spread = 60
    elif rsi_spread < 50:
        s_spread = 40
    else:
        s_spread = 20

    category_score = round(
        s_above_200d * 0.40 + s_rsi_above_50 * 0.35 + s_spread * 0.25
    )
    category_score = int(_clamp(category_score))

    return CategoryResult(
        score=category_score,
        weight=20,
        label="Breadth",
        metrics={
            "sectors_above_200d": MetricValue(value=f"{above_200d}/{n}", label="Sectors > 200d MA", status=_status(s_above_200d)),
            "sector_rsi_above_50": MetricValue(value=f"{rsi_above_50}/{n}", label="Sector RSI > 50", status=_status(s_rsi_above_50)),
            "sector_rsi_spread": MetricValue(value=round(rsi_spread, 1), label="Sector RSI Spread (max-min)", status=_status(s_spread)),
        },
    )


# ---------------------------------------------------------------------------
# 3.2.5  Macro/Liquidity Score (weight: 10%)
# ---------------------------------------------------------------------------

def _score_yield_trend(trend: str) -> float:
    return {"falling": 90, "flat": 70, "rising": 40}.get(trend, 70)


def _score_dxy_trend(trend: str) -> float:
    return {"falling": 90, "flat": 70, "rising": 40}.get(trend, 70)


def _score_fed_stance(stance: str) -> float:
    return {"dovish": 90, "neutral": 70, "hawkish": 30}.get(stance, 70)


def _score_fomc_proximity(days: int) -> float:
    if days > 30:
        return 100
    elif days > 14:
        return 80
    elif days > 7:
        return 50
    elif days > 3:
        return 30
    else:
        return 10


def score_macro(
    tnx_series: pd.Series,
    dxy_series: pd.Series,
    fomc_dates: list[date],
    today: date,
    mode: str = "swing",
) -> CategoryResult:
    trend_period = 5 if mode == "day" else 20

    yield_trend = classify_trend(tnx_series, trend_period)
    dxy_trend_val = classify_trend(dxy_series, trend_period)
    fed_stance = "neutral"  # hardcoded for v1

    # Days to next FOMC
    future_fomc = [d for d in fomc_dates if d >= today]
    if future_fomc:
        days_to_fomc = (min(future_fomc) - today).days
    else:
        days_to_fomc = 999  # no upcoming FOMC

    s_yield = _score_yield_trend(yield_trend)
    s_dxy = _score_dxy_trend(dxy_trend_val)
    s_fed = _score_fed_stance(fed_stance)
    s_fomc = _score_fomc_proximity(days_to_fomc)

    weight = 5 if mode == "day" else 10

    category_score = round(
        s_yield * 0.30 + s_dxy * 0.25 + s_fed * 0.20 + s_fomc * 0.25
    )
    category_score = int(_clamp(category_score))

    return CategoryResult(
        score=category_score,
        weight=weight,
        label="Macro",
        metrics={
            "yield_10y_trend": MetricValue(value=yield_trend, label="10Y Yield 20d Trend", status=_status(s_yield)),
            "dxy_trend": MetricValue(value=dxy_trend_val, label="DXY 20d Trend", status=_status(s_dxy)),
            "fed_stance": MetricValue(value=fed_stance, label="Fed Stance", status=_status(s_fed)),
            "fomc_proximity": MetricValue(value=days_to_fomc, label="Days to Next FOMC", status=_status(s_fomc)),
        },
    )


# ---------------------------------------------------------------------------
# 3.2.6  Market Quality Score (composite)
# ---------------------------------------------------------------------------

def compute_market_quality_score(categories: dict[str, CategoryResult]) -> int:
    """
    Weighted average of category scores using each category's own weight.
    Weights should sum to 100.
    """
    total = 0.0
    weight_sum = 0
    for cat in categories.values():
        total += cat.score * cat.weight
        weight_sum += cat.weight

    if weight_sum == 0:
        return 50

    result = total / weight_sum
    return int(_clamp(round(result)))


# ---------------------------------------------------------------------------
# 3.2.7  Decision Logic
# ---------------------------------------------------------------------------

def make_decision(market_quality_score: int) -> str:
    if market_quality_score >= 80:
        return "YES"
    elif market_quality_score >= 60:
        return "CAUTION"
    else:
        return "NO"


# ---------------------------------------------------------------------------
# 3.4  Alert Detection
# ---------------------------------------------------------------------------

def check_alerts(fomc_dates: list[date], economic_events: list[dict], today: date) -> Alert | None:
    """
    Return the most imminent high-impact event within 7 days.
    Priority: FOMC > CPI > NFP > other.
    """
    best_alert: Alert | None = None
    best_days = 999
    best_priority = 999

    priority_map = {"fomc": 0, "cpi": 1, "nfp": 2}

    # Check FOMC dates
    for d in fomc_dates:
        days_until = (d - today).days
        if 0 <= days_until <= 7:
            prio = priority_map["fomc"]
            if prio < best_priority or (prio == best_priority and days_until < best_days):
                best_alert = Alert(type="fomc", event="FOMC Meeting", days_until=days_until)
                best_days = days_until
                best_priority = prio

    # Check economic events for CPI / NFP
    for ev in economic_events:
        ev_date_str = ev.get("date", "")
        ev_name = ev.get("event", "").lower()
        ev_type = ev.get("type", "").lower()

        # Determine event type
        detected_type = None
        if "cpi" in ev_name or ev_type == "cpi":
            detected_type = "cpi"
        elif "nonfarm" in ev_name or "nfp" in ev_name or ev_type == "nfp":
            detected_type = "nfp"

        if detected_type is None:
            continue

        try:
            from datetime import datetime
            ev_date = datetime.strptime(ev_date_str, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            continue

        days_until = (ev_date - today).days
        if 0 <= days_until <= 7:
            prio = priority_map.get(detected_type, 999)
            if prio < best_priority or (prio == best_priority and days_until < best_days):
                label = "CPI Release" if detected_type == "cpi" else "Nonfarm Payrolls"
                best_alert = Alert(type=detected_type, event=label, days_until=days_until)
                best_days = days_until
                best_priority = prio

    return best_alert


# ---------------------------------------------------------------------------
# 3.2  Master orchestrator (used by dashboard router)
# ---------------------------------------------------------------------------

@dataclass
class DashboardResult:
    """Internal result from scoring, consumed by the router to build the API response."""
    categories: dict[str, CategoryResult] = field(default_factory=dict)
    market_quality_score: int = 0
    decision: str = "NO"
    alert: Alert | None = None


def compute_dashboard(
    market_data: Any,
    fred_data: Any | None,
    events: list[dict],
    mode: str = "swing",
) -> DashboardResult:
    """
    Orchestrates all scoring.
    market_data: MarketData dataclass from data_fetcher
    fred_data: FredData dataclass or None
    events: list of economic event dicts
    mode: 'swing' or 'day'
    """
    from app.services.data_fetcher import FredData, MarketData, load_fomc_dates

    today = date.today()
    ohlcv = market_data.ohlcv

    # Extract required series
    spy_df = ohlcv.get("SPY", pd.DataFrame())
    qqq_df = ohlcv.get("QQQ", pd.DataFrame())
    vix_df = ohlcv.get("^VIX", pd.DataFrame())
    vvix_df = ohlcv.get("^VVIX", pd.DataFrame())
    tnx_df = ohlcv.get("^TNX", pd.DataFrame())
    dxy_df = ohlcv.get("DX-Y.NYB", pd.DataFrame())

    vix_close = _get_close(vix_df) if not vix_df.empty else pd.Series(dtype=float)
    vvix_close = _get_close(vvix_df) if not vvix_df.empty else pd.Series(dtype=float)

    # For TNX: prefer FRED data if available, fall back to yfinance
    if fred_data and fred_data.dgs10 is not None and len(fred_data.dgs10) > 0:
        tnx_series = fred_data.dgs10
    else:
        tnx_series = _get_close(tnx_df) if not tnx_df.empty else pd.Series(dtype=float)

    dxy_series = _get_close(dxy_df) if not dxy_df.empty else pd.Series(dtype=float)

    sector_data = {sym: ohlcv[sym] for sym in SECTOR_ETFS if sym in ohlcv}

    fomc_dates = load_fomc_dates()

    # Score all categories
    categories: dict[str, CategoryResult] = {}

    if len(vix_close) > 0:
        categories["volatility"] = score_volatility(vix_close, vvix_close, mode)
    else:
        categories["volatility"] = CategoryResult(
            score=50, weight=25 if mode == "swing" else 30,
            label="Volatility", metrics={}
        )

    categories["momentum"] = score_momentum(sector_data, mode)

    if not spy_df.empty and not qqq_df.empty:
        categories["trend"] = score_trend(spy_df, qqq_df, mode)
    else:
        categories["trend"] = CategoryResult(score=50, weight=20, label="Trend", metrics={})

    categories["breadth"] = score_breadth(sector_data, mode)

    if len(tnx_series) > 0 and len(dxy_series) > 0:
        categories["macro"] = score_macro(tnx_series, dxy_series, fomc_dates, today, mode)
    else:
        categories["macro"] = CategoryResult(
            score=50, weight=10 if mode == "swing" else 5,
            label="Macro", metrics={}
        )

    mqs = compute_market_quality_score(categories)
    decision = make_decision(mqs)
    alert = check_alerts(fomc_dates, events, today)

    return DashboardResult(
        categories=categories,
        market_quality_score=mqs,
        decision=decision,
        alert=alert,
    )
