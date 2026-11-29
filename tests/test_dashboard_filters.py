
import pandas as pd

from utils.dashboard_filters import (
    get_filter_options,
    filter_aircraft_data,
    get_aircraft_details,
)


def sample_aircraft():
    return pd.DataFrame({
        "icao24": [
            "abc123",
            "def456",
            "ghi789",
            "jkl012",
        ],
        "callsign": [
            "BA123",
            "EZY456",
            "RYR789",
            "BA456",
        ],
        "origin_country": [
            "United Kingdom",
            "Germany",
            "Ireland",
            "United Kingdom",
        ],
        "movement_status": [
            "Airborne",
            "Ground",
            "Airborne",
            "Unknown",
        ],
        "altitude_ft": [
            12000,
            0,
            25000,
            None,
        ],
        "speed_knots": [
            250,
            0,
            300,
            None,
        ],
    })


def test_search_by_callsign():
    result = filter_aircraft_data(
        sample_aircraft(),
        search_query="BA123",
    )

    assert len(result) == 1
    assert result.iloc[0]["icao24"] == "abc123"


def test_search_by_icao24():
    result = filter_aircraft_data(
        sample_aircraft(),
        search_query="ghi789",
    )

    assert len(result) == 1
    assert result.iloc[0]["callsign"] == "RYR789"


def test_search_is_case_insensitive():
    result = filter_aircraft_data(
        sample_aircraft(),
        search_query="ba123",
    )

    assert len(result) == 1


def test_filter_by_movement_status():
    result = filter_aircraft_data(
        sample_aircraft(),
        movement_statuses=["Ground"],
    )

    assert len(result) == 1
    assert result.iloc[0]["icao24"] == "def456"


def test_filter_by_origin_country():
    result = filter_aircraft_data(
        sample_aircraft(),
        origin_countries=["Germany"],
    )

    assert len(result) == 1
    assert result.iloc[0]["icao24"] == "def456"


def test_filter_by_altitude_range():
    result = filter_aircraft_data(
        sample_aircraft(),
        altitude_range=(10000, 20000),
    )

    assert len(result) == 1
    assert result.iloc[0]["icao24"] == "abc123"


def test_filter_by_speed_range():
    result = filter_aircraft_data(
        sample_aircraft(),
        speed_range=(200, 275),
    )

    assert len(result) == 1
    assert result.iloc[0]["icao24"] == "abc123"


def test_multiple_filters_work_together():
    result = filter_aircraft_data(
        sample_aircraft(),
        movement_statuses=["Airborne"],
        origin_countries=["United Kingdom"],
        altitude_range=(10000, 20000),
    )

    assert len(result) == 1
    assert result.iloc[0]["icao24"] == "abc123"


def test_no_matching_aircraft_returns_empty_dataframe():
    result = filter_aircraft_data(
        sample_aircraft(),
        search_query="NOTFOUND",
    )

    assert result.empty


def test_filter_options():
    result = get_filter_options(sample_aircraft())

    assert "Airborne" in result["movement_statuses"]
    assert "Ground" in result["movement_statuses"]
    assert "United Kingdom" in result["origin_countries"]


def test_get_aircraft_details():
    result = get_aircraft_details(
        sample_aircraft(),
        "ABC123",
    )

    assert result is not None
    assert result["callsign"] == "BA123"


def test_unknown_aircraft_details_return_none():
    result = get_aircraft_details(
        sample_aircraft(),
        "unknown",
    )

    assert result is None


def test_empty_dataframe():
    result = filter_aircraft_data(
        pd.DataFrame(),
        search_query="BA123",
    )

    assert result.empty
