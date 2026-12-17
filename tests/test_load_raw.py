"""Tests for raw table writes, idempotency, and date-range handling."""

from datetime import date
from pathlib import Path

import pandas as pd

from ingestion.common import get_connection, normalize_timestamp, write_raw_table
from ingestion.load_raw import load_sources


def test_fixture_load_is_idempotent(tmp_path: Path) -> None:
    """Repeated loading replaces rather than duplicates the selected raw rows."""
    database = tmp_path / "fixture.duckdb"
    day = date(2026, 12, 14)
    first = load_sources("all", day, day, True, database)
    second = load_sources("all", day, day, True, database)

    # RWS: 3 series x 145 samples, minus the six 10-minute samples per series
    # before 00:00 UTC. KNMI: 2 stations x 24 hours, minus HH=24 (15 Dec 00:00 UTC).
    assert first == second == {"rws": 417, "knmi": 46}
    connection = get_connection(database)
    try:
        assert (
            connection.execute("SELECT COUNT(*) FROM raw.rws_waves").fetchone()[0]
            == 417
        )
        assert (
            connection.execute("SELECT COUNT(*) FROM raw.knmi_wind").fetchone()[0] == 46
        )
        assert (
            connection.execute(
                "SELECT COUNT(DISTINCT _batch_id) FROM raw.knmi_wind"
            ).fetchone()[0]
            == 1
        )
    finally:
        connection.close()


def test_naive_timestamp_is_amsterdam_local() -> None:
    """Naive source timestamps are localized before conversion to UTC."""
    assert normalize_timestamp("2024-01-01 10:00:00").isoformat() == (
        "2024-01-01T09:00:00+00:00"
    )


def test_raw_write_replaces_only_requested_source_and_range(tmp_path: Path) -> None:
    """Range replacement leaves neighboring dates and other source rows intact."""
    connection = get_connection(tmp_path / "ranges.duckdb")
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                ["2024-01-01T00:00:00Z", "2024-01-02T00:00:00Z"]
            ),
            "value": [1.0, 2.0],
        }
    )
    try:
        write_raw_table(
            connection, frame, "example", "rws", date(2024, 1, 1), date(2024, 1, 2)
        )
        write_raw_table(
            connection,
            frame.iloc[:1],
            "example",
            "rws",
            date(2024, 1, 1),
            date(2024, 1, 1),
        )
        count = connection.execute(
            "SELECT COUNT(*) FROM raw.example WHERE _source = 'rws'"
        ).fetchone()[0]
        assert count == 2
    finally:
        connection.close()
