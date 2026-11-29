
"""
Aircraft analytical feature engineering.
"""

import pandas as pd


METRES_TO_FEET = 3.28084
METRES_PER_SECOND_TO_KNOTS = 1.943844
METRES_PER_SECOND_TO_FEET_PER_MINUTE = 196.8504


def process_aircraft_data(df):
    """Create additional analytical fields."""

    if df.empty:
        return df.copy()

    processed = df.copy()

    # Aircraft speed in knots.
    processed["velocity_knots"] = (
        processed["velocity"]
        * METRES_PER_SECOND_TO_KNOTS
    )

    # Altitude in feet.
    processed["altitude_feet"] = (
        processed["baro_altitude"]
        * METRES_TO_FEET
    )

    processed["geo_altitude_feet"] = (
        processed["geo_altitude"]
        * METRES_TO_FEET
    )

    # Vertical rate in feet per minute.
    processed["vertical_rate_fpm"] = (
        processed["vertical_rate"]
        * METRES_PER_SECOND_TO_FEET_PER_MINUTE
    )

    # Convert timestamps to UTC.
    for column in ["time_position", "last_contact"]:

        processed[f"{column}_datetime"] = pd.to_datetime(
            processed[column],
            unit="s",
            utc=True,
            errors="coerce",
        )

    # Human-readable movement status.
    processed["movement_status"] = (
        processed["on_ground"]
        .map({
            True: "Ground",
            False: "Airborne",
        })
        .fillna("Unknown")
    )

    return processed
