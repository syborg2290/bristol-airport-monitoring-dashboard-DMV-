
import pandas as pd

from utils.activity_patterns import (
    calculate_hour_of_day_patterns,
    calculate_day_of_week_patterns,
    calculate_origin_country_patterns,
    calculate_movement_status_patterns,
    generate_activity_insights,
)


def sample_history():
    return pd.DataFrame({
        "icao24": [
            "abc123",
            "def456",
            "abc123",
            "ghi789",
        ],
        "callsign": [
            "BA123",
            "EZY456",
            "BA123",
            "RYR789",
        ],
        "origin_country": [
            "United Kingdom",
            "Germany",
            "United Kingdom",
            "Ireland",
        ],
        "snapshot_time": [
            "2026-11-23T10:00:00Z",  # Monday
            "2026-11-23T10:00:00Z",  # Monday
            "2026-11-24T11:00:00Z",  # Tuesday
            "2026-11-29T11:00:00Z",  # Sunday
        ],
        "movement_status": [
            "Airborne",
            "Ground",
            "Ground",
            "Airborne",
        ],
    })


def test_hour_of_day_patterns():
    result = calculate_hour_of_day_patterns(sample_history())

    assert len(result) == 2

    hour_10 = result[result["hour_of_day"] == 10].iloc[0]

    assert hour_10["observation_count"] == 2
    assert hour_10["unique_aircraft"] == 2
    assert hour_10["average_aircraft_per_snapshot"] == 2


def test_day_of_week_patterns():
    result = calculate_day_of_week_patterns(sample_history())

    monday = result[result["day_of_week"] == "Monday"].iloc[0]

    assert monday["observation_count"] == 2
    assert monday["unique_aircraft"] == 2
    assert monday["days_recorded"] == 1
    assert monday["average_aircraft_per_day"] == 2


def test_weekdays_are_in_calendar_order():
    result = calculate_day_of_week_patterns(sample_history())

    actual = result["day_of_week"].tolist()

    assert actual == ["Monday", "Tuesday", "Sunday"]


def test_origin_country_patterns():
    result = calculate_origin_country_patterns(sample_history())

    uk = result[
        result["origin_country"] == "United Kingdom"
    ].iloc[0]

    assert uk["observation_count"] == 2
    assert uk["unique_aircraft"] == 1


def test_movement_status_patterns():
    result = calculate_movement_status_patterns(sample_history())

    airborne = result[
        result["movement_status"] == "Airborne"
    ].iloc[0]

    assert airborne["observation_count"] == 2
    assert airborne["unique_aircraft"] == 2


def test_activity_insights_are_generated():
    result = generate_activity_insights(sample_history())

    assert len(result) >= 3
    assert any("UTC hour" in insight for insight in result)


def test_empty_history_returns_empty_patterns():
    empty = pd.DataFrame()

    assert calculate_hour_of_day_patterns(empty).empty
    assert calculate_day_of_week_patterns(empty).empty
    assert calculate_origin_country_patterns(empty).empty
    assert calculate_movement_status_patterns(empty).empty


def test_empty_history_returns_explanatory_insight():
    result = generate_activity_insights(pd.DataFrame())

    assert len(result) == 1
    assert "not enough" in result[0].lower()
