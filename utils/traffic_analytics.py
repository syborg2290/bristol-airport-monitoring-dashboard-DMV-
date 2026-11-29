
"""
Traffic analytics utilities.

Stores aircraft observations from successive OpenSky snapshots
and prepares historical traffic statistics.
"""

from pathlib import Path

import pandas as pd


CURRENT_DATA_FILE = Path("data/processed/current_aircraft.csv")
HISTORY_DATA_FILE = Path("data/processed/aircraft_history.csv")


def load_aircraft_history() -> pd.DataFrame:
    """
    Load historical aircraft observations.

    If historical data does not exist yet, initialise it from the
    current processed snapshot using the file modification time.
    """

    HISTORY_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    if HISTORY_DATA_FILE.exists():
        try:
            history = pd.read_csv(HISTORY_DATA_FILE)

            if not history.empty and "snapshot_time" in history.columns:
                history["snapshot_time"] = pd.to_datetime(
                    history["snapshot_time"],
                    errors="coerce",
                    utc=True,
                )

            return history

        except (pd.errors.EmptyDataError, pd.errors.ParserError):
            return pd.DataFrame()

    # Initialise history from an existing current snapshot.
    if CURRENT_DATA_FILE.exists():

        try:
            current = pd.read_csv(CURRENT_DATA_FILE)

            if current.empty:
                return pd.DataFrame()

            file_timestamp = pd.Timestamp(
                CURRENT_DATA_FILE.stat().st_mtime,
                unit="s",
                tz="UTC",
            )

            current["snapshot_time"] = file_timestamp

            current.to_csv(HISTORY_DATA_FILE, index=False)

            return current

        except (pd.errors.EmptyDataError, pd.errors.ParserError):
            return pd.DataFrame()

    return pd.DataFrame()



def append_aircraft_snapshot(
    aircraft_df: pd.DataFrame,
) -> bool:
    """
    Append a newly collected aircraft snapshot to history.

    Returns True if the snapshot was saved.
    """

    if aircraft_df.empty:
        return False

    HISTORY_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Load existing history without initialising it from current data.
    if HISTORY_DATA_FILE.exists():

        try:
            history = pd.read_csv(HISTORY_DATA_FILE)

            if "snapshot_time" in history.columns:
                history["snapshot_time"] = pd.to_datetime(
                    history["snapshot_time"],
                    errors="coerce",
                    utc=True,
                )

        except (pd.errors.EmptyDataError, pd.errors.ParserError):
            history = pd.DataFrame()

    else:
        history = pd.DataFrame()

    # Prepare the new snapshot.
    new_snapshot = aircraft_df.copy()

    new_snapshot["snapshot_time"] = pd.Timestamp.now(
        tz="UTC"
    ).floor("s")

    # Combine existing history with the new snapshot.
    if history.empty:
        updated_history = new_snapshot

    else:
        updated_history = pd.concat(
            [history, new_snapshot],
            ignore_index=True,
        )

    # Avoid duplicate aircraft records within the same snapshot.
    if "icao24" in updated_history.columns:
        updated_history = updated_history.drop_duplicates(
            subset=["snapshot_time", "icao24"],
            keep="last",
        )

    # Save updated historical data.
    updated_history.to_csv(
        HISTORY_DATA_FILE,
        index=False,
    )

    return True


def prepare_traffic_history(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """Clean and prepare historical observations for analytics."""

    if history_df.empty:
        return pd.DataFrame()

    df = history_df.copy()

    if "snapshot_time" not in df.columns:
        return pd.DataFrame()

    df["snapshot_time"] = pd.to_datetime(
        df["snapshot_time"],
        errors="coerce",
        utc=True,
    )

    df = df.dropna(subset=["snapshot_time"])

    numeric_columns = [
        "altitude_ft",
        "speed_knots",
        "vertical_rate_fpm",
    ]

    for column in numeric_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce",
            )

    if "origin_country" in df.columns:
        df["origin_country"] = (
            df["origin_country"]
            .fillna("Unknown")
            .replace("", "Unknown")
        )

    if "movement_status" not in df.columns:
        if "on_ground" in df.columns:
            df["movement_status"] = df["on_ground"].map(
                {
                    True: "Ground",
                    False: "Airborne",
                }
            ).fillna("Unknown")
        else:
            df["movement_status"] = "Unknown"

    return df


def calculate_snapshot_counts(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate unique observed aircraft per snapshot."""

    if history_df.empty:
        return pd.DataFrame()

    grouping = history_df.groupby("snapshot_time")

    if "icao24" in history_df.columns:
        counts = grouping["icao24"].nunique().reset_index(
            name="aircraft_count"
        )
    else:
        counts = grouping.size().reset_index(
            name="aircraft_count"
        )

    return counts.sort_values("snapshot_time")
