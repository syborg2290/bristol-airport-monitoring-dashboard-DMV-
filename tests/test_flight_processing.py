
import pandas as pd
import pytest

from processing.flight_processing import (
    process_flight_records,
    FLIGHT_COLUMNS,
)


def sample_flight():
    return {
        "icao24": "ABC123",
        "callsign": "BA123",
        "firstSeen": 1795860000,
        "lastSeen": 1795863600,
        "estDepartureAirport": "EGLL",
        "estArrivalAirport": "EGGD",
        "departureAirportCandidatesCount": 1,
        "arrivalAirportCandidatesCount": 1,
    }


def test_process_arrival_record():
    result = process_flight_records(
        [sample_flight()],
        "EGGD",
        "arrival",
    )

    assert len(result) == 1
    assert result.loc[0, "icao24"] == "abc123"
    assert result.loc[0, "airport_icao"] == "EGGD"
    assert result.loc[0, "movement_type"] == "arrival"
    assert result.loc[0, "estimated_departure_airport"] == "EGLL"
    assert result.loc[0, "estimated_arrival_airport"] == "EGGD"


def test_process_departure_record():
    result = process_flight_records(
        [sample_flight()],
        "EGGD",
        "departure",
    )

    assert result.loc[0, "movement_type"] == "departure"
    assert result.loc[0, "airport_icao"] == "EGGD"


def test_estimated_elapsed_time():
    result = process_flight_records(
        [sample_flight()],
        "EGGD",
        "arrival",
    )

    assert result.loc[0, "estimated_elapsed_minutes"] == 60


def test_empty_records_return_expected_columns():
    result = process_flight_records(
        [],
        "EGGD",
        "arrival",
    )

    assert result.empty
    assert list(result.columns) == FLIGHT_COLUMNS


def test_invalid_movement_type_raises_error():
    with pytest.raises(ValueError):
        process_flight_records(
            [sample_flight()],
            "EGGD",
            "unknown",
        )


def test_invalid_timestamps_are_removed():
    record = sample_flight()
    record["firstSeen"] = None

    result = process_flight_records(
        [record],
        "EGGD",
        "arrival",
    )

    assert result.empty
