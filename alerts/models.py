"""Data models for customer reports and generated alerts."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class Report:
    """A single customer report / support case."""

    date: date
    category: str
    severity: str = "unknown"
    surface: str = "unknown"
    description: str = ""


@dataclass
class Alert:
    """A proactive alert raised for an abnormal spike in a category."""

    category: str
    day: date
    count: int
    baseline_mean: float
    baseline_std: float
    z_score: float
    multiplier: float
    level: str  # "critical" | "warning"
    surfaces: list[str] = field(default_factory=list)
    top_severity: str = "unknown"

    @property
    def rank(self) -> tuple[int, float]:
        """Sort key: critical before warning, then by z-score (desc)."""
        level_weight = 0 if self.level == "critical" else 1
        return (level_weight, -self.z_score)
