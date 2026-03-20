"""
Execution Window Score with 4 components (25% each).
"""

from __future__ import annotations

import logging

import pandas as pd

from app.models import ExecutionComponent, ExecutionResult
from app.services.indicators import compute_sma

logger = logging.getLogger(__name__)


def _get_close(df: pd.DataFrame) -> pd.Series:
    for col in ["Close", "close", "Adj Close"]:
        if col in df.columns:
            return df[col].dropna()
    raise KeyError("No close column found")


def _get_col(df: pd.DataFrame, names: list[str]) -> pd.Series:
    for col in names:
        if col in df.columns:
            return df[col].dropna()
    raise KeyError(f"No column found from {names}")


def _breakout_follow_through(all_data: dict[str, pd.DataFrame]) -> int:
    """
    For each of 13 tickers (SPY, QQQ, 11 sectors):
    is current close > 20d high (as of 1 day ago)?
    Score = (count / 13) * 100
    """
    tickers = ["SPY", "QQQ", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]
    count = 0
    total = 0

    for sym in tickers:
        df = all_data.get(sym)
        if df is None or df.empty:
            continue

        try:
            high = _get_col(df, ["High", "high"])
            close = _get_close(df)
        except KeyError:
            continue

        if len(high) < 21 or len(close) < 1:
            continue

        total += 1
        # 20d high as of 1 day ago (i.e., the 20 sessions ending at -2)
        high_20d = high.iloc[-21:-1].max()
        current_close = close.iloc[-1]

        if current_close > high_20d:
            count += 1

    if total == 0:
        return 50

    return round((count / total) * 100)


def _gain_holding(all_data: dict[str, pd.DataFrame]) -> int:
    """
    For each ticker: WIR = (close - low) / (high - low) on latest session.
    Average WIR across all 13 tickers.
    Score = avg_wir * 100
    """
    tickers = ["SPY", "QQQ", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]
    wirs: list[float] = []

    for sym in tickers:
        df = all_data.get(sym)
        if df is None or df.empty:
            continue

        try:
            close = _get_close(df)
            high = _get_col(df, ["High", "high"])
            low = _get_col(df, ["Low", "low"])
        except KeyError:
            continue

        if len(close) < 1 or len(high) < 1 or len(low) < 1:
            continue

        h = float(high.iloc[-1])
        l = float(low.iloc[-1])
        c = float(close.iloc[-1])

        if h == l:
            wirs.append(1.0)  # no range = price held
        else:
            wir = (c - l) / (h - l)
            wirs.append(max(0.0, min(1.0, wir)))

    if not wirs:
        return 50

    avg_wir = sum(wirs) / len(wirs)
    return round(avg_wir * 100)


def _pullback_buying(spy_data: pd.DataFrame) -> int:
    """
    Over last 10 sessions, count sessions where SPY low <= SMA(20) AND close > SMA(20).
    0 touches: 50 (no test)
    1-2 bounces / 0 failures: 90
    Any failure (close < SMA20 after touch): deduct 30 per failure, minimum 0
    """
    try:
        close = _get_close(spy_data)
        low = _get_col(spy_data, ["Low", "low"])
    except KeyError:
        return 50

    if len(close) < 30:
        return 50

    sma20 = compute_sma(close, 20)

    bounces = 0
    failures = 0

    # Last 10 sessions
    for i in range(-10, 0):
        if abs(i) > len(close) or abs(i) > len(low) or abs(i) > len(sma20.dropna()):
            continue

        try:
            low_val = float(low.iloc[i])
            close_val = float(close.iloc[i])
            sma_val = float(sma20.iloc[i])
        except (IndexError, ValueError):
            continue

        if pd.isna(sma_val):
            continue

        # Did price touch the 20d MA?
        if low_val <= sma_val:
            if close_val > sma_val:
                bounces += 1
            else:
                failures += 1

    if bounces == 0 and failures == 0:
        return 50  # no test

    if failures == 0 and bounces >= 1:
        return 90

    # Deduct 30 per failure from 90
    score = 90 - (failures * 30)
    return max(0, score)


def _multi_day_follow_through(spy_data: pd.DataFrame) -> int:
    """
    Over last 5 sessions, check if any session had:
    pct_change > 1.7% AND volume > 50d avg volume.
    Binary: found=100, not found=40.
    """
    try:
        close = _get_close(spy_data)
        volume = _get_col(spy_data, ["Volume", "volume"])
    except KeyError:
        return 40

    if len(close) < 51 or len(volume) < 51:
        return 40

    avg_vol_50 = volume.iloc[-51:-1].mean()

    for i in range(-5, 0):
        try:
            pct_change = (close.iloc[i] / close.iloc[i - 1] - 1) * 100
            vol = volume.iloc[i]

            if pct_change > 1.7 and vol > avg_vol_50:
                return 100
        except (IndexError, ZeroDivisionError):
            continue

    return 40


def score_execution_window(
    spy_data: pd.DataFrame,
    qqq_data: pd.DataFrame,
    sector_data: dict[str, pd.DataFrame],
) -> ExecutionResult:
    """
    Compute Execution Window Score from 4 equally-weighted components.
    """
    all_data: dict[str, pd.DataFrame] = {"SPY": spy_data, "QQQ": qqq_data}
    all_data.update(sector_data)

    bft = _breakout_follow_through(all_data)
    gh = _gain_holding(all_data)
    pb = _pullback_buying(spy_data)
    mdft = _multi_day_follow_through(spy_data)

    score = round((bft + gh + pb + mdft) / 4)

    return ExecutionResult(
        score=score,
        components={
            "breakout_follow_through": ExecutionComponent(value=bft, label="Breakout Follow-Through"),
            "gain_holding": ExecutionComponent(value=gh, label="Gain Holding"),
            "pullback_buying": ExecutionComponent(value=pb, label="Pullback Buying"),
            "multi_day_follow_through": ExecutionComponent(value=mdft, label="Multi-Day Follow-Through"),
        },
    )
