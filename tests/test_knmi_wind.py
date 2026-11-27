"""Tests for KNMI CSV normalization and safe live-ingestion guards."""

from datetime import date
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
import pytest
import requests

from ingestion.knmi_wind import (
    fetch_knmi_observations,
    parse_knmi_frame,
    read_knmi_fixture,
)


def test_fixture_parses_numeric_wind_fields_and_utc() -> None:
    """KNMI fixture rows expose the required numeric fields in UTC."""
    observations = read_knmi_fixture()

    assert len(observations) == 3
    assert observations.loc[0, "wind_speed_ms"] == 5.0
    assert str(observations["timestamp"].dt.tz) == "UTC"


def test_parse_rejects_unmapped_columns(tmp_path: Path) -> None:
    """Unexpected file schemas are not silently interpreted as valid data."""
    config = tmp_path / "stations.yml"
    config.write_text(
        """knmi:
  csv_columns:
    station_id: station
    timestamp: time
    wind_speed_ms: speed
    wind_direction_degrees: direction
    wind_gust_ms: gust
    air_temperature_c: temperature
""",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="missing configured columns"):
        parse_knmi_frame(pd.DataFrame({"station": ["x"]}), config)


def test_live_fetch_requires_verified_dataset_even_with_key() -> None:
    """Live requests cannot proceed with fabricated or unresolved dataset IDs."""
    with pytest.raises(ValueError, match="Verify KNMI dataset"):
        fetch_knmi_observations(
            date(2024, 1, 1), date(2024, 1, 1), api_key="fixture-key"
        )


def test_live_fetch_uses_mocked_open_data_api(tmp_path: Path) -> None:
    """Verified API configuration downloads matching files without network access."""
    config = tmp_path / "stations.yml"
    config.write_text(
        """knmi:
  open_data:
    base_url: https://api.dataplatform.knmi.nl/open-data/v1
    dataset_name: verified-dataset
    version: 1.0
    file_format: csv
    filename_date_regex: '[0-9]{8}'
    filename_date_format: '%Y%m%d'
  csv_columns:
    station_id: STATION
    timestamp: TIME
    wind_speed_ms: SPEED
    wind_direction_degrees: DIRECTION
    wind_gust_ms: GUST
    air_temperature_c: TEMPERATURE
  csv_units:
    wind_speed_ms: m/s
    wind_direction_degrees: degrees
    wind_gust_ms: m/s
    air_temperature_c: degC
  stations:
    - station_id: 123
      name: fixture
""",
        encoding="utf-8",
    )
    list_response = Mock(
        status_code=200,
        json=Mock(
            return_value={
                "files": [{"filename": "observations_20240101.csv"}],
                "nextPageToken": "next-page",
            }
        ),
    )
    next_page_response = Mock(
        status_code=200,
        json=Mock(return_value={"files": [], "nextPageToken": None}),
    )
    url_response = Mock(
        status_code=200,
        json=Mock(
            return_value={"temporaryDownloadUrl": "https://download.example/file"}
        ),
    )
    csv_response = Mock(
        status_code=200,
        content=(
            b"STATION,TIME,SPEED,DIRECTION,GUST,TEMPERATURE\n"
            b"123,2024-01-01T10:00:00Z,5,270,7,8\n"
        ),
    )
    session = Mock(spec=requests.Session)
    session.request.side_effect = [
        list_response,
        next_page_response,
        url_response,
        csv_response,
    ]

    observations = fetch_knmi_observations(
        date(2024, 1, 1),
        date(2024, 1, 1),
        config_path=config,
        api_key="test-key",
        session=session,
    )

    assert len(observations) == 1
    assert observations.loc[0, "station_id"] == "123"
    assert session.request.call_count == 4
    assert session.request.call_args_list[1].kwargs["params"]["nextPageToken"] == (
        "next-page"
    )
    assert (
        session.request.call_args_list[0].kwargs["headers"]["Authorization"]
        == "test-key"
    )
