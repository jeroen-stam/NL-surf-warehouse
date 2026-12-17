"""Rijkswaterstaat Waterinfo wave observation ingestion."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ingestion.common import normalize_timestamp

LOGGER = logging.getLogger("nl_surf_warehouse")
CONFIG_PATH = Path(__file__).parent / "config" / "stations.yml"
FIXTURE_PATH = (
    Path(__file__).parent.parent / "tests" / "fixtures" / "rws_alpha_observations.csv"
)
REQUIRED_KEYS = (
    "name",
    "locatie_code",
    "compartiment_code",
    "grootheid_code",
    "hoedanigheid_code",
    "expected_unit",
)
RAW_COLUMNS = [
    "station_id",
    "timestamp",
    "quantity_name",
    "measurement_value",
    "unit",
    "quality_code",
]


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    """Load station and quantity configuration from YAML."""
    with path.open(encoding="utf-8") as config_file:
        return yaml.safe_load(config_file)


def _quantities(config_path: Path) -> list[dict[str, str]]:
    quantities = load_config(config_path)["rws"]["quantities"]
    for item in quantities:
        missing = [key for key in REQUIRED_KEYS if not item.get(key)]
        if missing:
            raise ValueError(f"RWS quantity is missing config keys: {missing}")
    return [{key: str(value) for key, value in item.items()} for item in quantities]


def parse_rws_frame(
    frame: pd.DataFrame, config_path: Path = CONFIG_PATH
) -> pd.DataFrame:
    """Map a rws-waterinfo DataFrame onto configured quantities in long form.

    Series are identified by (location, grootheid, hoedanigheid) because one
    grootheid can exist in several frequency bands at the same location.
    Values stay in their source unit; dbt staging converts to canonical units.
    """
    aliases = {
        "station_id": ("Code", "Locatie.Code"),
        "timestamp": ("Tijdstip",),
        "grootheid_code": ("Grootheid.Code",),
        "hoedanigheid_code": ("Hoedanigheid.Code",),
        "measurement_value": ("Meetwaarde.Waarde_Numeriek",),
        "unit": ("Eenheid.Code",),
        "quality_code": ("WaarnemingMetadata.Kwaliteitswaardecode",),
    }
    selected: dict[str, str] = {}
    for normalized, candidates in aliases.items():
        match = next((name for name in candidates if name in frame.columns), None)
        if match is None:
            raise ValueError(f"RWS data is missing a {normalized} column")
        selected[normalized] = match

    result = frame[list(selected.values())].copy()
    result.columns = list(selected)
    for column in ("station_id", "grootheid_code", "unit"):
        result[column] = result[column].astype(str)
    # rws-waterinfo returns NaN where the API omits a hoedanigheid; the
    # catalogue calls that "NVT" (not applicable).
    result["hoedanigheid_code"] = result["hoedanigheid_code"].fillna("NVT").astype(str)

    series = {
        (q["locatie_code"], q["grootheid_code"], q["hoedanigheid_code"]): q
        for q in _quantities(config_path)
    }
    keys = list(
        zip(
            result["station_id"],
            result["grootheid_code"],
            result["hoedanigheid_code"],
            strict=True,
        )
    )
    unknown = sorted(set(keys) - set(series))
    if unknown:
        raise ValueError(f"RWS returned unconfigured series: {unknown}")
    result["quantity_name"] = [series[key]["name"] for key in keys]
    expected_unit = pd.Series([series[key]["expected_unit"] for key in keys])
    if (result["unit"].reset_index(drop=True) != expected_unit).any():
        raise ValueError(
            "RWS returned units that do not match configured expected_unit"
        )

    result["measurement_value"] = pd.to_numeric(
        result["measurement_value"], errors="coerce"
    )
    missing_values = int(result["measurement_value"].isna().sum())
    if missing_values:
        LOGGER.warning("rws_missing_values_dropped", extra={"count": missing_values})
        result = result.loc[result["measurement_value"].notna()].copy()
    result["quality_code"] = pd.to_numeric(
        result["quality_code"], errors="coerce"
    ).astype("Int64")
    result["timestamp"] = result["timestamp"].map(normalize_timestamp)
    return result[RAW_COLUMNS].reset_index(drop=True)


def read_rws_fixture(
    path: Path = FIXTURE_PATH, config_path: Path = CONFIG_PATH
) -> pd.DataFrame:
    """Read and normalize the committed, network-free RWS excerpt."""
    return parse_rws_frame(pd.read_csv(path), config_path)


def build_requests(
    start: date, end: date, config_path: Path = CONFIG_PATH
) -> list[dict[str, str]]:
    """Build rws-waterinfo dict-format requests, padded one day on each side.

    The padding covers the UTC/local-time offset; the raw writer trims rows to
    the exact requested UTC range.
    """
    if end < start:
        raise ValueError("end date must be on or after start date")
    requests: list[dict[str, str]] = []
    for item in _quantities(config_path):
        request = {
            "locatie_code": item["locatie_code"],
            "compartiment_code": item["compartiment_code"],
            "grootheid_code": item["grootheid_code"],
            "start_date": (start - timedelta(days=1)).isoformat(),
            "end_date": (end + timedelta(days=1)).isoformat(),
        }
        if item["hoedanigheid_code"] != "NVT":
            request["hoedanigheid_code"] = item["hoedanigheid_code"]
        requests.append(request)
    return requests


def fetch_rws_observations(
    start: date,
    end: date,
    config_path: Path = CONFIG_PATH,
    get_data: Callable[..., pd.DataFrame | None] | None = None,
) -> pd.DataFrame:
    """Fetch configured RWS series through the rws-waterinfo wrapper."""
    requests = build_requests(start, end, config_path)
    if get_data is None:
        import rws_waterinfo

        get_data = rws_waterinfo.get_data
    LOGGER.info("fetching_rws_observations", extra={"series_count": len(requests)})
    response = get_data(requests, return_df=True)
    if response is None or response.empty:
        LOGGER.warning("rws_no_observations_returned")
        return pd.DataFrame(columns=RAW_COLUMNS)
    if not isinstance(response, pd.DataFrame):
        raise TypeError("rws-waterinfo get_data did not return a pandas DataFrame")
    return parse_rws_frame(response, config_path)
