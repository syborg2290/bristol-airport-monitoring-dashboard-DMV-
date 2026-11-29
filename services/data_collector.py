
"""
Aircraft data collection and transformation
from OpenSky API responses into Pandas DataFrames.
"""

import pandas as pd

from config.settings import (
    LATITUDE_MIN,
    LATITUDE_MAX,
    LONGITUDE_MIN,
    LONGITUDE_MAX,
    OPENSKY_EXTENDED,
)

from services.opensky_client import OpenSkyClient


STATE_VECTOR_COLUMNS = [
    "icao24",
    "callsign",
    "origin_country",
    "time_position",
    "last_contact",
    "longitude",
    "latitude",
    "baro_altitude",
    "on_ground",
    "velocity",
    "true_track",
    "vertical_rate",
    "sensors",
    "geo_altitude",
    "squawk",
    "spi",
    "position_source",
    "category",
]


class AircraftDataCollector:
    """Collect and structure OpenSky aircraft observations."""

    def __init__(self, client=None):

        self.client = client or OpenSkyClient()

    def fetch_aircraft_data(self):
        """Fetch aircraft observations around Bristol Airport."""

        response = self.client.get_aircraft_states(
            lamin=LATITUDE_MIN,
            lomin=LONGITUDE_MIN,
            lamax=LATITUDE_MAX,
            lomax=LONGITUDE_MAX,
            extended=OPENSKY_EXTENDED,
        )

        states = response.get("states") or []

        if not states:
            return pd.DataFrame(
                columns=STATE_VECTOR_COLUMNS
            ), response.get("time")

        df = pd.DataFrame(
            states,
            columns=STATE_VECTOR_COLUMNS[:len(states[0])],
        )

        return df, response.get("time")

    def close(self):
        self.client.close()
