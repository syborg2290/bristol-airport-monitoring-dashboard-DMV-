
"""
Aircraft observation monitoring.

Identifies selected transponder codes, SPI flags,
unusual vertical rates, and potentially stale observations.

This is an academic data-monitoring feature, not an
emergency detection or operational decision system.
"""

import pandas as pd


VERTICAL_RATE_REVIEW_THRESHOLD_FPM = 6000
STALE_OBSERVATION_THRESHOLD_SECONDS = 120

EVENT_COLUMNS = [
    "icao24",
    "callsign",
    "observation_type",
    "observed_value",
    "detected_at_utc",
    "review_status",
]


def _get_contact_timestamps(
    aircraft_df: pd.DataFrame,
) -> pd.Series:
    """Convert available last-contact values into UTC timestamps."""

    # Prefer a processed datetime column if one exists.
    for column in ("last_contact_utc", "last_contact_datetime"):
        if column in aircraft_df.columns:
            return pd.to_datetime(
                aircraft_df[column],
                errors="coerce",
                utc=True,
            )

    if "last_contact" not in aircraft_df.columns:
        return pd.Series(
            pd.NaT,
            index=aircraft_df.index,
            dtype="datetime64[ns, UTC]",
        )

    raw = aircraft_df["last_contact"]

    numeric_values = pd.to_numeric(raw, errors="coerce")

    timestamps = pd.Series(
        pd.NaT,
        index=aircraft_df.index,
        dtype="datetime64[ns, UTC]",
    )

    numeric_mask = numeric_values.notna()

    # OpenSky last_contact is normally a Unix timestamp.
    timestamps.loc[numeric_mask] = pd.to_datetime(
        numeric_values.loc[numeric_mask],
        unit="s",
        errors="coerce",
        utc=True,
    )

    # Also support already formatted datetime strings.
    text_mask = ~numeric_mask & raw.notna()

    timestamps.loc[text_mask] = pd.to_datetime(
        raw.loc[text_mask],
        errors="coerce",
        utc=True,
    )

    return timestamps


def detect_abnormal_observations(
    aircraft_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Identify aircraft observations that may require review.

    Multiple observation types may be reported for one aircraft.
    No observation is treated as a confirmed emergency.
    """

    if aircraft_df.empty:
        return pd.DataFrame(columns=EVENT_COLUMNS)

    df = aircraft_df.copy()

    for column in ("icao24", "callsign"):
        if column not in df.columns:
            df[column] = "Unknown"

    events = []

    detected_at = pd.Timestamp.now(tz="UTC")

    def add_observation(
        row,
        observation_type,
        observed_value,
    ):
        events.append({
            "icao24": row["icao24"],
            "callsign": row["callsign"],
            "observation_type": observation_type,
            "observed_value": observed_value,
            "detected_at_utc": detected_at,
            "review_status": "Review required",
        })

    # --------------------------------------
    # 1. Recognised transponder codes
    # --------------------------------------

    if "squawk" in df.columns:

        squawk_values = (
            df["squawk"]
            .astype("string")
            .str.strip()
        )

        code_descriptions = {
            "7700": "Reported transponder code 7700",
            "7600": "Reported transponder code 7600",
        }

        for index, row in df.iterrows():

            code = squawk_values.loc[index]

            if pd.notna(code) and code in code_descriptions:

                add_observation(
                    row,
                    code_descriptions[code],
                    code,
                )

    # --------------------------------------
    # 2. Special Purpose Indicator
    # --------------------------------------

    if "spi" in df.columns:

        spi_values = (
            df["spi"]
            .astype("string")
            .str.strip()
            .str.lower()
        )

        spi_mask = spi_values.isin(
            ["true", "1", "yes"]
        )

        for index in df.index[spi_mask]:

            add_observation(
                df.loc[index],
                "Special-purpose indicator reported",
                True,
            )

    # --------------------------------------
    # 3. Unusual vertical rate
    # --------------------------------------

    if "vertical_rate_fpm" in df.columns:

        vertical_rate = pd.to_numeric(
            df["vertical_rate_fpm"],
            errors="coerce",
        )

        vertical_mask = (
            vertical_rate.abs()
            > VERTICAL_RATE_REVIEW_THRESHOLD_FPM
        )

        for index in df.index[vertical_mask]:

            add_observation(
                df.loc[index],
                "Vertical-rate threshold exceeded",
                f"{vertical_rate.loc[index]:.0f} ft/min",
            )

    # --------------------------------------
    # 4. Potentially stale observations
    # --------------------------------------

    contact_timestamps = _get_contact_timestamps(df)

    observation_age = (
        detected_at - contact_timestamps
    ).dt.total_seconds()

    stale_mask = (
        observation_age
        > STALE_OBSERVATION_THRESHOLD_SECONDS
    )

    for index in df.index[stale_mask]:

        add_observation(
            df.loc[index],
            "Potentially stale aircraft observation",
            f"{observation_age.loc[index]:.0f} seconds old",
        )

    # --------------------------------------
    # Return results
    # --------------------------------------

    if not events:
        return pd.DataFrame(columns=EVENT_COLUMNS)

    result = pd.DataFrame(events, columns=EVENT_COLUMNS)

    return result.sort_values(
        "detected_at_utc",
        ascending=False,
    ).reset_index(drop=True)
