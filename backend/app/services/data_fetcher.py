import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import httpx
import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

# Enable yfinance built-in retries for resilience against transient failures
try:
    yf.config.network.retries = 3
except AttributeError:
    yf.set_config(retries=3)

ALL_TICKERS = [
    "SPY", "QQQ", "^VIX", "^VVIX", "DX-Y.NYB", "^TNX",
    "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC",
]


@dataclass
class MarketData:
    ohlcv: dict[str, pd.DataFrame] = field(default_factory=dict)
    current_prices: dict[str, float] = field(default_factory=dict)


@dataclass
class FredData:
    dgs10: pd.Series | None = None
    dgs2: pd.Series | None = None


@dataclass
class EconomicEvent:
    date: str
    event: str
    impact: str
    country: str


def _download_market_data() -> MarketData:
    """
    Synchronous yfinance batch download for all 17 tickers.
    Uses a single yf.download() call with all tickers batched.
    """
    result = MarketData()

    max_attempts = 3
    retry_delay = 2
    data = None

    for attempt in range(1, max_attempts + 1):
        try:
            data = yf.download(
                tickers=ALL_TICKERS,
                period="1y",
                interval="1d",
                group_by="ticker",
                threads=True,
            )

            if data is not None and not data.empty:
                break

            logger.warning(f"yfinance returned empty DataFrame (attempt {attempt}/{max_attempts})")
            if attempt < max_attempts:
                time.sleep(retry_delay)

        except Exception as e:
            logger.warning(f"yfinance download failed (attempt {attempt}/{max_attempts}): {e}")
            if attempt < max_attempts:
                time.sleep(retry_delay)
            else:
                logger.error(f"yfinance download failed after {max_attempts} attempts: {e}")
                return result

    if data is None or data.empty:
        logger.error("yfinance returned empty DataFrame after all retry attempts")
        return result

    for ticker in ALL_TICKERS:
        try:
            if len(ALL_TICKERS) == 1:
                ticker_df = data.copy()
            else:
                ticker_df = data[ticker].copy()

            # Drop rows where all values are NaN
            ticker_df = ticker_df.dropna(how="all")

            if ticker_df.empty:
                logger.warning(f"No data returned for {ticker}")
                continue

            # Flatten MultiIndex columns if present
            if isinstance(ticker_df.columns, pd.MultiIndex):
                ticker_df.columns = ticker_df.columns.get_level_values(-1)

            result.ohlcv[ticker] = ticker_df

            # Get latest close price
            close_col = None
            for col_name in ["Close", "close", "Adj Close"]:
                if col_name in ticker_df.columns:
                    close_col = col_name
                    break

            if close_col is not None:
                last_close = ticker_df[close_col].dropna().iloc[-1]
                result.current_prices[ticker] = float(last_close)

        except (KeyError, IndexError) as e:
            logger.warning(f"Failed to process {ticker}: {e}")
            continue

    return result


async def fetch_market_data() -> MarketData:
    """
    Fetch all required data in minimal API calls.
    Runs yfinance in thread pool since it's synchronous.
    """
    return await asyncio.to_thread(_download_market_data)


async def fetch_fred_data(api_key: str) -> FredData | None:
    """
    Fetch from FRED API using httpx:
      - DGS10 (10Y yield) -- last 60 observations
      - DGS2 (2Y yield) -- last 60 observations

    Graceful degradation: if FRED key missing or call fails, return None.
    """
    if not api_key:
        logger.info("FRED API key not configured, skipping FRED fetch")
        return None

    base_url = "https://api.stlouisfed.org/fred/series/observations"
    fred_data = FredData()

    async with httpx.AsyncClient(timeout=15.0) as client:
        for series_id, attr_name in [("DGS10", "dgs10"), ("DGS2", "dgs2")]:
            try:
                params = {
                    "series_id": series_id,
                    "api_key": api_key,
                    "file_type": "json",
                    "sort_order": "desc",
                    "limit": 60,
                }
                response = await client.get(base_url, params=params)
                response.raise_for_status()

                data = response.json()
                observations = data.get("observations", [])

                if not observations:
                    logger.warning(f"No observations returned for {series_id}")
                    continue

                # Parse into a pandas Series
                dates = []
                values = []
                for obs in observations:
                    if obs["value"] != ".":  # FRED uses "." for missing
                        dates.append(pd.Timestamp(obs["date"]))
                        values.append(float(obs["value"]))

                if dates and values:
                    series = pd.Series(values, index=dates, name=series_id)
                    series = series.sort_index()
                    setattr(fred_data, attr_name, series)

            except Exception as e:
                logger.warning(f"FRED fetch failed for {series_id}: {e}")
                continue

    return fred_data


async def fetch_economic_calendar(api_key: str) -> list[dict]:
    """
    Fetch from Finnhub /calendar/economic endpoint.
    Filter: country=US, next 60 days.
    Graceful degradation: if key missing or call fails, return hardcoded
    FOMC dates from fomc_2026.json.
    """
    if not api_key:
        logger.info("Finnhub API key not configured, falling back to hardcoded FOMC dates")
        return _load_fomc_as_events()

    try:
        today = date.today()
        from_date = today.strftime("%Y-%m-%d")
        to_date_val = date(today.year, min(today.month + 2, 12), today.day)
        to_date = to_date_val.strftime("%Y-%m-%d")

        url = "https://finnhub.io/api/v1/calendar/economic"

        async with httpx.AsyncClient(timeout=15.0) as client:
            params = {
                "from": from_date,
                "to": to_date,
                "token": api_key,
            }
            response = await client.get(url, params=params)
            response.raise_for_status()

            data = response.json()
            calendar = data.get("economicCalendar", [])

            # Filter for US high-impact events
            events = []
            for event in calendar:
                if event.get("country", "") == "US":
                    events.append({
                        "date": event.get("time", "")[:10],
                        "event": event.get("event", ""),
                        "impact": event.get("impact", ""),
                        "country": event.get("country", ""),
                    })

            if events:
                return events

            # If no events returned, fall back to hardcoded
            logger.warning("Finnhub returned no US events, falling back to hardcoded dates")
            return _load_fomc_as_events()

    except Exception as e:
        logger.warning(f"Finnhub fetch failed: {e}, falling back to hardcoded FOMC dates")
        return _load_fomc_as_events()


def load_fomc_dates() -> list[date]:
    """Load from backend/app/data/fomc_2026.json as fallback."""
    data_path = Path(__file__).parent.parent / "data" / "fomc_2026.json"
    try:
        with open(data_path, "r") as f:
            data = json.load(f)
        return [
            datetime.strptime(event["date"], "%Y-%m-%d").date()
            for event in data.get("events", [])
        ]
    except Exception as e:
        logger.error(f"Failed to load FOMC dates: {e}")
        return []


def _load_fomc_as_events() -> list[dict]:
    """Load FOMC dates and return them as event dicts for calendar fallback."""
    data_path = Path(__file__).parent.parent / "data" / "fomc_2026.json"
    try:
        with open(data_path, "r") as f:
            data = json.load(f)
        return data.get("events", [])
    except Exception as e:
        logger.error(f"Failed to load FOMC events: {e}")
        return []
