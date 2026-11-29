
"""
Aircraft dataset cleaning and validation.
"""

import pandas as pd


def clean_aircraft_data(df):
    """Clean aircraft observations."""

    if df.empty:
        return df.copy()

    cleaned = df.copy()

    # Remove records without aircraft identifiers.
    cleaned = cleaned.dropna(
        subset=["icao24"]
    )

    # Remove observations without geographical positions.
    cleaned = cleaned.dropna(
        subset=["latitude", "longitude"]
    )

    # Validate latitude.
    cleaned = cleaned[
        cleaned["latitude"].between(-90, 90)
    ]

    # Validate longitude.
    cleaned = cleaned[
        cleaned["longitude"].between(-180, 180)
    ]

    # Remove duplicate aircraft identifiers.
    cleaned = cleaned.drop_duplicates(
        subset=["icao24"],
        keep="last",
    )

    # Standardise callsigns.
    cleaned["callsign"] = (
        cleaned["callsign"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    # Reset index.
    cleaned = cleaned.reset_index(drop=True)

    return cleaned


def get_missing_value_report(df):
    """Generate a missing-value report."""

    if df.empty:
        return pd.DataFrame(
            columns=[
                "column",
                "missing_count",
                "missing_percentage",
            ]
        )

    report = pd.DataFrame({
        "missing_count": df.isnull().sum(),
        "missing_percentage": (
            df.isnull().mean() * 100
        ),
    })

    report.index.name = "column"

    return report.reset_index()
