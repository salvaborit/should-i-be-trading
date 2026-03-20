"""Technical indicator functions for the scoring engine."""

import numpy as np
import pandas as pd
import pandas_ta as ta


def compute_sma(series: pd.Series, period: int) -> pd.Series:
    """Simple Moving Average using pandas .rolling(period).mean()"""
    return series.rolling(window=period).mean()


def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """RSI using pandas_ta.rsi(series, length=period)"""
    result = ta.rsi(series, length=period)
    if result is None:
        return pd.Series(dtype=float)
    return result


def compute_atr(
    high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14
) -> pd.Series:
    """ATR using pandas_ta.atr(high, low, close, length=period)"""
    result = ta.atr(high, low, close, length=period)
    if result is None:
        return pd.Series(dtype=float)
    return result


def compute_percentile(value: float, series: pd.Series, lookback: int = 252) -> float:
    """Percentile rank of value within last `lookback` values. Returns 0-100."""
    recent = series.dropna().tail(lookback)
    if len(recent) == 0:
        return 50.0
    count_below = (recent < value).sum()
    return float(count_below / len(recent) * 100)


def classify_trend(series: pd.Series, period: int = 20) -> str:
    """
    Classify trend direction over `period` days using linear regression slope.
    Returns: 'rising' | 'falling' | 'flat'
    Thresholds: slope > +0.05 std = rising, < -0.05 std = falling, else flat.
    """
    recent = series.dropna().tail(period)
    if len(recent) < 3:
        return "flat"

    x = np.arange(len(recent), dtype=float)
    y = recent.values.astype(float)

    # Linear regression slope
    slope = np.polyfit(x, y, 1)[0]

    # Standard deviation of the series for threshold scaling
    std = np.std(y)
    if std == 0:
        return "flat"

    threshold = 0.05 * std
    if slope > threshold:
        return "rising"
    elif slope < -threshold:
        return "falling"
    else:
        return "flat"


def classify_regime(
    close: pd.Series, sma_20: pd.Series, sma_50: pd.Series, sma_200: pd.Series
) -> str:
    """
    Regime classification based on MA alignment.
    Uses latest row values for comparison.

    - 'strong_uptrend': close > sma_20 > sma_50 > sma_200
    - 'uptrend': close > sma_50 > sma_200
    - 'neutral': close > sma_200 but not above sma_50
    - 'downtrend': close < sma_200
    - 'strong_downtrend': close < sma_20 < sma_50 < sma_200
    """
    c = close.dropna().iloc[-1]
    s20 = sma_20.dropna().iloc[-1]
    s50 = sma_50.dropna().iloc[-1]
    s200 = sma_200.dropna().iloc[-1]

    if c > s20 and s20 > s50 and s50 > s200:
        return "strong_uptrend"
    if c > s50 and s50 > s200:
        return "uptrend"
    if c > s200:
        return "neutral"
    if c < s20 and s20 < s50 and s50 < s200:
        return "strong_downtrend"
    return "downtrend"


def estimate_put_call_from_vix(vix: float) -> float:
    """
    Approximate put/call ratio from VIX level.
    Linear interpolation between known points.
    Clamp output to [0.5, 2.0].
    """
    # Mapping points: (VIX, put/call)
    points = [
        (10, 0.65),
        (15, 0.80),
        (20, 0.95),
        (25, 1.10),
        (30, 1.25),
        (40, 1.50),
    ]

    # Below minimum
    if vix <= points[0][0]:
        return max(0.5, points[0][1])

    # Above maximum
    if vix >= points[-1][0]:
        return min(2.0, points[-1][1])

    # Linear interpolation
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        if x0 <= vix <= x1:
            t = (vix - x0) / (x1 - x0)
            result = y0 + t * (y1 - y0)
            return max(0.5, min(2.0, result))

    return 0.95  # fallback
