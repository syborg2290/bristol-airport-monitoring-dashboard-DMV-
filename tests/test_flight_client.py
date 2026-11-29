
from datetime import date, datetime, timezone

import pytest

from services.flight_client import OpenSkyFlightClient


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self.payload = payload or []

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400 and self.status_code != 404:
            raise RuntimeError("HTTP request failed")


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.last_request = None

    def get(self, url, **kwargs):
        self.last_request = {
            "url": url,
            **kwargs,
        }
        return self.response


def test_day_interval_is_one_utc_day():
    begin, end = OpenSkyFlightClient._get_day_interval(
        date(2026, 1, 15)
    )

    assert end - begin == 86400


def test_future_date_is_rejected():
    future_date = datetime.now(timezone.utc).date().replace(
        year=datetime.now(timezone.utc).year + 1
    )

    with pytest.raises(ValueError):
        OpenSkyFlightClient._get_day_interval(future_date)


def test_invalid_movement_type_is_rejected():
    client = OpenSkyFlightClient(
        session=FakeSession(FakeResponse())
    )

    with pytest.raises(ValueError):
        client.fetch_airport_flights(
            "EGGD",
            date(2026, 1, 15),
            "unknown",
        )


def test_arrival_request_uses_correct_endpoint_and_parameters(
    monkeypatch,
):
    monkeypatch.delenv("OPENSKY_CLIENT_ID", raising=False)
    monkeypatch.delenv("OPENSKY_CLIENT_SECRET", raising=False)

    session = FakeSession(
        FakeResponse(
            payload=[{"icao24": "abc123"}]
        )
    )

    client = OpenSkyFlightClient(session=session)

    result = client.fetch_airport_flights(
        "EGGD",
        date(2026, 1, 15),
        "arrival",
    )

    assert len(result) == 1
    assert session.last_request["url"].endswith(
        "/flights/arrival"
    )
    assert session.last_request["params"]["airport"] == "EGGD"
    assert (
        session.last_request["params"]["end"]
        - session.last_request["params"]["begin"]
        == 86400
    )


def test_no_flights_returns_empty_list(monkeypatch):
    monkeypatch.delenv("OPENSKY_CLIENT_ID", raising=False)
    monkeypatch.delenv("OPENSKY_CLIENT_SECRET", raising=False)

    client = OpenSkyFlightClient(
        session=FakeSession(
            FakeResponse(status_code=404)
        )
    )

    result = client.fetch_airport_flights(
        "EGGD",
        date(2026, 1, 15),
        "departure",
    )

    assert result == []
