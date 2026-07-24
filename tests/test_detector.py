"""Unit tests for the spike / trend detector."""
from datetime import date, timedelta

from alerts.detector import build_daily_series, detect_alerts
from alerts.models import Report


def _series(category: str, counts: list[int], start: date = date(2026, 7, 1)) -> list[Report]:
    """Build reports where counts[i] reports occur on day start+i."""
    reports: list[Report] = []
    for i, n in enumerate(counts):
        for _ in range(n):
            reports.append(Report(date=start + timedelta(days=i), category=category, severity="high", surface="web"))
    return reports


def test_build_daily_series_fills_gaps():
    reports = [
        Report(date=date(2026, 7, 1), category="checkout"),
        Report(date=date(2026, 7, 3), category="checkout"),
    ]
    counts, days = build_daily_series(reports)

    # 3 consecutive days covered, middle day filled with 0
    assert len(days) == 3
    assert counts["checkout"][date(2026, 7, 2)] == 0
    assert counts["checkout"][date(2026, 7, 1)] == 1


def test_detects_clear_spike():
    # Flat baseline of ~3/day, then a spike to 18 on the last day.
    reports = _series("checkout", [3, 3, 4, 3, 3, 4, 3, 3, 18])

    alerts = detect_alerts(reports, window=7, z_threshold=2.5, min_count=3, lookback=1)

    assert len(alerts) == 1
    alert = alerts[0]
    assert alert.category == "checkout"
    assert alert.count == 18
    assert alert.level in {"critical", "warning"}
    assert alert.z_score >= 2.5


def test_no_alert_for_stable_series():
    reports = _series("search", [2, 3, 2, 3, 2, 3, 2, 3, 2])

    alerts = detect_alerts(reports, window=7, z_threshold=2.5, min_count=3, lookback=1)

    assert alerts == []


def test_min_count_suppresses_low_volume_noise():
    # A relative spike (1 -> 2) but below min_count should not alert.
    reports = _series("profile", [0, 0, 1, 0, 0, 1, 0, 0, 2])

    alerts = detect_alerts(reports, window=7, z_threshold=2.5, min_count=3, lookback=1)

    assert alerts == []


def test_alerts_sorted_critical_first():
    checkout = _series("checkout", [3, 3, 3, 3, 3, 3, 3, 3, 25])
    notifications = _series("notifications", [2, 2, 2, 2, 2, 2, 2, 2, 7])
    alerts = detect_alerts(checkout + notifications, window=7, z_threshold=2.5, min_count=3, lookback=1)

    assert len(alerts) == 2
    # Highest-impact (critical / biggest z) comes first.
    assert alerts[0].rank <= alerts[1].rank
