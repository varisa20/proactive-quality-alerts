"""Rolling-baseline spike / trend detection for customer reports.

The algorithm is intentionally simple, deterministic, and explainable:

For each category, build a daily volume series (gaps filled with 0). For each
evaluated day, compare its volume to a rolling baseline (mean + std of the prior
`window` days). Raise an alert when the day is both *material* (>= min_count) and
*abnormal* (z-score >= z_threshold OR volume >= mean * spike_multiplier).
"""
from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from datetime import date, timedelta

from .models import Alert, Report

_SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1, "unknown": 0}


def build_daily_series(
    reports: list[Report],
) -> tuple[dict[str, dict[date, int]], list[date]]:
    """Return per-category {day: count} plus the full sorted list of days covered."""
    if not reports:
        return {}, []

    min_day = min(r.date for r in reports)
    max_day = max(r.date for r in reports)
    all_days: list[date] = []
    d = min_day
    while d <= max_day:
        all_days.append(d)
        d += timedelta(days=1)

    counts: dict[str, dict[date, int]] = defaultdict(lambda: {day: 0 for day in all_days})
    for r in reports:
        counts[r.category][r.date] += 1

    return counts, all_days


def _classify(z_score: float) -> str | None:
    if z_score >= 4.0:
        return "critical"
    if z_score >= 2.5:
        return "warning"
    return None


def detect_alerts(
    reports: list[Report],
    *,
    window: int = 7,
    z_threshold: float = 2.5,
    spike_multiplier: float = 2.0,
    min_count: int = 3,
    lookback: int = 1,
) -> list[Alert]:
    """Detect abnormal spikes and return alerts, highest-priority first."""
    counts, all_days = build_daily_series(reports)
    if not all_days:
        return []

    eval_days = set(all_days[-lookback:])
    reports_by_cat_day: dict[tuple[str, date], list[Report]] = defaultdict(list)
    for r in reports:
        reports_by_cat_day[(r.category, r.date)].append(r)

    alerts: list[Alert] = []

    for category, series in counts.items():
        for i, day in enumerate(all_days):
            if day not in eval_days:
                continue

            today = series[day]
            if today < min_count:
                continue

            baseline_days = all_days[max(0, i - window):i]
            baseline_values = [series[d] for d in baseline_days]
            if len(baseline_values) < 2:
                continue

            mean = statistics.fmean(baseline_values)
            std = statistics.pstdev(baseline_values)

            if std > 0:
                z = (today - mean) / std
            else:
                # No historical variance: treat any material jump above a flat
                # baseline as a strong signal.
                z = float("inf") if today > mean else 0.0

            multiplier = (today / mean) if mean > 0 else float("inf")

            is_abnormal = z >= z_threshold or (mean > 0 and multiplier >= spike_multiplier)
            if not is_abnormal:
                continue

            # Cap infinities for display/classification stability.
            z_display = z if z != float("inf") else 6.0
            level = _classify(z_display)
            if level is None:
                level = "critical" if multiplier >= spike_multiplier * 1.5 else "warning"

            day_reports = reports_by_cat_day[(category, day)]
            surfaces = sorted({r.surface for r in day_reports if r.surface != "unknown"})
            top_severity = max(
                (r.severity for r in day_reports),
                key=lambda s: _SEVERITY_ORDER.get(s, 0),
                default="unknown",
            )

            alerts.append(
                Alert(
                    category=category,
                    day=day,
                    count=today,
                    baseline_mean=round(mean, 1),
                    baseline_std=round(std, 2),
                    z_score=round(z_display, 1),
                    multiplier=round(multiplier if multiplier != float("inf") else 0.0, 1),
                    level=level,
                    surfaces=surfaces,
                    top_severity=top_severity,
                )
            )

    alerts.sort(key=lambda a: a.rank)
    return alerts
