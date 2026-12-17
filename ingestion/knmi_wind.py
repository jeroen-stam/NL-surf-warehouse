"""KNMI hourly station observations (uurgegevens) for wind and air temperature."""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta
from io import StringIO
from pathlib import Path
from typing import Any

import pandas as pd
import requests
import yaml

from ingestion.common import request_with_retry

LOGGER = logging.getLogger("nl_surf_warehouse")
CONFIG_PATH = Path(__file__).parent / "config" / "stations.yml"
FIXTURE_PATH = (
    Path(__file__).parent.parent / "tests" / "fixtures" / "knmi_uurgegevens.txt"
)
RAW_COLUMNS = [
    "station_id",
    "timestamp",
    "wind_speed_ms",
    "wind_direction_degrees",
    "wind_gust_ms",
    "air_temperature_c",
]
# DD codes that are not a direction: 0 = calm, 990 = variable.
NON_DIRECTION_CODES = (0, 990)


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    """Load KNMI endpoint, variable, and station configuration from YAML."""
    with path.open(encoding="utf-8") as config_file:
        return yaml.safe_load(config_file)


def parse_uurgegevens(text: str, config_path: Path = CONFIG_PATH) -> pd.DataFrame:
    """Parse a KNMI uurgegevens response into canonical units and UTC timestamps.

    * ``HH`` is the end of the hourly interval in UT and runs 1-24, so hour 24
      is midnight of the next day. The timestamp is the interval end; dbt
      staging derives the interval start for hourly alignment.
    * FH, FX, and T are integers in 0.1 units and are scaled per config.
    * DD 0 (calm) and 990 (variable) become NULL directions.
    * Blank fields (e.g. IJmuiden does not measure temperature) become NULL.
    """
    variables: dict[str, dict[str, Any]] = load_config(config_path)["knmi"]["variables"]
    lines = text.splitlines()
    header_line = next(
        (line for line in lines if line.lstrip("# ").startswith("STN,")), None
    )
    if header_line is None:
        raise ValueError("KNMI response has no '# STN,...' column header")
    header = [name.strip() for name in header_line.lstrip("# ").split(",")]
    missing = [
        name for name in ["STN", "YYYYMMDD", "HH", *variables] if name not in header
    ]
    if missing:
        raise ValueError(f"KNMI response is missing columns: {missing}")

    body = "\n".join(
        line for line in lines if line.strip() and not line.startswith("#")
    )
    if not body:
        return pd.DataFrame(columns=RAW_COLUMNS)
    frame = pd.read_csv(
        StringIO(body), header=None, names=header, skipinitialspace=True, dtype=str
    )
    frame = frame.apply(lambda column: column.str.strip())

    hours = pd.to_numeric(frame["HH"], errors="raise")
    if not hours.between(1, 24).all():
        raise ValueError("KNMI HH values must be between 1 and 24")
    days = pd.to_datetime(frame["YYYYMMDD"], format="%Y%m%d").dt.tz_localize(UTC)
    result = pd.DataFrame(
        {
            "station_id": frame["STN"].astype(str),
            "timestamp": days + pd.to_timedelta(hours, unit="h"),
        }
    )
    for code, spec in variables.items():
        values = pd.to_numeric(frame[code].replace("", pd.NA), errors="raise")
        result[spec["column"]] = values.astype("Float64") * float(spec["scale"])
    direction = result["wind_direction_degrees"]
    result["wind_direction_degrees"] = direction.mask(
        direction.isin(NON_DIRECTION_CODES)
    )
    return result[RAW_COLUMNS]


def read_knmi_fixture(
    path: Path = FIXTURE_PATH, config_path: Path = CONFIG_PATH
) -> pd.DataFrame:
    """Read and normalize the committed, network-free KNMI excerpt."""
    return parse_uurgegevens(path.read_text(encoding="utf-8"), config_path)


def fetch_knmi_observations(
    start: date,
    end: date,
    config_path: Path = CONFIG_PATH,
    session: requests.Session | None = None,
) -> pd.DataFrame:
    """Download hourly observations for configured stations and parse them.

    Whole days are requested from the day before ``start`` so that the
    interval ending at ``start`` 00:00 UT (reported as the previous day's
    HH=24) is included; the raw writer trims to the requested UTC range.
    """
    if end < start:
        raise ValueError("end date must be on or after start date")
    config = load_config(config_path)["knmi"]
    stations = [str(station["station_id"]) for station in config["stations"]]
    payload = {
        "start": f"{(start - timedelta(days=1)):%Y%m%d}01",
        "end": f"{end:%Y%m%d}24",
        "vars": ":".join(config["variables"]),
        "stns": ":".join(stations),
    }
    LOGGER.info("fetching_knmi_observations", extra={"stations": stations, **payload})
    response = request_with_retry(
        session or requests.Session(),
        "POST",
        config["uurgegevens_url"],
        data=payload,
        timeout=120,
    )
    observations = parse_uurgegevens(response.text, config_path)
    unexpected = set(observations["station_id"]) - set(stations)
    if unexpected:
        raise ValueError(f"KNMI returned unconfigured stations: {sorted(unexpected)}")
    LOGGER.info(
        "knmi_observations_parsed",
        extra={
            "row_count": len(observations),
            "latest": str(observations["timestamp"].max())
            if len(observations)
            else None,
            "fetched_at": datetime.now(UTC).isoformat(),
        },
    )
    return observations
