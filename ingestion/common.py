"""Shared ingestion utilities for logging, retries, timestamps, and DuckDB."""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from datetime import UTC, date, datetime, timedelta
from datetime import time as datetime_time
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import duckdb
import pandas as pd
import requests

LOGGER = logging.getLogger("nl_surf_warehouse")


class JsonFormatter(logging.Formatter):
    """Render standard log records as one JSON object per line."""

    def format(self, record: logging.LogRecord) -> str:
        """Return a structured JSON representation of a log record."""
        standard_fields = set(logging.makeLogRecord({}).__dict__)
        extra_fields = {
            key: value
            for key, value in record.__dict__.items()
            if key not in standard_fields and not key.startswith("_")
        }
        return json.dumps(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                **extra_fields,
            }
        )


def configure_logging(level: int = logging.INFO) -> None:
    """Configure one structured console handler for application logs."""
    if not LOGGER.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        LOGGER.addHandler(handler)
    LOGGER.setLevel(level)
    LOGGER.propagate = False


def get_connection(
    database_path: str | Path | None = None,
) -> duckdb.DuckDBPyConnection:
    """Open the configured DuckDB file, creating its parent directory."""
    path = Path(database_path or os.environ.get("WAREHOUSE_PATH", "warehouse.duckdb"))
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path))


def request_with_retry(
    session: requests.Session,
    method: str,
    url: str,
    *,
    retries: int = 3,
    backoff_seconds: float = 0.5,
    **kwargs: Any,
) -> requests.Response:
    """Send an HTTP request with bounded exponential backoff on transient errors."""
    for attempt in range(retries + 1):
        try:
            response = session.request(method, url, **kwargs)
            if response.status_code < 500 and response.status_code != 429:
                response.raise_for_status()
                return response
            response.raise_for_status()
        except requests.RequestException:
            if attempt >= retries:
                raise
        time.sleep(backoff_seconds * (2**attempt))
    raise RuntimeError("HTTP retry loop exited unexpectedly")


def normalize_timestamp(value: Any) -> datetime:
    """Convert a timestamp to UTC; interpret naive values as Amsterdam local."""
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize(ZoneInfo("Europe/Amsterdam"))
    return timestamp.tz_convert("UTC").to_pydatetime()


def date_range_utc(start: date, end: date) -> tuple[datetime, datetime]:
    """Return an inclusive date range as a half-open UTC timestamp interval."""
    if end < start:
        raise ValueError("end date must be on or after start date")
    start_utc = datetime.combine(start, datetime_time.min, tzinfo=UTC)
    end_utc = datetime.combine(end + timedelta(days=1), datetime_time.min, tzinfo=UTC)
    return start_utc, end_utc


def write_raw_table(
    connection: duckdb.DuckDBPyConnection,
    dataframe: pd.DataFrame,
    table_name: str,
    source: str,
    start: date,
    end: date,
    batch_id: str | None = None,
) -> int:
    """Replace source rows in a raw table for an inclusive date range."""
    if not table_name.replace("_", "").isalnum():
        raise ValueError(f"Invalid table name: {table_name}")
    if "timestamp" not in dataframe.columns:
        raise ValueError("Raw records must include a timestamp column")

    batch = batch_id or str(uuid.uuid4())
    loaded_at = datetime.now(UTC)
    rows = dataframe.copy()
    rows["timestamp"] = rows["timestamp"].map(normalize_timestamp)
    rows["_source"] = source
    rows["_loaded_at"] = loaded_at
    rows["_batch_id"] = batch
    start_utc, end_utc = date_range_utc(start, end)
    rows = rows.loc[
        (rows["timestamp"] >= start_utc) & (rows["timestamp"] < end_utc)
    ].copy()

    connection.execute("CREATE SCHEMA IF NOT EXISTS raw")
    relation = f"raw.{table_name}"
    frame_name = f"staged_{table_name}"
    connection.register(frame_name, rows)
    try:
        connection.execute(
            f"CREATE TABLE IF NOT EXISTS {relation} AS "
            f"SELECT * FROM {frame_name} LIMIT 0"
        )
        connection.execute("BEGIN TRANSACTION")
        existing_columns = [
            row[0] for row in connection.execute(f"DESCRIBE {relation}").fetchall()
        ]
        if existing_columns != list(rows.columns):
            raise ValueError(
                f"Raw table {relation} has columns {existing_columns}; "
                f"incoming records have {list(rows.columns)}"
            )
        connection.execute(
            f"DELETE FROM {relation} "
            "WHERE _source = ? AND timestamp >= ? AND timestamp < ?",
            [source, start_utc, end_utc],
        )
        connection.execute(f"INSERT INTO {relation} SELECT * FROM {frame_name}")
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise
    finally:
        connection.unregister(frame_name)
    LOGGER.info(
        "raw_table_replaced",
        extra={
            "source": source,
            "table": relation,
            "row_count": len(rows),
            "batch_id": batch,
        },
    )
    return len(rows)
