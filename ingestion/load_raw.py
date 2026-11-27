"""CLI for loading RWS and KNMI records into DuckDB's raw schema."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from ingestion.common import configure_logging, get_connection, write_raw_table
from ingestion.knmi_wind import fetch_knmi_observations, read_knmi_fixture
from ingestion.rws_waves import fetch_rws_observations, read_rws_fixture

LOGGER = logging.getLogger("nl_surf_warehouse")


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser for source and date selection."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("rws", "knmi", "all"), required=True)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument(
        "--fixtures", action="store_true", help="Load committed CSV fixtures"
    )
    return parser


def load_sources(
    source: str,
    start: date,
    end: date,
    fixtures: bool = False,
    database_path: str | Path | None = None,
) -> dict[str, int]:
    """Fetch or read selected sources and idempotently write their raw tables."""
    if end < start:
        raise ValueError("--end must be on or after --start")
    selected = ("rws", "knmi") if source == "all" else (source,)
    connection = get_connection(database_path)
    counts: dict[str, int] = {}
    try:
        for name in selected:
            if name == "rws":
                frame = (
                    read_rws_fixture()
                    if fixtures
                    else fetch_rws_observations(start, end)
                )
                counts[name] = write_raw_table(
                    connection, frame, "rws_waves", "rws", start, end
                )
            else:
                frame = (
                    read_knmi_fixture()
                    if fixtures
                    else fetch_knmi_observations(start, end)
                )
                counts[name] = write_raw_table(
                    connection, frame, "knmi_wind", "knmi", start, end
                )
    finally:
        connection.close()
    return counts


def main(argv: Sequence[str] | None = None) -> int:
    """Run the raw ingestion CLI and log the resulting row counts."""
    configure_logging()
    args = build_parser().parse_args(argv)
    counts = load_sources(args.source, args.start, args.end, args.fixtures)
    LOGGER.info("ingestion_complete", extra={"row_counts": counts})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
