"""Trend calculation engine based strictly on stored observation timestamps."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

WINDOW_DAYS: dict[str, Optional[int]] = {
    "24h": 1,
    "7d": 7,
    "30d": 30,
    "90d": 90,
    "all": None,
}


@dataclass
class TrendMetrics:
    window_label: str
    mention_count: int
    previous_mention_count: int
    growth_pct: Optional[float]
    trend_status: str  # "emerging" | "rising" | "steady" | "declining" | "insufficient_history"
    has_sufficient_history: bool


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_trend_metrics(
    observed_dates: list[datetime],
    window_label: str = "30d",
    now: Optional[datetime] = None,
) -> TrendMetrics:
    now_utc = _ensure_utc(now or datetime.now(timezone.utc))
    dates = [_ensure_utc(d) for d in observed_dates]

    days = WINDOW_DAYS.get(window_label, 30)
    if days is None:
        return TrendMetrics(
            window_label="all",
            mention_count=len(dates),
            previous_mention_count=0,
            growth_pct=None,
            trend_status="steady" if len(dates) >= 2 else "insufficient_history",
            has_sufficient_history=len(dates) >= 2,
        )

    current_start = now_utc - timedelta(days=days)
    prev_start = current_start - timedelta(days=days)

    current_count = sum(1 for d in dates if current_start <= d <= now_utc)
    prev_count = sum(1 for d in dates if prev_start <= d < current_start)

    if current_count + prev_count < 2:
        return TrendMetrics(
            window_label=window_label,
            mention_count=current_count,
            previous_mention_count=prev_count,
            growth_pct=None,
            trend_status="insufficient_history",
            has_sufficient_history=False,
        )

    if prev_count == 0:
        return TrendMetrics(
            window_label=window_label,
            mention_count=current_count,
            previous_mention_count=0,
            growth_pct=100.0 if current_count >= 2 else None,
            trend_status="emerging" if current_count >= 2 else "insufficient_history",
            has_sufficient_history=current_count >= 2,
        )

    growth_pct = round(((current_count - prev_count) / prev_count) * 100.0, 1)
    if growth_pct >= 25.0:
        status = "rising"
    elif growth_pct <= -25.0:
        status = "declining"
    else:
        status = "steady"

    return TrendMetrics(
        window_label=window_label,
        mention_count=current_count,
        previous_mention_count=prev_count,
        growth_pct=growth_pct,
        trend_status=status,
        has_sufficient_history=True,
    )
