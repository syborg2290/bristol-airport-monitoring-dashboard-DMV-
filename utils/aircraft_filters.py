
"""
Aircraft filtering utilities.

Provides filtering by movement status, callsign, ICAO24,
altitude and speed.
"""

import pandas as pd


def prepare_filter_data(aircraft_df: pd.DataFrame) -> pd.DataFrame:
    """Prepare aircraft data for filtering."""

    df = aircraft_df.copy()

    if df.empty:
        return df

    # Ensure searchable text columns exist.
    for column in ["callsign", "icao24"]:
        if column not in df.columns:
            df[column] = ""

        df[column] = df[column].fillna("").astype(str).str.strip()

    # Ensure movement status exists.
    if "movement_status" not in df.columns:
        if "on_ground" in df.columns:
            df["movement_status"] = df["on_ground"].map(
                {True: "Ground", False: "Airborne"}
            ).fillna("Unknown")
        else:
            df["movement_status"] = "Unknown"

    df["movement_status"] = (
        df["movement_status"].fillna("Unknown").astype(str)
    )

    # Ensure numeric filter columns exist.
    for column in ["altitude_ft", "speed_knots"]:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")

    return df


def filter_aircraft(
    aircraft_df: pd.DataFrame,
    movement_status: list,
    search_text: str,
    min_altitude: float,
    max_altitude: float,
    min_speed: float,
    max_speed: float,
) -> pd.DataFrame:
    """Apply the selected filters to aircraft records."""

    df = prepare_filter_data(aircraft_df)

    if df.empty:
        return df

    # Movement status filter.
    if movement_status:
        df = df[
            df["movement_status"].isin(movement_status)
        ]

    # Callsign and ICAO24 search.
    if search_text.strip():

        search_text = search_text.strip().lower()

        matches = (
            df["callsign"].str.lower().str.contains(
                search_text, regex=False
            )
            |
            df["icao24"].str.lower().str.contains(
                search_text, regex=False
            )
        )

        df = df[matches]

    # Altitude filter.
    if "altitude_ft" in df.columns:
        altitude = df["altitude_ft"]

        df = df[
            altitude.isna()
            | altitude.between(min_altitude, max_altitude)
        ]

    # Speed filter.
    if "speed_knots" in df.columns:
        speed = df["speed_knots"]

        df = df[
            speed.isna()
            | speed.between(min_speed, max_speed)
        ]

    return df.copy()
