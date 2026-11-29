
"""
Data quality monitoring utilities.

Evaluates completeness, coordinate validity, duplicate records,
and the freshness of collected aircraft observations.
"""

from pathlib import Path

import pandas as pd


CURRENT_DATA_FILE = Path("data/processed/current_aircraft.csv")

# Important fields for aircraft movement analysis.
IMPORTANT_COLUMNS = [
    "icao24",
    "callsign",
    "origin_country",
    "latitude",
    "longitude",
    "altitude_ft",
    "speed_knots",
    "true_track",
    "vertical_rate_fpm",
    "movement_status",
]


def calculate_completeness(
    aircraft_df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate the percentage of non-missing values per column."""

    if aircraft_df.empty:
        return pd.DataFrame(
            columns=["column", "completeness", "missing", "total"]
        )

    columns = [
        column
        for column in IMPORTANT_COLUMNS
        if column in aircraft_df.columns
    ]

    if not columns:
        columns = list(aircraft_df.columns)

    results = []

    for column in columns:
        total = len(aircraft_df)
        missing = int(aircraft_df[column].isna().sum())
        completeness = (
            ((total - missing) / total) * 100
            if total > 0
            else 0
        )

        results.append({
            "column": column,
            "completeness": round(completeness, 2),
            "missing": missing,
            "total": total,
        })

    return pd.DataFrame(results).sort_values(
        "completeness",
        ascending=True,
    )


def calculate_missing_values(
    aircraft_df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate missing-value counts and percentages."""

    if aircraft_df.empty:
        return pd.DataFrame(
            columns=["column", "missing", "percentage"]
        )

    missing_counts = aircraft_df.isna().sum()

    result = pd.DataFrame({
        "column": missing_counts.index,
        "missing": missing_counts.values,
        "percentage": (
            missing_counts.values / len(aircraft_df)
        ) * 100,
    })

    return result.sort_values(
        "missing",
        ascending=False,
    )


def validate_coordinates(
    aircraft_df: pd.DataFrame,
) -> dict:
    """Check missing and invalid aircraft coordinates."""

    if aircraft_df.empty:
        return {
            "missing_coordinates": 0,
            "invalid_coordinates": 0,
            "valid_coordinates": 0,
        }

    required = {"latitude", "longitude"}

    if not required.issubset(aircraft_df.columns):
        return {
            "missing_coordinates": len(aircraft_df),
            "invalid_coordinates": 0,
            "valid_coordinates": 0,
        }

    latitude = pd.to_numeric(
        aircraft_df["latitude"],
        errors="coerce",
    )

    longitude = pd.to_numeric(
        aircraft_df["longitude"],
        errors="coerce",
    )

    missing_mask = latitude.isna() | longitude.isna()

    invalid_mask = (
        ~missing_mask
        & (
            ~latitude.between(-90, 90)
            | ~longitude.between(-180, 180)
        )
    )

    valid_mask = ~missing_mask & ~invalid_mask

    return {
        "missing_coordinates": int(missing_mask.sum()),
        "invalid_coordinates": int(invalid_mask.sum()),
        "valid_coordinates": int(valid_mask.sum()),
    }


def count_duplicate_aircraft(
    aircraft_df: pd.DataFrame,
) -> int:
    """
    Count duplicate aircraft records.

    For historical data, duplicates are checked within each snapshot.
    For a current snapshot, duplicates are checked by ICAO24.
    """

    if aircraft_df.empty or "icao24" not in aircraft_df.columns:
        return 0

    if "snapshot_time" in aircraft_df.columns:

        duplicate_mask = aircraft_df.duplicated(
            subset=["snapshot_time", "icao24"],
            keep="first",
        )

    else:

        duplicate_mask = aircraft_df.duplicated(
            subset=["icao24"],
            keep="first",
        )

    return int(duplicate_mask.sum())


def get_data_freshness(
    history_df: pd.DataFrame,
) -> dict:
    """
    Estimate data freshness from the latest historical snapshot.

    If no historical timestamp exists, use the current CSV file's
    modification time and identify it as a file timestamp.
    """

    latest_time = None
    source = "Unavailable"

    if (
        not history_df.empty
        and "snapshot_time" in history_df.columns
    ):

        timestamps = pd.to_datetime(
            history_df["snapshot_time"],
            errors="coerce",
            utc=True,
        ).dropna()

        if not timestamps.empty:
            latest_time = timestamps.max()
            source = "Historical snapshot timestamp"

    if latest_time is None and CURRENT_DATA_FILE.exists():

        latest_time = pd.Timestamp(
            CURRENT_DATA_FILE.stat().st_mtime,
            unit="s",
            tz="UTC",
        )

        source = "Current CSV file modification time"

    if latest_time is None:
        return {
            "latest_time": None,
            "age_minutes": None,
            "source": source,
        }

    now = pd.Timestamp.now(tz="UTC")

    age_minutes = max(
        0,
        (now - latest_time).total_seconds() / 60,
    )

    return {
        "latest_time": latest_time,
        "age_minutes": round(age_minutes, 2),
        "source": source,
    }



def generate_quality_report(
    aircraft_df: pd.DataFrame,
    history_df: pd.DataFrame,
) -> dict:
    """Generate a complete data quality report."""

    completeness = calculate_completeness(aircraft_df)

    missing_values = calculate_missing_values(aircraft_df)

    coordinates = validate_coordinates(aircraft_df)

    # Check duplicates across historical snapshots when available.
    duplicate_source = (
        history_df
        if not history_df.empty
        else aircraft_df
    )

    duplicates = count_duplicate_aircraft(duplicate_source)

    freshness = get_data_freshness(history_df)

    overall_completeness = (
        round(completeness["completeness"].mean(), 2)
        if not completeness.empty
        else 0
    )

    return {
        "total_records": len(aircraft_df),
        "total_columns": len(aircraft_df.columns),
        "unique_aircraft": (
            int(aircraft_df["icao24"].nunique())
            if "icao24" in aircraft_df.columns
            else 0
        ),
        "completeness": completeness,
        "missing_values": missing_values,
        "coordinates": coordinates,
        "duplicate_records": duplicates,
        "overall_completeness": overall_completeness,
        "freshness": freshness,
    }
