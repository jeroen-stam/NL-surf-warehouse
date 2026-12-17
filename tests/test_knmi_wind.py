"""Tests for KNMI uurgegevens parsing and the live-fetch request shape."""

from datetime import date
from unittest.mock import Mock

import pandas as pd
import pytest
import requests

from ingestion.knmi_wind import (
    fetch_knmi_observations,
    parse_uurgegevens,
    read_knmi_fixture,
)

HEADER = "# STN,YYYYMMDD,HH,   DD,   FH,   FX,    T\n"


def test_fixture_is_scaled_to_canonical_units_and_utc() -> None:
    """Real 14 Dec 2026 excerpt: FH/FX/T arrive in 0.1 units."""
    observations = read_knmi_fixture()
    first_330 = observations.loc[observations["station_id"] == "330"].iloc[0]

    assert len(observations) == 48
    assert set(observations["station_id"]) == {"330", "225"}
    # Source row: 330,20261214,1,260,70,100,87
    assert first_330["wind_speed_ms"] == pytest.approx(7.0)
    assert first_330["wind_gust_ms"] == pytest.approx(10.0)
    assert first_330["air_temperature_c"] == pytest.approx(8.7)
    assert first_330["wind_direction_degrees"] == 260
    assert str(observations["timestamp"].dt.tz) == "UTC"


def test_hour_is_interval_end_in_ut_and_hour_24_is_next_midnight() -> None:
    """HH runs 1-24 UT: HH=1 ends at 01:00 UTC, HH=24 is the next day 00:00 UTC."""
    observations = parse_uurgegevens(
        HEADER
        + "  330,20261214,    1,  260,   70,  100,   87\n"
        + "  330,20261214,   24,  250,   60,   90,   80\n"
    )

    assert observations["timestamp"].tolist() == [
        pd.Timestamp("2026-12-14T01:00:00Z"),
        pd.Timestamp("2026-12-15T00:00:00Z"),
    ]


def test_calm_variable_and_blank_fields_become_null() -> None:
    """DD 0 (calm) and 990 (variable) are not directions; blanks are missing."""
    observations = parse_uurgegevens(
        HEADER
        + "  330,20261214,    1,    0,    0,   10,   87\n"
        + "  330,20261214,    2,  990,   10,   20,   86\n"
        + "  225,20261214,    1,  270,   70,  100,     \n"
    )

    assert observations["wind_direction_degrees"].isna().tolist() == [
        True,
        True,
        False,
    ]
    assert observations.loc[0, "wind_speed_ms"] == 0
    assert pd.isna(observations.loc[2, "air_temperature_c"])


def test_parse_rejects_response_without_header() -> None:
    """An HTML error page or changed format fails loudly."""
    with pytest.raises(ValueError, match="column header"):
        parse_uurgegevens("<html>Service unavailable</html>")


def test_parse_rejects_missing_variable() -> None:
    """A response without a configured variable is not silently accepted."""
    with pytest.raises(ValueError, match=r"missing columns: \['T'\]"):
        parse_uurgegevens("# STN,YYYYMMDD,HH,DD,FH,FX\n330,20261214,1,260,70,100\n")


def test_fetch_requests_whole_days_from_previous_day() -> None:
    """The hour window quirk means whole days are requested, starting a day early."""
    response = Mock(status_code=200, text=HEADER + "330,20261214,1,260,70,100,87\n")
    session = Mock(spec=requests.Session)
    session.request.return_value = response

    observations = fetch_knmi_observations(
        date(2026, 12, 14), date(2026, 12, 15), session=session
    )

    payload = session.request.call_args.kwargs["data"]
    assert session.request.call_args.args[0] == "POST"
    assert payload["start"] == "2026121301"
    assert payload["end"] == "2026121524"
    assert payload["vars"] == "DD:FH:FX:T"
    assert payload["stns"] == "330:225"
    assert len(observations) == 1


def test_fetch_rejects_unconfigured_station() -> None:
    """A station the config does not list indicates a request/response mismatch."""
    response = Mock(status_code=200, text=HEADER + "999,20261214,1,260,70,100,87\n")
    session = Mock(spec=requests.Session)
    session.request.return_value = response

    with pytest.raises(ValueError, match="unconfigured stations"):
        fetch_knmi_observations(date(2026, 12, 14), date(2026, 12, 14), session=session)
