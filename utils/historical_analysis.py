
"""
Historical aircraft activity analysis.

Analyses aircraft observations collected from OpenSky state snapshots.
These observations do not independently confirm airport arrivals or departures.
"""

import pandas as pd


def prepare_historical_data(history_df: pd.DataFrame) -> pd.DataFrame:
    """Clean and prepare historical aircraft observations."""

    if history_df is None or history_df.empty:
        return pd.DataFrame()

    df = history_df.copy()

    required_columns = {"icao24", "snapshot_time"}

    if not required_columns.issubset(df.columns):
        return pd.DataFrame()

    df["snapshot_time"] = pd.to_datetime(
        df["snapshot_time"],
        errors="coerce",
        utc=True,
    )

    df["icao24"] = df["icao24"].astype("string").str.strip().str.lower()

    df = df.dropna(subset=["icao24", "snapshot_time"])
    df = df[df["icao24"] != ""]

    if "callsign" not in df.columns:
        df["callsign"] = "Unknown"
    else:
        df["callsign"] = (
            df["callsign"]
            .fillna("Unknown")
            .astype(str)
            .str.strip()
            .replace("", "Unknown")
        )

    if "origin_country" not in df.columns:
        df["origin_country"] = "Unknown"
    else:
        df["origin_country"] = df["origin_country"].fillna("Unknown")

    if "movement_status" not in df.columns:
        if "on_ground" in df.columns:
            ground_values = (
                df["on_ground"]
                .astype(str)
                .str.lower()
                .isin(["true", "1", "yes"])
            )
            df["movement_status"] = ground_values.map(
                {True: "Ground", False: "Airborne"}
            )
        else:
            df["movement_status"] = "Unknown"

    if "altitude_ft" in df.columns:
        df["altitude_ft"] = pd.to_numeric(
            df["altitude_ft"], errors="coerce"
        )

    if "speed_knots" in df.columns:
        df["speed_knots"] = pd.to_numeric(
            df["speed_knots"], errors="coerce"
        )

    # One aircraft should have at most one record per snapshot timestamp.
    df = df.drop_duplicates(
        subset=["snapshot_time", "icao24"],
        keep="last",
    )

    return df.sort_values("snapshot_time").reset_index(drop=True)


def filter_history_by_date_range(
    history_df: pd.DataFrame,
    start_date,
    end_date,
) -> pd.DataFrame:
    """Filter observations using an inclusive UTC date range."""

    if history_df is None or history_df.empty:
        return pd.DataFrame()

    df = prepare_historical_data(history_df)

    if df.empty:
        return df

    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date)

    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    else:
        start = start.tz_convert("UTC")

    if end.tzinfo is None:
        end = end.tz_localize("UTC")
    else:
        end = end.tz_convert("UTC")

    # Include the entire end date.
    end_exclusive = end.normalize() + pd.Timedelta(days=1)

    return df[
        (df["snapshot_time"] >= start.normalize())
        & (df["snapshot_time"] < end_exclusive)
    ].reset_index(drop=True)


def calculate_hourly_observations(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """Count unique aircraft observed in each hour."""

    df = prepare_historical_data(history_df)

    if df.empty:
        return pd.DataFrame(
            columns=["observation_hour", "observed_aircraft_count"]
        )

    df["observation_hour"] = df["snapshot_time"].dt.floor("h")

    result = (
        df.groupby("observation_hour")["icao24"]
        .nunique()
        .reset_index(name="observed_aircraft_count")
        .sort_values("observation_hour")
    )

    return result.reset_index(drop=True)


def calculate_daily_observations(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """Count unique aircraft observed on each UTC day."""

    df = prepare_historical_data(history_df)

    if df.empty:
        return pd.DataFrame(
            columns=["observation_date", "observed_aircraft_count"]
        )

    df["observation_date"] = df["snapshot_time"].dt.floor("D")

    result = (
        df.groupby("observation_date")["icao24"]
        .nunique()
        .reset_index(name="observed_aircraft_count")
        .sort_values("observation_date")
    )

    return result.reset_index(drop=True)


def calculate_aircraft_activity(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Summarise how frequently each aircraft appears in collected snapshots.

    observed_span_minutes is the difference between the first and last
    recorded observations. It is not a confirmed flight duration.
    """

    df = prepare_historical_data(history_df)

    columns = [
        "icao24",
        "callsign",
        "origin_country",
        "snapshot_count",
        "first_seen",
        "last_seen",
        "observed_span_minutes",
        "ground_observations",
        "airborne_observations",
    ]

    if df.empty:
        return pd.DataFrame(columns=columns)

    records = []

    for icao24, group in df.groupby("icao24", sort=False):
        group = group.sort_values("snapshot_time")

        first_seen = group["snapshot_time"].iloc[0]
        last_seen = group["snapshot_time"].iloc[-1]

        callsigns = group.loc[
            group["callsign"] != "Unknown", "callsign"
        ]
        countries = group.loc[
            group["origin_country"] != "Unknown", "origin_country"
        ]

        status = group["movement_status"].astype(str)

        records.append({
            "icao24": icao24,
            "callsign": callsigns.iloc[-1] if not callsigns.empty else "Unknown",
            "origin_country": (
                countries.iloc[-1] if not countries.empty else "Unknown"
            ),
            "snapshot_count": group["snapshot_time"].nunique(),
            "first_seen": first_seen,
            "last_seen": last_seen,
            "observed_span_minutes": (
                last_seen - first_seen
            ).total_seconds() / 60,
            "ground_observations": int((status == "Ground").sum()),
            "airborne_observations": int((status == "Airborne").sum()),
        })

    result = pd.DataFrame(records, columns=columns)

    return (
        result.sort_values(
            ["snapshot_count", "icao24"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )


def get_aircraft_timeline(
    history_df: pd.DataFrame,
    icao24: str,
) -> pd.DataFrame:
    """Return chronological observations for one aircraft."""

    df = prepare_historical_data(history_df)

    if df.empty or not icao24:
        return pd.DataFrame()

    selected = df[df["icao24"] == str(icao24).strip().lower()]

    return selected.sort_values("snapshot_time").reset_index(drop=True)
