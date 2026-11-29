
"""
Interactive dashboard filtering functions.
"""

import pandas as pd


def get_filter_options(
    aircraft_df: pd.DataFrame,
) -> dict:
    """Return available filter options from the aircraft dataset."""

    if aircraft_df is None or aircraft_df.empty:
        return {
            "movement_statuses": [],
            "origin_countries": [],
        }

    if "movement_status" in aircraft_df.columns:
        movement_statuses = sorted(
            aircraft_df["movement_status"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )
    else:
        movement_statuses = []

    if "origin_country" in aircraft_df.columns:
        origin_countries = sorted(
            aircraft_df["origin_country"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )
    else:
        origin_countries = []

    return {
        "movement_statuses": movement_statuses,
        "origin_countries": origin_countries,
    }


def filter_aircraft_data(
    aircraft_df: pd.DataFrame,
    search_query: str = "",
    movement_statuses: list | None = None,
    origin_countries: list | None = None,
    altitude_range: tuple | None = None,
    speed_range: tuple | None = None,
) -> pd.DataFrame:
    """
    Filter aircraft observations using the selected criteria.

    Search checks both ICAO24 and callsign.
    Numeric ranges are inclusive.
    """

    if aircraft_df is None or aircraft_df.empty:
        return pd.DataFrame() if aircraft_df is None else aircraft_df.copy()

    df = aircraft_df.copy()

    # --------------------------------------------------------
    # Search by ICAO24 or callsign
    # --------------------------------------------------------

    search_query = str(search_query or "").strip().lower()

    if search_query:
        search_columns = [
            column
            for column in ["icao24", "callsign"]
            if column in df.columns
        ]

        if search_columns:
            search_mask = pd.Series(
                False,
                index=df.index,
            )

            for column in search_columns:
                search_mask |= (
                    df[column]
                    .fillna("")
                    .astype(str)
                    .str.lower()
                    .str.contains(search_query, regex=False)
                )

            df = df[search_mask]

    # --------------------------------------------------------
    # Movement status
    # --------------------------------------------------------

    if movement_statuses and "movement_status" in df.columns:
        df = df[
            df["movement_status"]
            .astype(str)
            .isin(movement_statuses)
        ]

    # --------------------------------------------------------
    # Origin country
    # --------------------------------------------------------

    if origin_countries and "origin_country" in df.columns:
        df = df[
            df["origin_country"]
            .astype(str)
            .isin(origin_countries)
        ]

    # --------------------------------------------------------
    # Altitude range
    # --------------------------------------------------------

    if altitude_range is not None and "altitude_ft" in df.columns:
        minimum_altitude, maximum_altitude = altitude_range

        altitude = pd.to_numeric(
            df["altitude_ft"],
            errors="coerce",
        )

        df = df[
            altitude.between(
                minimum_altitude,
                maximum_altitude,
                inclusive="both",
            )
        ]

    # --------------------------------------------------------
    # Speed range
    # --------------------------------------------------------

    if speed_range is not None and "speed_knots" in df.columns:
        minimum_speed, maximum_speed = speed_range

        speed = pd.to_numeric(
            df["speed_knots"],
            errors="coerce",
        )

        df = df[
            speed.between(
                minimum_speed,
                maximum_speed,
                inclusive="both",
            )
        ]

    return df.reset_index(drop=True)


def get_aircraft_details(
    aircraft_df: pd.DataFrame,
    icao24: str,
) -> pd.Series | None:
    """Return the first matching aircraft record."""

    if aircraft_df is None or aircraft_df.empty:
        return None

    if "icao24" not in aircraft_df.columns:
        return None

    selected = aircraft_df[
        aircraft_df["icao24"]
        .astype(str)
        .str.lower()
        == str(icao24).strip().lower()
    ]

    if selected.empty:
        return None

    return selected.iloc[0]
