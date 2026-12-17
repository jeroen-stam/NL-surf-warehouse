"""Tests for RWS series mapping and the rws-waterinfo request shape."""

from datetime import date

import pandas as pd
import pytest

from ingestion.rws_waves import (
    build_requests,
    fetch_rws_observations,
    parse_rws_frame,
    read_rws_fixture,
)

ALPHA = "hollandsekust.zuid.alpha"


def _frame(**overrides: list[object]) -> pd.DataFrame:
    row: dict[str, list[object]] = {
        "Code": [ALPHA],
        "Tijdstip": ["2026-12-14T10:00:00.000+01:00"],
        "Grootheid.Code": ["Hm0"],
        "Hoedanigheid.Code": ["F003-050"],
        "Eenheid.Code": ["cm"],
        "Meetwaarde.Waarde_Numeriek": [150.0],
        "WaarnemingMetadata.Kwaliteitswaardecode": [0],
    }
    row.update(overrides)
    return pd.DataFrame(row)


def test_fixture_maps_series_to_logical_quantities_in_utc() -> None:
    """Real 14 Dec 2026 excerpt from platform Alpha, 10-minute resolution."""
    observations = read_rws_fixture()

    assert observations.groupby("quantity_name").size().to_dict() == {
        "wave_height": 145,
        "wave_period": 145,
        "water_temperature": 145,
    }
    assert str(observations["timestamp"].dt.tz) == "UTC"
    assert observations["timestamp"].min() == pd.Timestamp("2026-12-13T23:00:00Z")
    # Values stay in source units; dbt staging converts cm to m.
    assert set(observations["unit"]) == {"cm", "s", "oC"}


def test_missing_hoedanigheid_is_treated_as_nvt() -> None:
    """rws-waterinfo returns NaN where the catalogue says NVT."""
    observations = parse_rws_frame(
        _frame(
            **{
                "Grootheid.Code": ["T1/3"],
                "Hoedanigheid.Code": [None],
                "Eenheid.Code": ["s"],
                "Meetwaarde.Waarde_Numeriek": [6.4],
            }
        )
    )
    assert observations.loc[0, "quantity_name"] == "wave_period"


def test_unconfigured_frequency_band_is_rejected() -> None:
    """Tm02/Hm0 exist in several bands at Alpha; an unexpected band must not mix in."""
    with pytest.raises(ValueError, match="unconfigured series"):
        parse_rws_frame(_frame(**{"Hoedanigheid.Code": ["F003-100"]}))


def test_unexpected_unit_is_rejected() -> None:
    """A unit change upstream would silently scale wave height by 100."""
    with pytest.raises(ValueError, match="expected_unit"):
        parse_rws_frame(_frame(**{"Eenheid.Code": ["m"]}))


def test_missing_values_are_dropped() -> None:
    """Rows without a numeric value are dropped rather than failing the batch."""
    frame = pd.concat(
        [_frame(), _frame(**{"Meetwaarde.Waarde_Numeriek": [None]})],
        ignore_index=True,
    )
    assert len(parse_rws_frame(frame)) == 1


def test_requests_use_dict_format_with_band_and_padding() -> None:
    """Dict requests carry hoedanigheid only where it disambiguates."""
    requests = build_requests(date(2026, 12, 14), date(2026, 12, 15))
    by_grootheid = {request["grootheid_code"]: request for request in requests}

    assert by_grootheid["Hm0"]["hoedanigheid_code"] == "F003-050"
    assert "hoedanigheid_code" not in by_grootheid["T1/3"]
    assert by_grootheid["Hm0"]["start_date"] == "2026-12-13"
    assert by_grootheid["Hm0"]["end_date"] == "2026-12-16"
    assert {request["locatie_code"] for request in requests} == {ALPHA}


def test_fetch_passes_requests_to_injected_client() -> None:
    """The wrapper is injectable so tests never touch the network."""
    captured: list[list[dict[str, str]]] = []

    def fake_get_data(params: list[dict[str, str]], return_df: bool) -> pd.DataFrame:
        assert return_df is True
        captured.append(params)
        return _frame()

    observations = fetch_rws_observations(
        date(2026, 12, 14), date(2026, 12, 14), get_data=fake_get_data
    )
    assert len(captured[0]) == 3
    assert observations.loc[0, "measurement_value"] == 150.0


def test_fetch_handles_empty_response() -> None:
    """No data for the range yields an empty frame with the raw schema."""
    observations = fetch_rws_observations(
        date(2026, 12, 14), date(2026, 12, 14), get_data=lambda *_, **__: None
    )
    assert observations.empty
    assert "quality_code" in observations.columns
