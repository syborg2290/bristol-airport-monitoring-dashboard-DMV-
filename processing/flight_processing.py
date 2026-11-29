
"""
Flight record processing and storage.
"""

from pathlib import Path

import pandas as pd


FLIGHT_HISTORY_FILE = Path(
    "data/processed/airport_flights.csv"
)

FLIGHT_COLUMNS = [
    "icao24",
    "callsign",
    "airport_icao",
    "movement_type",
    "first_seen_utc",
    "last_seen_utc",
    "estimated_departure_airport",
    "estimated_arrival_airport",
    "departure_airport_candidates",
    "arrival_airport_candidates",
    "estimated_elapsed_minutes",
]


def process_flight_records(
    records,
    airport: str,
    movement_type: str,
) -> pd.DataFrame:
    """Convert OpenSky flight records into a clean DataFrame."""

    if movement_type not in {"arrival", "departure"}:
        raise ValueError(
            "movement_type must be 'arrival' or 'departure'."
        )

    if not records:
        return pd.DataFrame(columns=FLIGHT_COLUMNS)

    df = pd.DataFrame(records)

    # Ensure optional fields are present.
    expected_api_columns = [
        "icao24",
        "callsign",
        "firstSeen",
        "lastSeen",
        "estDepartureAirport",
        "estArrivalAirport",
        "departureAirportCandidatesCount",
        "arrivalAirportCandidatesCount",
    ]

    for column in expected_api_columns:
        if column not in df.columns:
            df[column] = pd.NA

    df = df.rename(
        columns={
            "firstSeen": "first_seen_utc",
            "lastSeen": "last_seen_utc",
            "estDepartureAirport": "estimated_departure_airport",
            "estArrivalAirport": "estimated_arrival_airport",
            "departureAirportCandidatesCount": (
                "departure_airport_candidates"
            ),
            "arrivalAirportCandidatesCount": (
                "arrival_airport_candidates"
            ),
        }
    )

    df["icao24"] = (
        df["icao24"]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    df["callsign"] = (
        df["callsign"]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
        .replace("", "Unknown")
    )

    df["first_seen_utc"] = pd.to_datetime(
        pd.to_numeric(df["first_seen_utc"], errors="coerce"),
        unit="s",
        utc=True,
    )

    df["last_seen_utc"] = pd.to_datetime(
        pd.to_numeric(df["last_seen_utc"], errors="coerce"),
        unit="s",
        utc=True,
    )

    df["estimated_elapsed_minutes"] = (
        df["last_seen_utc"] - df["first_seen_utc"]
    ).dt.total_seconds() / 60

    df["airport_icao"] = str(airport).strip().upper()
    df["movement_type"] = movement_type

    df = df.dropna(
        subset=[
            "icao24",
            "first_seen_utc",
            "last_seen_utc",
        ]
    )

    df = df[df["icao24"] != ""]

    return df[FLIGHT_COLUMNS].reset_index(drop=True)


def load_airport_flight_history() -> pd.DataFrame:
    """Load previously collected airport flight records."""

    if not FLIGHT_HISTORY_FILE.exists():
        return pd.DataFrame(columns=FLIGHT_COLUMNS)

    try:
        df = pd.read_csv(FLIGHT_HISTORY_FILE)

    except (pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame(columns=FLIGHT_COLUMNS)

    for column in FLIGHT_COLUMNS:
        if column not in df.columns:
            df[column] = pd.NA

    for column in ["first_seen_utc", "last_seen_utc"]:
        df[column] = pd.to_datetime(
            df[column],
            errors="coerce",
            utc=True,
        )

    return df[FLIGHT_COLUMNS]


def save_airport_flight_records(
    new_records: pd.DataFrame,
) -> pd.DataFrame:
    """Append new flight records without duplicating existing records."""

    if new_records is None or new_records.empty:
        return load_airport_flight_history()

    FLIGHT_HISTORY_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    existing = load_airport_flight_history()

    combined = pd.concat(
        [existing, new_records[FLIGHT_COLUMNS]],
        ignore_index=True,
    )

    combined = combined.drop_duplicates(
        subset=[
            "movement_type",
            "icao24",
            "first_seen_utc",
            "last_seen_utc",
            "airport_icao",
        ],
        keep="last",
    )

    combined = combined.sort_values(
        ["first_seen_utc", "movement_type"]
    ).reset_index(drop=True)

    combined.to_csv(
        FLIGHT_HISTORY_FILE,
        index=False,
    )

    return combined
