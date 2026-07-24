"""Turn alerts into a plain-English summary.

Uses an LLM when OPENAI_API_KEY is set; otherwise a deterministic template so the
tool always runs offline (and in CI) without an API key.
"""
from __future__ import annotations

import os
import sys

from .models import Alert

_ACTION = {
    "critical": "Page the owning team and open a bridge.",
    "warning": "Investigate before it escalates.",
}


def summarize_rule_based(alerts: list[Alert]) -> str:
    """Deterministic, dependency-free summary."""
    if not alerts:
        return "No abnormal report trends detected. All categories within normal range."

    crit = sum(1 for a in alerts if a.level == "critical")
    warn = len(alerts) - crit
    top = alerts[0]
    lead = (
        f"{len(alerts)} emerging trend(s) detected — {crit} critical, {warn} warning. "
        f'Biggest signal: "{top.category}" at {top.count} reports today '
        f"(~{top.multiplier}× normal)."
    )
    return lead


def summarize_with_llm(alerts: list[Alert]) -> str:
    """LLM-enhanced narrative summary (optional)."""
    from openai import OpenAI

    lines = [
        f'- {a.level.upper()} "{a.category}": {a.count} today vs baseline '
        f"~{a.baseline_mean} (z={a.z_score}, {a.multiplier}x), surfaces={a.surfaces}, "
        f"top_severity={a.top_severity}"
        for a in alerts
    ]
    prompt = (
        "You are an on-call quality engineer. Summarize these emerging customer-report "
        "trends in 2-3 sentences for an incident channel. Be specific and action-oriented.\n\n"
        + "\n".join(lines)
    )
    client = OpenAI()
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return resp.choices[0].message.content.strip()


def summarize(alerts: list[Alert]) -> str:
    if os.getenv("OPENAI_API_KEY"):
        try:
            return summarize_with_llm(alerts)
        except Exception as e:  # noqa: BLE001 - fall back gracefully
            print(f"[warn] LLM summary failed ({e}); using rule-based summary.", file=sys.stderr)
    return summarize_rule_based(alerts)


def action_for(alert: Alert) -> str:
    return _ACTION.get(alert.level, "Review the trend.")
