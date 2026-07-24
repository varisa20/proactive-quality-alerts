# Proactive Quality Alerts

Catch product-quality issues **before members report them en masse.**

This tool ingests a stream of customer reports (support cases, in-app reports, bug
submissions), tracks the volume of each issue category over time, and raises a
**proactive alert** the moment a category spikes above its normal baseline — so
Engineering and Product can act on an emerging trend instead of reacting to a flood
of tickets days later.

Built to mirror a real shift-left quality workflow: **detect early, alert clearly,
prioritize by impact.**

---

## Why it matters

Most quality signals arrive too late — by the time an issue is "obviously" trending,
thousands of members have already hit it. Proactive Quality Alerts watches the
per-category report volume day over day, compares it to a rolling baseline, and flags
statistically abnormal spikes early with a clear, prioritized, human-readable summary.

## What it does

- **Ingests** customer reports from CSV (date, category, severity, surface, description).
- **Builds a daily time series** per issue category, filling gaps so trends are accurate.
- **Detects anomalies** using a rolling baseline (mean + standard deviation) and a
  z-score / spike-multiplier rule — no ML training required, fully deterministic.
- **Ranks alerts** by severity and impact so the biggest emerging issue is on top.
- **Summarizes** the alerts in plain English (LLM-enhanced when an API key is set;
  deterministic fallback otherwise, so it always runs offline).
- **Gates CI** — exits non-zero when a critical spike is detected, so it can run on a
  schedule and page the right team.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run detection on the bundled sample data
python -m alerts.cli --data data/sample_reports.csv
```

Example output:

```
Proactive Quality Alerts — window=7d, z>=2.5

🔴 CRITICAL  checkout        18 reports today  (baseline ~4.1, z=4.8, 4.4× normal)
             Surfaces: web, ios · Top severity: high
             → Emerging spike in "checkout". Page the owning team and open a bridge.

🟠 WARNING   notifications    7 reports today  (baseline ~2.6, z=2.7, 2.7× normal)
             Surfaces: android · Top severity: medium
             → Above-normal trend in "notifications". Investigate before it escalates.

2 alert(s): 1 critical, 1 warning.
```

## How the detection works

For each issue category:

1. Aggregate the number of reports per day.
2. For the current day *t*, compute a **rolling baseline** from the previous `window`
   days (default 7): the mean and standard deviation of daily volume.
3. Compute the **z-score**: `(today − mean) / std`.
4. Raise an alert when the day is both **material** (`today ≥ min_count`) and
   **abnormal** (`z ≥ z_threshold` **or** `today ≥ mean × spike_multiplier`).
5. Classify severity from the z-score magnitude and rank alerts accordingly.

This favors **precision and explainability** — every alert shows exactly why it fired
(baseline, z-score, multiplier), which is what an on-call engineer needs to trust it.

## Run the tests

```bash
pytest -v
```

## Project layout

```
alerts/
  models.py       Report + Alert data models
  ingest.py       Load & normalize customer reports from CSV
  detector.py     Rolling-baseline spike / trend detection
  summarize.py    Plain-English alert summary (LLM optional, offline fallback)
  cli.py          Command-line entry point (CI-gating exit codes)
data/
  sample_reports.csv   Synthetic reports with an injected checkout spike
tests/            Unit tests for ingest + detector
.github/workflows/ci.yml   Runs the suite on every push
```

## Configuration

| Flag | Default | Meaning |
|------|---------|---------|
| `--window` | `7` | Rolling baseline window in days |
| `--z` | `2.5` | Z-score threshold for an alert |
| `--spike` | `2.0` | Alert if today ≥ baseline × this multiplier |
| `--min-count` | `3` | Ignore categories below this daily volume |
| `--lookback` | `1` | How many recent days to evaluate for alerts |

---

_Note: sample data is synthetic. No real customer data is included._
