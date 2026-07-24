"""Unit tests for the ingest module."""
from datetime import date

from alerts.ingest import load_reports


def test_load_reports_parses_rows(tmp_path):
    csv_file = tmp_path / "reports.csv"
    csv_file.write_text(
        "date,category,severity,surface,description\n"
        "2026-07-01,checkout,high,web,Payment fails\n"
        "2026-07-01,Login,MEDIUM,iOS,Cannot sign in\n",
        encoding="utf-8",
    )

    reports = load_reports(csv_file)

    assert len(reports) == 2
    assert reports[0].date == date(2026, 7, 1)
    assert reports[0].category == "checkout"
    # category / severity / surface are normalized to lowercase
    assert reports[1].category == "login"
    assert reports[1].severity == "medium"
    assert reports[1].surface == "ios"


def test_load_reports_skips_malformed_rows(tmp_path):
    csv_file = tmp_path / "reports.csv"
    csv_file.write_text(
        "date,category,severity,surface,description\n"
        "not-a-date,checkout,high,web,bad date\n"
        "2026-07-02,,high,web,empty category\n"
        "2026-07-03,search,low,web,valid\n",
        encoding="utf-8",
    )

    reports = load_reports(csv_file)

    assert len(reports) == 1
    assert reports[0].category == "search"


def test_load_reports_requires_columns(tmp_path):
    csv_file = tmp_path / "bad.csv"
    csv_file.write_text("foo,bar\n1,2\n", encoding="utf-8")

    try:
        load_reports(csv_file)
    except ValueError as e:
        assert "date" in str(e)
    else:  # pragma: no cover
        raise AssertionError("expected ValueError for missing columns")
