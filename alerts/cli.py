"""Command-line entry point for Proactive Quality Alerts.

Exits non-zero when a critical alert is present so it can gate a scheduled CI job.

Usage:
    python -m alerts.cli --data data/sample_reports.csv
    python -m alerts.cli --data data/sample_reports.csv --z 2.0 --window 5
"""
from __future__ import annotations

import argparse
import sys

from .detector import detect_alerts
from .ingest import load_reports
from .models import Alert
from .summarize import action_for, summarize

_ICON = {"critical": "🔴 CRITICAL", "warning": "🟠 WARNING "}


def _format_alert(a: Alert) -> str:
    surfaces = ", ".join(a.surfaces) if a.surfaces else "n/a"
    header = (
        f"{_ICON.get(a.level, a.level.upper())}  {a.category:<14} "
        f"{a.count} reports today  "
        f"(baseline ~{a.baseline_mean}, z={a.z_score}, {a.multiplier}× normal)"
    )
    detail = f"             Surfaces: {surfaces} · Top severity: {a.top_severity}"
    action = f"             → {action_for(a)}"
    return "\n".join([header, detail, action])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Proactive Quality Alerts")
    parser.add_argument("--data", required=True, help="Path to customer reports CSV")
    parser.add_argument("--window", type=int, default=7, help="Rolling baseline window (days)")
    parser.add_argument("--z", type=float, default=2.5, help="Z-score alert threshold")
    parser.add_argument("--spike", type=float, default=2.0, help="Spike multiplier threshold")
    parser.add_argument("--min-count", type=int, default=3, help="Minimum daily volume to consider")
    parser.add_argument("--lookback", type=int, default=1, help="Recent days to evaluate")
    args = parser.parse_args(argv)

    reports = load_reports(args.data)
    alerts = detect_alerts(
        reports,
        window=args.window,
        z_threshold=args.z,
        spike_multiplier=args.spike,
        min_count=args.min_count,
        lookback=args.lookback,
    )

    print(f"\nProactive Quality Alerts — window={args.window}d, z>={args.z}\n")

    if not alerts:
        print("✅ No abnormal report trends detected. All categories within normal range.\n")
        return 0

    for a in alerts:
        print(_format_alert(a))
        print()

    crit = sum(1 for a in alerts if a.level == "critical")
    warn = len(alerts) - crit
    print(f"{len(alerts)} alert(s): {crit} critical, {warn} warning.")
    print(f"Summary: {summarize(alerts)}\n")

    # Non-zero exit if a critical spike is present (useful for CI gating / paging).
    return 2 if crit else 0


if __name__ == "__main__":
    sys.exit(main())
