
"""
OpenSky flight records API client.

Retrieves airport arrival and departure records.
"""

import os
from datetime import date, datetime, time, timedelta, timezone

import requests

from dotenv import load_dotenv

load_dotenv()


API_BASE_URL = "https://opensky-network.org/api"
TOKEN_URL = (
    "https://auth.opensky-network.org/auth/realms/opensky-network/"
    "protocol/openid-connect/token"
)

REQUEST_TIMEOUT = 30


class OpenSkyFlightClient:
    """Client for retrieving OpenSky airport flight records."""

    def __init__(self, session=None):
        self.session = session or requests.Session()

        self.client_id = os.getenv("OPENSKY_CLIENT_ID")
        self.client_secret = os.getenv("OPENSKY_CLIENT_SECRET")

        self.access_token = None
        self.token_expiry = None

    def _get_access_token(self):
        """Retrieve or reuse an OAuth2 access token."""

        if not self.client_id or not self.client_secret:
            return None

        now = datetime.now(timezone.utc)

        if (
            self.access_token
            and self.token_expiry
            and now < self.token_expiry
        ):
            return self.access_token

        response = self.session.post(
            TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded"
            },
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        token_data = response.json()

        self.access_token = token_data["access_token"]

        expires_in = int(token_data.get("expires_in", 300))

        self.token_expiry = (
            now + timedelta(seconds=max(expires_in - 30, 0))
        )

        return self.access_token

    def _get_headers(self):
        """Build request headers."""

        token = self._get_access_token()

        if token:
            return {"Authorization": f"Bearer {token}"}

        # Anonymous access is supported, subject to API limits.
        return {}

    @staticmethod
    def _get_day_interval(selected_date: date):
        """Return the start and end Unix timestamps for one UTC day."""

        if isinstance(selected_date, datetime):
            selected_date = selected_date.date()

        if not isinstance(selected_date, date):
            raise TypeError("selected_date must be a datetime.date")

        today_utc = datetime.now(timezone.utc).date()

        if selected_date >= today_utc:
            raise ValueError(
                "Flight records are requested only for completed UTC dates."
            )

        start_datetime = datetime.combine(
            selected_date,
            time.min,
            tzinfo=timezone.utc,
        )

        end_datetime = start_datetime + timedelta(days=1)

        return (
            int(start_datetime.timestamp()),
            int(end_datetime.timestamp()),
        )

    def fetch_airport_flights(
        self,
        airport: str,
        selected_date: date,
        movement_type: str,
    ):
        """
        Fetch arrival or departure records for one completed UTC day.

        movement_type must be 'arrival' or 'departure'.
        """

        airport = str(airport).strip().upper()
        movement_type = str(movement_type).strip().lower()

        if not airport:
            raise ValueError("Airport ICAO code cannot be empty.")

        if movement_type not in {"arrival", "departure"}:
            raise ValueError(
                "movement_type must be 'arrival' or 'departure'."
            )

        begin, end = self._get_day_interval(selected_date)

        endpoint = f"{API_BASE_URL}/flights/{movement_type}"

        response = self.session.get(
            endpoint,
            params={
                "airport": airport,
                "begin": begin,
                "end": end,
            },
            headers=self._get_headers(),
            timeout=REQUEST_TIMEOUT,
        )

        # OpenSky returns 404 when no flight records are found.
        if response.status_code == 404:
            return []

        response.raise_for_status()

        records = response.json()

        if not isinstance(records, list):
            raise ValueError(
                "Unexpected OpenSky response: expected a list of flight records."
            )

        return records
