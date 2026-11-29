
import pandas as pd

from utils.historical_analysis import (
    prepare_historical_data,
    filter_history_by_date_range,
    calculate_hourly_observations,
    calculate_daily_observations,
    calculate_aircraft_activity,
    get_aircraft_timeline,
)


def sample_history():
    return pd.DataFrame({
        "icao24": ["abc123", "abc123", "def456", "abc123"],
        "callsign": ["BA123", "BA123", "EZY456", "BA123"],
        "origin_country": [
            "United Kingdom",
            "United Kingdom",
            "Germany",
            "United Kingdom",
        ],
        "snapshot_time": [
            "2026-11-28T10:00:00Z",
            "2026-11-28T10:30:00Z",
            "2026-11-28T10:30:00Z",
            "2026-11-29T11:00:00Z",
        ],
        "movement_status": [
            "Airborne",
            "Airborne",
            "Ground",
            "Ground",
        ],
        "altitude_ft": [10000, 12000, 0, 0],
        "speed_knots": [250, 270, 0, 0],
    })


def test_empty_history_returns_empty_dataframe():
    result = prepare_historical_data(pd.DataFrame())

    assert result.empty


def test_prepare_history_removes_duplicate_aircraft_snapshots():
    history = sample_history()

    duplicate = pd.concat(
        [history, history.iloc[[0]]],
        ignore_index=True,
    )

    result = prepare_historical_data(duplicate)

    assert not result.duplicated(
        subset=["snapshot_time", "icao24"]
    ).any()


def test_prepare_history_normalises_icao24():
    history = sample_history()
    history.loc[0, "icao24"] = " ABC123 "

    result = prepare_historical_data(history)

    assert result.loc[0, "icao24"] == "abc123"


def test_date_filter_includes_entire_end_date():
    history = sample_history()

    result = filter_history_by_date_range(
        history,
        "2026-11-28",
        "2026-11-28",
    )

    assert len(result) == 3
    assert result["snapshot_time"].dt.date.nunique() == 1


def test_hourly_observations_count_unique_aircraft():
    history = sample_history()

    result = calculate_hourly_observations(history)

    hour_1030 = result[
        result["observation_hour"]
        == pd.Timestamp("2026-11-28T10:00:00Z")
    ]

    assert hour_1030.iloc[0]["observed_aircraft_count"] == 2


def test_daily_observations_count_unique_aircraft():
    history = sample_history()

    result = calculate_daily_observations(history)

    first_day = result[
        result["observation_date"]
        == pd.Timestamp("2026-11-28T00:00:00Z")
    ]

    assert first_day.iloc[0]["observed_aircraft_count"] == 2


def test_aircraft_activity_summary():
    history = sample_history()

    result = calculate_aircraft_activity(history)

    aircraft = result[result["icao24"] == "abc123"].iloc[0]

    assert aircraft["snapshot_count"] == 3
    assert aircraft["callsign"] == "BA123"
    assert aircraft["ground_observations"] == 1
    assert aircraft["airborne_observations"] == 2
    assert aircraft["observed_span_minutes"] == 1500


def test_aircraft_timeline_returns_selected_aircraft():
    history = sample_history()

    result = get_aircraft_timeline(history, "abc123")

    assert len(result) == 3
    assert result["icao24"].nunique() == 1
    assert result["snapshot_time"].is_monotonic_increasing


def test_unknown_aircraft_returns_empty_timeline():
    history = sample_history()

    result = get_aircraft_timeline(history, "unknown")

    assert result.empty
