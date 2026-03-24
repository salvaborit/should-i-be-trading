"""Pydantic response models for the dashboard API."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class MetricValue(BaseModel):
    value: float | str
    label: str
    status: str  # "green" | "amber" | "red"


class CategoryResult(BaseModel):
    score: int
    weight: int
    label: str
    metrics: dict[str, MetricValue]


class ExecutionComponent(BaseModel):
    value: int
    label: str


class ExecutionResult(BaseModel):
    score: int
    components: dict[str, ExecutionComponent]


class Alert(BaseModel):
    type: str  # "fomc" | "cpi" | "nfp"
    event: str
    days_until: int


class SectorHeatmapEntry(BaseModel):
    symbol: str
    name: str
    change_pct: float
    rsi: float
    above_20d: bool
    above_50d: bool
    above_200d: bool


class TickerEntry(BaseModel):
    symbol: str
    price: float
    change_pct: float


class DashboardResponse(BaseModel):
    timestamp: str
    market_open: bool
    mode: str
    decision: str
    market_quality_score: int
    execution_window_score: int
    summary: str
    alert: Optional[Alert] = None
    ticker_tape: list[TickerEntry]
    categories: dict[str, CategoryResult]
    execution_window: ExecutionResult
    sector_heatmap: list[SectorHeatmapEntry]
    data_warning: Optional[str] = None
