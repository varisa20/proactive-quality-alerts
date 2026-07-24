"""Load and normalize customer reports from CSV.

Expected columns (header row, case-insensitive):
    date, category, severity, surface, description

- `date` accepts YYYY-MM-DD.
- Unknown/missing optional fields default to "unknown" / "".
- Rows with an unparseable date or empty category are skipped.
"""
from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path

from .models import Report

_REQUIRED = "date"
_CATEGORY = "category"


def _parse_date(value: str) -> date | None:
    value = (value or "").strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def load_reports(path: str | Path) -> list[Report]:
    """Read reports from a CSV file, skipping malformed rows."""
    path = Path(path)
    reports: list[Report] = []

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        # Normalize header names to lowercase for tolerant lookups.
        field_map = {(name or "").strip().lower(): name for name in (reader.fieldnames or [])}

        if _REQUIRED not in field_map or _CATEGORY not in field_map:
            raise ValueError(
                f"CSV must contain 'date' and 'category' columns; got {reader.fieldnames}"
            )

        def get(row: dict[str, str], key: str, default: str = "") -> str:
            src = field_map.get(key)
            return (row.get(src, default) if src else default) or default

        for row in reader:
            parsed = _parse_date(get(row, "date"))
            category = get(row, "category").strip().lower()
            if parsed is None or not category:
                continue
            reports.append(
                Report(
                    date=parsed,
                    category=category,
                    severity=(get(row, "severity", "unknown").strip().lower() or "unknown"),
                    surface=(get(row, "surface", "unknown").strip().lower() or "unknown"),
                    description=get(row, "description").strip(),
                )
            )

    return reports
