"""KNMI Data Platform file ingestion for wind and air-temperature observations."""

from __future__ import annotations

import logging
import os
import re
from datetime import date
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pandas as pd
import requests
import yaml

from ingestion.common import normalize_timestamp, request_with_retry

LOGGER = logging.getLogger("nl_surf_warehouse")
CONFIG_PATH = Path(__file__).parent / "config" / "stations.yml"
FIXTURE_PATH = (
    Path(__file__).parent.parent / "tests" / "fixtures" / "knmi_observations.csv"
)


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    """Load KNMI dataset, station, and variable configuration from YAML."""
    with path.open(encoding="utf-8") as config_file:
        return yaml.safe_load(config_file)


def parse_knmi_frame(
    frame: pd.DataFrame, config_path: Path = CONFIG_PATH
) -> pd.DataFrame:
    """Parse configured KNMI CSV columns into the warehouse's wind record shape."""
    config = load_config(config_path)["knmi"]["csv_columns"]
    aliases = {
        "station_id": config["station_id"],
        "timestamp": config["timestamp"],
        "wind_speed_ms": config["wind_speed_ms"],
        "wind_direction_degrees": config["wind_direction_degrees"],
        "wind_gust_ms": config["wind_gust_ms"],
        "air_temperature_c": config["air_temperature_c"],
    }
    defaults = {
        "station_id": "station_id",
        "timestamp": "timestamp",
        "wind_speed_ms": "wind_speed_ms",
        "wind_direction_degrees": "wind_direction_degrees",
        "wind_gust_ms": "wind_gust_ms",
        "air_temperature_c": "air_temperature_c",
    }
    selected = {
        field: column if column != "TODO_VERIFY" else defaults[field]
        for field, column in aliases.items()
    }
    missing = [column for column in selected.values() if column not in frame.columns]
    if missing:
        raise ValueError(
            f"KNMI data is missing configured columns: {', '.join(missing)}"
        )
    result = frame[list(selected.values())].copy()
    result.columns = list(selected)
    result["station_id"] = result["station_id"].astype(str)
    result["timestamp"] = result["timestamp"].map(normalize_timestamp)
    numeric = [
        "wind_speed_ms",
        "wind_direction_degrees",
        "wind_gust_ms",
        "air_temperature_c",
    ]
    for column in numeric:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    if result[numeric].isna().any().any():
        raise ValueError("KNMI data contains missing or non-numeric measurements")
    return result


def read_knmi_fixture(path: Path = FIXTURE_PATH) -> pd.DataFrame:
    """Read and normalize the committed, network-free KNMI CSV example."""
    return parse_knmi_frame(pd.read_csv(path))


def _verified_config(config: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Reject unresolved source identifiers before making any KNMI requests."""
    open_data = config["knmi"]["open_data"]
    stations = config["knmi"]["stations"]
    required = [
        open_data["dataset_name"],
        open_data["version"],
        open_data["file_format"],
        open_data["filename_date_regex"],
        open_data["filename_date_format"],
        *config["knmi"]["csv_columns"].values(),
        *config["knmi"]["csv_units"].values(),
        *(station["station_id"] for station in stations),
    ]
    if any(value == "TODO_VERIFY" for value in required):
        raise ValueError(
            "Verify KNMI dataset, version, file format, filename date format, "
            "stations, CSV columns, and units in ingestion/config/stations.yml"
        )
    expected_units = {
        "wind_speed_ms": "m/s",
        "wind_direction_degrees": "degrees",
        "wind_gust_ms": "m/s",
        "air_temperature_c": "degC",
    }
    if config["knmi"]["csv_units"] != expected_units:
        raise ValueError(
            "KNMI CSV fields must be verified to use canonical units "
            "(m/s, degrees, degC); add explicit conversions otherwise"
        )
    return open_data, [str(station["station_id"]) for station in stations]


def fetch_knmi_observations(
    start: date,
    end: date,
    config_path: Path = CONFIG_PATH,
    api_key: str | None = None,
    session: requests.Session | None = None,
) -> pd.DataFrame:
    """List, download, and parse configured KNMI CSV files for the date range."""
    if end < start:
        raise ValueError("end date must be on or after start date")
    token = api_key or os.environ.get("KNMI_API_KEY")
    if not token:
        raise ValueError("Set KNMI_API_KEY to fetch live KNMI observations")
    config = load_config(config_path)
    open_data, station_ids = _verified_config(config)
    if open_data["file_format"].lower() != "csv":
        raise ValueError(
            "The KNMI adapter currently supports CSV files; verify a CSV "
            "dataset or add an explicit parser for the selected format"
        )
    date_regex = re.compile(open_data["filename_date_regex"])
    client = session or requests.Session()
    base_url = open_data["base_url"].rstrip("/")
    dataset = quote(str(open_data["dataset_name"]), safe="")
    version = quote(str(open_data["version"]), safe="")
    files_url = f"{base_url}/datasets/{dataset}/versions/{version}/files"
    filenames: list[str] = []
    page_token: str | None = None
    while True:
        params: dict[str, str | int] = {"maxKeys": 1000, "sorting": "asc"}
        if page_token:
            params["nextPageToken"] = page_token
        payload = request_with_retry(
            client,
            "GET",
            files_url,
            headers={"Authorization": token},
            params=params,
            timeout=30,
        ).json()
        if "error" in payload:
            raise RuntimeError(f"KNMI file listing failed: {payload['error']}")
        filenames.extend(
            item["filename"]
            for item in payload.get("files", [])
            if "filename" in item
        )
        page_token = payload.get("nextPageToken")
        if not page_token:
            break
    LOGGER.info(
        "knmi_file_listing_complete",
        extra={"file_count": len(filenames)},
    )

    matching: list[str] = []
    date_format = open_data["filename_date_format"]
    for filename in filenames:
        match = date_regex.search(filename)
        if match is None:
            raise ValueError(
                f"Filename does not match configured KNMI date regex: {filename}"
            )
        file_date = pd.to_datetime(match.group(0), format=date_format).date()
        if start <= file_date <= end:
            matching.append(filename)
    frames: list[pd.DataFrame] = []
    for filename in matching:
        encoded_filename = quote(filename, safe="")
        url_endpoint = f"{files_url}/{encoded_filename}/url"
        download_payload = request_with_retry(
            client,
            "GET",
            url_endpoint,
            headers={"Authorization": token},
            timeout=30,
        ).json()
        download_url = download_payload.get("temporaryDownloadUrl")
        if not download_url:
            raise RuntimeError(f"KNMI returned no download URL for {filename}")
        content = request_with_retry(client, "GET", download_url, timeout=60).content
        frame = pd.read_csv(BytesIO(content))
        frames.append(parse_knmi_frame(frame, config_path))

    if not frames:
        return pd.DataFrame(
            {
                "station_id": pd.Series(dtype="object"),
                "timestamp": pd.Series(dtype="datetime64[ns, UTC]"),
                "wind_speed_ms": pd.Series(dtype="float64"),
                "wind_direction_degrees": pd.Series(dtype="float64"),
                "wind_gust_ms": pd.Series(dtype="float64"),
                "air_temperature_c": pd.Series(dtype="float64"),
            }
        )
    observations = pd.concat(frames, ignore_index=True)
    return observations.loc[observations["station_id"].isin(station_ids)].copy()
