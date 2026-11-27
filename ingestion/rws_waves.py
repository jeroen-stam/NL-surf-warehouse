"""Rijkswaterstaat Waterinfo wave observation ingestion."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ingestion.common import normalize_timestamp

LOGGER = logging.getLogger("nl_surf_warehouse")
CONFIG_PATH = Path(__file__).parent / "config" / "stations.yml"
FIXTURE_PATH = (
    Path(__file__).parent.parent / "tests" / "fixtures" / "rws_observations.csv"
)


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    """Load station and quantity configuration from YAML."""
    with path.open(encoding="utf-8") as config_file:
        return yaml.safe_load(config_file)


def parse_rws_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize documented Waterinfo observation columns into long form."""
    aliases = {
        "timestamp": ("timestamp", "Tijdstip", "Tijdstip meting"),
        "station_id": ("station_id", "Locatie.Code", "Locatie.Code (oud)"),
        "quantity_name": ("quantity_name", "Grootheid.Code", "Parameter.Code"),
        "measurement_value": (
            "measurement_value",
            "value",
            "Meetwaarde.Waarde_Numeriek",
            "Meetwaarde",
        ),
        "unit": ("unit", "Eenheid.Code"),
    }
    selected: dict[str, str] = {}
    for normalized, candidates in aliases.items():
        match = next((name for name in candidates if name in frame.columns), None)
        if match is None:
            raise ValueError(f"RWS data is missing a {normalized} column")
        selected[normalized] = match

    result = frame[[selected[name] for name in aliases]].copy()
    result.columns = list(aliases)
    result["timestamp"] = result["timestamp"].map(normalize_timestamp)
    result["station_id"] = result["station_id"].astype(str)
    result["quantity_name"] = result["quantity_name"].astype(str)
    result["measurement_value"] = pd.to_numeric(
        result["measurement_value"], errors="coerce"
    )
    result["unit"] = result["unit"].fillna("").astype(str)
    if result["measurement_value"].isna().any():
        raise ValueError("RWS data contains non-numeric observation values")
    return result


def read_rws_fixture(path: Path = FIXTURE_PATH) -> pd.DataFrame:
    """Read and normalize the committed, network-free RWS example."""
    return parse_rws_frame(pd.read_csv(path))


def fetch_rws_observations(
    start: date,
    end: date,
    config_path: Path = CONFIG_PATH,
    get_data: Callable[..., pd.DataFrame] | None = None,
) -> pd.DataFrame:
    """Fetch configured RWS quantities using the official rws-waterinfo wrapper."""
    if end < start:
        raise ValueError("end date must be on or after start date")
    quantities = load_config(config_path)["rws"]["quantities"]
    requests: list[list[str]] = []
    for item in quantities:
        codes = [
            str(item["compartiment_code"]),
            str(item["eenheid_code"]),
            str(item["meetapparaat_code"]),
            str(item["grootheid_code"]),
            str(item["locatie_code"]),
        ]
        if any(
            value == "TODO_VERIFY"
            for value in [*codes, str(item["expected_unit"])]
        ):
            raise ValueError("Verify all RWS series codes and units in stations.yml")
        requests.append([*codes, start.isoformat(), end.isoformat()])

    if get_data is None:
        import rws_waterinfo

        get_data = rws_waterinfo.get_data
    LOGGER.info("fetching_rws_observations", extra={"series_count": len(requests)})
    response = get_data(requests, return_df=True)
    if not isinstance(response, pd.DataFrame):
        raise TypeError("rws-waterinfo get_data did not return a pandas DataFrame")
    observations = parse_rws_frame(response)
    quantity_names = {
        str(item["grootheid_code"]): item["name"] for item in quantities
    }
    unknown_quantities = set(observations["quantity_name"]) - set(quantity_names)
    if unknown_quantities:
        raise ValueError(
            f"RWS returned unconfigured quantity codes: {sorted(unknown_quantities)}"
        )
    observations["quantity_name"] = observations["quantity_name"].map(quantity_names)
    expected_units = {
        item["name"]: str(item["expected_unit"]) for item in quantities
    }
    unexpected_units = observations.loc[
        observations.apply(
            lambda row: row["unit"] != expected_units[row["quantity_name"]], axis=1
        )
    ]
    if not unexpected_units.empty:
        raise ValueError(
            "RWS returned units that do not match configured expected_unit"
        )
    expected_locations = {str(item["locatie_code"]) for item in quantities}
    unexpected_locations = set(observations["station_id"]) - expected_locations
    if unexpected_locations:
        raise ValueError(
            f"RWS returned unconfigured locations: {sorted(unexpected_locations)}"
        )
    return observations
