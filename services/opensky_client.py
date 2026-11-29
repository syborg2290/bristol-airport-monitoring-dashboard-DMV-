
"""
OpenSky Network API Client.

Handles authentication and aircraft state retrieval.
"""

from datetime import datetime, timedelta, timezone

import requests

from config.settings import (
    OPENSKY_BASE_URL,
    OPENSKY_TOKEN_URL,
    OPENSKY_CLIENT_ID,
    OPENSKY_CLIENT_SECRET,
    OPENSKY_TIMEOUT,
)


class OpenSkyAPIError(Exception):
    """Raised when an OpenSky API request fails."""


class OpenSkyClient:
    """Client for interacting with the OpenSky REST API."""

    def __init__(self):

        self.session = requests.Session()

        self.access_token = None
        self.token_expiry = None

    # ======================================
    # Authentication
    # ======================================

    @property
    def authenticated(self):
        return bool(
            OPENSKY_CLIENT_ID and OPENSKY_CLIENT_SECRET
        )

    def _get_access_token(self):
        """Obtain or refresh an OAuth2 access token."""

        now = datetime.now(timezone.utc)

        if (
            self.access_token
            and self.token_expiry
            and now < self.token_expiry
        ):
            return self.access_token

        if not self.authenticated:
            return None

        try:
            response = self.session.post(
                OPENSKY_TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": OPENSKY_CLIENT_ID,
                    "client_secret": OPENSKY_CLIENT_SECRET,
                },
                timeout=OPENSKY_TIMEOUT,
            )

            response.raise_for_status()

            token_data = response.json()

            self.access_token = token_data["access_token"]

            expires_in = int(
                token_data.get("expires_in", 1800)
            )

            # Refresh 60 seconds before token expiry.
            self.token_expiry = now + timedelta(
                seconds=max(expires_in - 60, 1)
            )

            return self.access_token

        except requests.RequestException as exc:
            raise OpenSkyAPIError(
                f"OpenSky authentication failed: {exc}"
            ) from exc

        except (KeyError, ValueError) as exc:
            raise OpenSkyAPIError(
                "Invalid authentication response."
            ) from exc

    # ======================================
    # Request Headers
    # ======================================

    def _get_headers(self):

        token = self._get_access_token()

        if token:
            return {
                "Authorization": f"Bearer {token}"
            }

        return {}

    # ======================================
    # Aircraft State Retrieval
    # ======================================

    def get_aircraft_states(
        self,
        lamin,
        lomin,
        lamax,
        lomax,
        extended=1,
    ):
        """
        Retrieve aircraft state vectors within a
        geographical bounding box.
        """

        endpoint = f"{OPENSKY_BASE_URL}/states/all"

        params = {
            "lamin": lamin,
            "lomin": lomin,
            "lamax": lamax,
            "lomax": lomax,
            "extended": extended,
        }

        try:

            response = self.session.get(
                endpoint,
                params=params,
                headers=self._get_headers(),
                timeout=OPENSKY_TIMEOUT,
            )

            # Refresh token and retry once if expired.
            if response.status_code == 401 and self.authenticated:

                self.access_token = None
                self.token_expiry = None

                response = self.session.get(
                    endpoint,
                    params=params,
                    headers=self._get_headers(),
                    timeout=OPENSKY_TIMEOUT,
                )

            response.raise_for_status()

            print("\n========== OPENSKY API DEBUG ==========")

            print(f"HTTP Status: {response.status_code}")
            print(f"Request URL: {response.url}")

            print(
                "Remaining API Credits:",
                response.headers.get("X-Rate-Limit-Remaining", "Not provided")
            )

            print(f"Response Timestamp: {response.json().get('time')}")

            print("=======================================\n")

            data = response.json()

            if not isinstance(data, dict):
                raise OpenSkyAPIError(
                    "Unexpected API response format."
                )

            return data

        except requests.HTTPError as exc:

            status = (
                exc.response.status_code
                if exc.response is not None
                else "unknown"
            )

            raise OpenSkyAPIError(
                f"OpenSky HTTP error: {status}"
            ) from exc

        except requests.RequestException as exc:

            raise OpenSkyAPIError(
                f"Unable to retrieve aircraft data: {exc}"
            ) from exc

    def close(self):
        """Close the HTTP session."""

        self.session.close()
