"""Tests for RWS source normalization and configuration."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from ingestion.rws_waves import (
    fetch_rws_observations,
    parse_rws_frame,
    read_rws_fixture,
)


def test_fixture_is_long_form_and_utc() -> None:
    """Fixture records retain quantities and normalize timestamps to UTC."""
    observations = read_rws_fixture()

    assert observations["quantity_name"].tolist()[:3] == [
        "wave_height",
        "wave_period",
        "water_level",
    ]
    assert str(observations["timestamp"].dt.tz) == "UTC"
    assert observations.loc[0, "timestamp"].hour == 9


def test_parse_rejects_missing_measurement_column() -> None:
    """Malformed source exports fail with a visible schema error."""
    with pytest.raises(ValueError, match="missing a measurement_value column"):
        parse_rws_frame(
            pd.DataFrame(
                {
                    "timestamp": ["2024-01-01"],
                    "station_id": ["fixture"],
                    "quantity_name": ["wave_height"],
                    "unit": ["m"],
                }
            )
        )


def test_fetch_uses_seven_field_requests_and_injected_client(tmp_path: Path) -> None:
    """Configured request lists follow the wrapper's documented argument shape."""
    config_path = tmp_path / "stations.yml"
    config_path.write_text(
        """rws:
  quantities:
    - compartiment_code: OW
      eenheid_code: M
      meetapparaat_code: SENSOR
      grootheid_code: HM0
      locatie_code: coast.site
      name: wave_height
      expected_unit: m
""",
        encoding="utf-8",
    )
    captured: list[list[list[str]]] = []

    def fake_get_data(requests: list[list[str]], return_df: bool) -> pd.DataFrame:
        assert return_df is True
        captured.append(requests)
        return pd.DataFrame(
            {
                "Tijdstip": ["2024-01-01T10:00:00+01:00"],
                "Locatie.Code": ["coast.site"],
                "Grootheid.Code": ["HM0"],
                "Meetwaarde.Waarde_Numeriek": [1.1],
                "Eenheid.Code": ["m"],
            }
        )

    fetch_rws_observations(
        date(2024, 1, 1), date(2024, 1, 2), config_path, fake_get_data
    )
    assert captured == [
        [["OW", "M", "SENSOR", "HM0", "coast.site", "2024-01-01", "2024-01-02"]]
    ]
