
"""
Airport activity pattern analysis.

Calculates time-based and categorical patterns from collected
OpenSky aircraft observations.

These results describe collected observations, not confirmed
airport arrivals, departures, or passenger traffic.
"""

import pandas as pd

from utils.historical_analysis import prepare_historical_data


WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def _prepare(history_df: pd.DataFrame) -> pd.DataFrame:
    """Prepare historical data for activity pattern calculations."""

    df = prepare_historical_data(history_df)

    if df.empty:
        return df

    df["hour_of_day"] = df["snapshot_time"].dt.hour
    df["observation_date"] = df["snapshot_time"].dt.floor("D")
    df["day_of_week"] = df["snapshot_time"].dt.day_name()

    return df


def calculate_hour_of_day_patterns(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Calculate aircraft observation patterns by hour of day (UTC).

    average_aircraft_per_snapshot is the average number of unique
    aircraft in each collected snapshot hour, grouped by hour of day.
    """

    columns = [
        "hour_of_day",
        "observation_count",
        "unique_aircraft",
        "average_aircraft_per_snapshot",
    ]

    df = _prepare(history_df)

    if df.empty:
        return pd.DataFrame(columns=columns)

    # Count aircraft in each actual hourly snapshot.
    snapshot_counts = (
        df.groupby(
            ["snapshot_time", "hour_of_day"]
        )["icao24"]
        .nunique()
        .reset_index(name="aircraft_count")
    )

    # Aggregate snapshots that occurred during the same hour of day.
    hourly = (
        df.groupby("hour_of_day")
        .agg(
            observation_count=("icao24", "size"),
            unique_aircraft=("icao24", "nunique"),
        )
        .reset_index()
    )

    average_counts = (
        snapshot_counts.groupby("hour_of_day")["aircraft_count"]
        .mean()
        .reset_index(name="average_aircraft_per_snapshot")
    )

    result = hourly.merge(
        average_counts,
        on="hour_of_day",
        how="left",
    )

    return result[columns].sort_values("hour_of_day").reset_index(drop=True)


def calculate_day_of_week_patterns(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Compare aircraft observations across weekdays.

    average_aircraft_per_day is calculated by first counting unique
    aircraft on each date, then averaging those daily counts by weekday.
    """

    columns = [
        "day_of_week",
        "observation_count",
        "unique_aircraft",
        "days_recorded",
        "average_aircraft_per_day",
    ]

    df = _prepare(history_df)

    if df.empty:
        return pd.DataFrame(columns=columns)

    daily_counts = (
        df.groupby(
            ["observation_date", "day_of_week"]
        )["icao24"]
        .nunique()
        .reset_index(name="aircraft_count")
    )

    summary = (
        df.groupby("day_of_week")
        .agg(
            observation_count=("icao24", "size"),
            unique_aircraft=("icao24", "nunique"),
        )
        .reset_index()
    )

    daily_averages = (
        daily_counts.groupby("day_of_week")
        .agg(
            days_recorded=("observation_date", "nunique"),
            average_aircraft_per_day=("aircraft_count", "mean"),
        )
        .reset_index()
    )

    result = summary.merge(
        daily_averages,
        on="day_of_week",
        how="left",
    )

    result["day_of_week"] = pd.Categorical(
        result["day_of_week"],
        categories=WEEKDAY_ORDER,
        ordered=True,
    )

    return (
        result[columns]
        .sort_values("day_of_week")
        .reset_index(drop=True)
    )


def calculate_origin_country_patterns(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """Summarise observations by reported origin country."""

    columns = [
        "origin_country",
        "observation_count",
        "unique_aircraft",
    ]

    df = _prepare(history_df)

    if df.empty:
        return pd.DataFrame(columns=columns)

    df["origin_country"] = (
        df["origin_country"]
        .fillna("Unknown")
        .replace("", "Unknown")
    )

    result = (
        df.groupby("origin_country")
        .agg(
            observation_count=("icao24", "size"),
            unique_aircraft=("icao24", "nunique"),
        )
        .reset_index()
        .sort_values(
            ["observation_count", "origin_country"],
            ascending=[False, True],
        )
    )

    return result.reset_index(drop=True)


def calculate_movement_status_patterns(
    history_df: pd.DataFrame,
) -> pd.DataFrame:
    """Summarise observations by recorded movement status."""

    columns = [
        "movement_status",
        "observation_count",
        "unique_aircraft",
    ]

    df = _prepare(history_df)

    if df.empty:
        return pd.DataFrame(columns=columns)

    df["movement_status"] = (
        df["movement_status"]
        .fillna("Unknown")
        .replace("", "Unknown")
    )

    result = (
        df.groupby("movement_status")
        .agg(
            observation_count=("icao24", "size"),
            unique_aircraft=("icao24", "nunique"),
        )
        .reset_index()
        .sort_values(
            "observation_count",
            ascending=False,
        )
    )

    return result.reset_index(drop=True)


def generate_activity_insights(
    history_df: pd.DataFrame,
) -> list[str]:
    """Generate descriptive insights from historical observations."""

    df = _prepare(history_df)

    if df.empty:
        return ["There are not enough historical observations to generate insights."]

    insights = []

    hourly = calculate_hour_of_day_patterns(df)

    if not hourly.empty:
        busiest_hour = hourly.loc[
            hourly["observation_count"].idxmax()
        ]

        insights.append(
            "The highest number of collected aircraft observations "
            f"occurred during the {int(busiest_hour['hour_of_day']):02d}:00 "
            "UTC hour."
        )

    weekday = calculate_day_of_week_patterns(df)

    if not weekday.empty:
        busiest_day = weekday.loc[
            weekday["average_aircraft_per_day"].idxmax()
        ]

        insights.append(
            f"{busiest_day['day_of_week']} had the highest average "
            "number of unique aircraft observed per recorded day."
        )

    countries = calculate_origin_country_patterns(df)

    if not countries.empty:
        top_country = countries.iloc[0]

        insights.append(
            f"{top_country['origin_country']} had the highest number "
            "of aircraft observation records."
        )

    statuses = calculate_movement_status_patterns(df)

    if not statuses.empty:
        top_status = statuses.iloc[0]

        insights.append(
            f"{top_status['movement_status']} was the most frequently "
            "recorded movement status."
        )

    return insights
