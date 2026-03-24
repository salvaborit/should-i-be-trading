"""GET /api/dashboard endpoint — full dashboard payload."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query

from app.cache import FileCache
from app.config import settings
from app.models import (
    Alert,
    CategoryResult,
    DashboardResponse,
    ExecutionResult,
    SectorHeatmapEntry,
    TickerEntry,
)
from app.services.data_fetcher import (
    ALL_TICKERS,
    fetch_economic_calendar,
    fetch_fred_data,
    fetch_market_data,
    load_fomc_dates,
)
from app.services.execution import score_execution_window
from app.services.indicators import compute_rsi, compute_sma
from app.services.scoring import compute_dashboard
from app.services.summary import generate_summary

logger = logging.getLogger(__name__)
router = APIRouter()

import os
_cache_dir = os.environ.get("CACHE_DIR", "/app/cache")
cache = FileCache(cache_dir=_cache_dir)

SECTOR_ETFS = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]

SECTOR_NAMES = {
    "XLK": "Technology",
    "XLF": "Financials",
    "XLE": "Energy",
    "XLV": "Health Care",
    "XLI": "Industrials",
    "XLY": "Consumer Discretionary",
    "XLP": "Consumer Staples",
    "XLU": "Utilities",
    "XLB": "Materials",
    "XLRE": "Real Estate",
    "XLC": "Communication Services",
}


def _is_market_open() -> bool:
    """Simple check: US market is open Mon-Fri 9:30-16:00 ET."""
    from datetime import time as dt_time

    try:
        from zoneinfo import ZoneInfo
        et = datetime.now(ZoneInfo("America/New_York"))
    except Exception:
        # fallback: just use UTC offset approximation
        et = datetime.now(timezone.utc)

    if et.weekday() >= 5:  # Saturday=5, Sunday=6
        return False

    market_open = dt_time(9, 30)
    market_close = dt_time(16, 0)
    return market_open <= et.time() <= market_close


def _get_close(df, default=0.0):
    for col in ["Close", "close", "Adj Close"]:
        if col in df.columns:
            s = df[col].dropna()
            if len(s) > 0:
                return float(s.iloc[-1])
    return default


def _build_ticker_tape(market_data) -> list[TickerEntry]:
    """Build ticker tape entries for all tickers."""
    entries = []
    for sym in ALL_TICKERS:
        df = market_data.ohlcv.get(sym)
        if df is None or df.empty:
            continue

        close_col = None
        for col in ["Close", "close", "Adj Close"]:
            if col in df.columns:
                close_col = col
                break
        if close_col is None:
            continue

        close_series = df[close_col].dropna()
        if len(close_series) < 2:
            continue

        price = float(close_series.iloc[-1])
        prev = float(close_series.iloc[-2])
        if prev != 0:
            change_pct = round((price / prev - 1) * 100, 2)
        else:
            change_pct = 0.0

        entries.append(TickerEntry(symbol=sym, price=round(price, 2), change_pct=change_pct))

    return entries


def _build_sector_heatmap(market_data) -> list[SectorHeatmapEntry]:
    """Build sector heatmap entries."""
    entries = []
    for sym in SECTOR_ETFS:
        df = market_data.ohlcv.get(sym)
        if df is None or df.empty:
            continue

        close_col = None
        for col in ["Close", "close", "Adj Close"]:
            if col in df.columns:
                close_col = col
                break
        if close_col is None:
            continue

        close = df[close_col].dropna()
        if len(close) < 200:
            continue

        price = float(close.iloc[-1])
        prev = float(close.iloc[-2]) if len(close) >= 2 else price
        change_pct = round((price / prev - 1) * 100, 2) if prev != 0 else 0.0

        rsi_series = compute_rsi(close, 14)
        rsi_val = float(rsi_series.dropna().iloc[-1]) if len(rsi_series.dropna()) > 0 else 50.0

        sma20 = compute_sma(close, 20)
        sma50 = compute_sma(close, 50)
        sma200 = compute_sma(close, 200)

        above_20d = price > float(sma20.dropna().iloc[-1]) if len(sma20.dropna()) > 0 else False
        above_50d = price > float(sma50.dropna().iloc[-1]) if len(sma50.dropna()) > 0 else False
        above_200d = price > float(sma200.dropna().iloc[-1]) if len(sma200.dropna()) > 0 else False

        entries.append(SectorHeatmapEntry(
            symbol=sym,
            name=SECTOR_NAMES.get(sym, sym),
            change_pct=change_pct,
            rsi=round(rsi_val, 1),
            above_20d=above_20d,
            above_50d=above_50d,
            above_200d=above_200d,
        ))

    return entries


@router.get("/api/dashboard")
async def get_dashboard(
    mode: str = Query("swing", pattern="^(swing|day)$"),
) -> DashboardResponse:
    """
    Full dashboard endpoint.
    1. Check cache
    2. On miss: fetch -> compute -> cache -> return
    """
    cache_key = f"dashboard_{mode}"

    # Check cache
    cached = cache.get(cache_key, ttl_seconds=settings.cache_ttl_seconds)
    if cached is not None:
        try:
            return DashboardResponse(**cached)
        except Exception:
            logger.warning("Cached data failed validation, recomputing")

    # Fetch data in parallel
    try:
        market_data, fred_data, events = await asyncio.gather(
            fetch_market_data(),
            fetch_fred_data(settings.fred_api_key),
            fetch_economic_calendar(settings.finnhub_api_key),
        )
    except Exception as e:
        logger.error(f"Data fetching failed: {e}")
        stale = cache.get_stale(cache_key)
        if stale is not None:
            age_seconds = cache.age(cache_key)
            age_min = int(age_seconds / 60) if age_seconds else 0
            stale["data_warning"] = f"Using cached data from {age_min} minutes ago - live fetch failed"
            logger.warning(f"Serving stale cache for {cache_key} (age: {age_min}m)")
            return DashboardResponse(**stale)
        raise HTTPException(
            status_code=503,
            detail={"error": "Market data unavailable", "retry_after": 30},
        )

    # Validate we got some data
    if not market_data.ohlcv:
        stale = cache.get_stale(cache_key)
        if stale is not None:
            age_seconds = cache.age(cache_key)
            age_min = int(age_seconds / 60) if age_seconds else 0
            stale["data_warning"] = f"Using cached data from {age_min} minutes ago - live fetch failed"
            logger.warning(f"Serving stale cache for {cache_key} (age: {age_min}m)")
            return DashboardResponse(**stale)
        raise HTTPException(
            status_code=503,
            detail={"error": "Market data unavailable", "retry_after": 30},
        )

    # Compute scoring
    try:
        dashboard_result = compute_dashboard(market_data, fred_data, events, mode)
    except Exception as e:
        logger.error(f"Scoring computation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=503,
            detail={"error": "Scoring computation failed", "retry_after": 30},
        )

    # Compute execution window
    spy_df = market_data.ohlcv.get("SPY")
    qqq_df = market_data.ohlcv.get("QQQ")
    sector_data = {sym: market_data.ohlcv[sym] for sym in SECTOR_ETFS if sym in market_data.ohlcv}

    if spy_df is not None and qqq_df is not None:
        execution = score_execution_window(spy_df, qqq_df, sector_data)
    else:
        from app.models import ExecutionComponent
        execution = ExecutionResult(
            score=50,
            components={
                "breakout_follow_through": ExecutionComponent(value=50, label="Breakout Follow-Through"),
                "gain_holding": ExecutionComponent(value=50, label="Gain Holding"),
                "pullback_buying": ExecutionComponent(value=50, label="Pullback Buying"),
                "multi_day_follow_through": ExecutionComponent(value=50, label="Multi-Day Follow-Through"),
            },
        )

    # Generate summary
    summary = generate_summary(
        decision=dashboard_result.decision,
        mode=mode,
        market_quality_score=dashboard_result.market_quality_score,
        categories=dashboard_result.categories,
        execution=execution,
    )

    # Build auxiliary data
    ticker_tape = _build_ticker_tape(market_data)
    sector_heatmap = _build_sector_heatmap(market_data)

    # Build response
    response = DashboardResponse(
        timestamp=datetime.now(timezone.utc).isoformat(),
        market_open=_is_market_open(),
        mode=mode,
        decision=dashboard_result.decision,
        market_quality_score=dashboard_result.market_quality_score,
        execution_window_score=execution.score,
        summary=summary,
        alert=dashboard_result.alert,
        ticker_tape=ticker_tape,
        categories=dashboard_result.categories,
        execution_window=execution,
        sector_heatmap=sector_heatmap,
    )

    # Cache the response
    try:
        cache.set(cache_key, response.model_dump())
    except Exception as e:
        logger.warning(f"Failed to cache response: {e}")

    return response
