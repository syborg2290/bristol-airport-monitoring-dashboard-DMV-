
"""
OpenSky API integration test.

Run:
python -m scripts.test_opensky
"""

from pathlib import Path

from services.data_collector import AircraftDataCollector
from processing.data_cleaning import (
    clean_aircraft_data,
    get_missing_value_report,
)
from processing.aircraft_processing import (
    process_aircraft_data,
)


def main():

    collector = AircraftDataCollector()

    try:

        print("\n====================================")
        print("BRISTOL AIRPORT - OPENSKY API TEST")
        print("====================================")

        # 1. Retrieve aircraft observations.
        print("\n[1] Fetching aircraft data...")

        raw_df, snapshot_time = (
            collector.fetch_aircraft_data()
        )

        print(f"API snapshot timestamp: {snapshot_time}")
        print(f"Raw aircraft records: {len(raw_df)}")

        if raw_df.empty:
            print(
                "\nNo aircraft observations returned "
                "for the selected geographical area."
            )
            return

        # 2. Clean data.
        print("\n[2] Cleaning aircraft data...")

        cleaned_df = clean_aircraft_data(raw_df)

        print(f"Records before cleaning: {len(raw_df)}")
        print(f"Records after cleaning: {len(cleaned_df)}")

        # 3. Process data.
        print("\n[3] Processing aircraft data...")

        processed_df = process_aircraft_data(
            cleaned_df
        )

        # 4. Display dataset information.
        print("\n[4] Dataset overview")

        print(f"Total aircraft: {len(processed_df)}")

        print("\nMovement status:")

        print(
            processed_df["movement_status"]
            .value_counts(dropna=False)
        )

        print("\nAircraft information:")

        display_columns = [
            "icao24",
            "callsign",
            "latitude",
            "longitude",
            "altitude_feet",
            "velocity_knots",
            "true_track",
            "movement_status",
            "squawk",
        ]

        print(
            processed_df[display_columns]
            .head(10)
            .to_string(index=False)
        )

        # 5. Missing-value report.
        print("\n[5] Missing-value report")

        missing_report = get_missing_value_report(
            raw_df
        )

        print(missing_report.to_string(index=False))

        # 6. Save processed snapshot locally.
        output_path = Path(
            "data/processed/current_aircraft.csv"
        )

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        processed_df.to_csv(
            output_path,
            index=False,
        )

        print(f"\nProcessed dataset saved: {output_path}")

        print("\n====================================")
        print("API TEST COMPLETED")
        print("====================================")

    finally:
        collector.close()


if __name__ == "__main__":
    main()
