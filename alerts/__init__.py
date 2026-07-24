"""Proactive Quality Alerts — detect emerging issue trends in customer reports
before they escalate.

Modules:
- models     : Report + Alert data models
- ingest     : load & normalize customer reports from CSV
- detector   : rolling-baseline spike / trend detection
- summarize  : plain-English alert summaries (LLM optional, offline fallback)
- cli        : command-line entry point
"""

__version__ = "0.1.0"
