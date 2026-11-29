
import pandas as pd

from utils.event_monitoring import detect_abnormal_observations


def test_empty_dataset_returns_empty_result():
    result = detect_abnormal_observations(pd.DataFrame())

    assert result.empty
    assert "observation_type" in result.columns


def test_detects_transponder_code():
    aircraft = pd.DataFrame({
        "icao24": ["abc123"],
        "callsign": ["TEST123"],
        "squawk": ["7700"],
    })

    result = detect_abnormal_observations(aircraft)

    assert len(result) == 1
    assert result.iloc[0]["observation_type"] == (
        "Reported transponder code 7700"
    )


def test_detects_spi_indicator():
    aircraft = pd.DataFrame({
        "icao24": ["abc123"],
        "callsign": ["TEST123"],
        "spi": [True],
    })

    result = detect_abnormal_observations(aircraft)

    assert len(result) == 1
    assert result.iloc[0]["observation_type"] == (
        "Special-purpose indicator reported"
    )


def test_detects_vertical_rate_threshold():
    aircraft = pd.DataFrame({
        "icao24": ["abc123"],
        "callsign": ["TEST123"],
        "vertical_rate_fpm": [6500],
    })

    result = detect_abnormal_observations(aircraft)

    assert len(result) == 1
    assert result.iloc[0]["observation_type"] == (
        "Vertical-rate threshold exceeded"
    )


def test_does_not_flag_normal_vertical_rate():
    aircraft = pd.DataFrame({
        "icao24": ["abc123"],
        "callsign": ["TEST123"],
        "vertical_rate_fpm": [1200],
    })

    result = detect_abnormal_observations(aircraft)

    assert result.empty
