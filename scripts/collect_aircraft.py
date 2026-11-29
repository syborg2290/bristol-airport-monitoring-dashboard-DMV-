
"""
Automated aircraft collection runner.

Runs the existing OpenSky collection pipeline, then archives
the latest processed aircraft snapshot in historical storage.
"""

import logging
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

from utils.traffic_analytics import append_aircraft_snapshot

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CURRENT_DATA_FILE = PROJECT_ROOT / "data" / "processed" / "current_aircraft.csv"
LOCK_FILE = PROJECT_ROOT / "data" / "processed" / ".collector.lock"
LOG_FILE = PROJECT_ROOT / "logs" / "collector.log"

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
CURRENT_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


def acquire_lock():
    """Prevent multiple collection processes from running simultaneously."""
    try:
        descriptor = os.open(
            LOCK_FILE,
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
        )

        with os.fdopen(descriptor, "w", encoding="utf-8") as lock:
            lock.write(str(os.getpid()))

        return True

    except FileExistsError:
        logger.warning(
            "Another collection process appears to be running. "
            "Skipping this collection."
        )
        return False


def run_collection():
    """Run the existing OpenSky collection and processing pipeline."""
    logger.info("Starting aircraft data collection.")

    result = subprocess.run(
        [sys.executable, "-m", "scripts.test_opensky"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )

    if result.returncode != 0:
        logger.error(
            "OpenSky collection failed. Exit code: %s",
            result.returncode,
        )

        if result.stderr:
            logger.error("Collector error: %s", result.stderr[-2000:])

        return False

    if not CURRENT_DATA_FILE.exists():
        logger.error("Current aircraft data file was not created.")
        return False

    try:
        aircraft_df = pd.read_csv(CURRENT_DATA_FILE)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        logger.error("Could not read current aircraft data: %s", error)
        return False

    if aircraft_df.empty:
        logger.warning(
            "Collection completed, but no aircraft records were returned. "
            "No historical snapshot was added."
        )
        return True

    append_aircraft_snapshot(aircraft_df)

    logger.info(
        "Collection completed successfully. "
        "Aircraft records: %s. Historical snapshot archived.",
        len(aircraft_df),
    )

    return True


def main():
    if not acquire_lock():
        return 0

    try:
        success = run_collection()
        return 0 if success else 1

    except subprocess.TimeoutExpired:
        logger.error("Aircraft collection timed out.")
        return 1

    except Exception:
        logger.exception("Unexpected error during aircraft collection.")
        return 1

    finally:
        try:
            LOCK_FILE.unlink(missing_ok=True)
        except OSError:
            logger.exception("Could not remove collector lock file.")


if __name__ == "__main__":
    raise SystemExit(main())
