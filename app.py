
"""
Bristol Airport Aircraft Movement Monitoring Dashboard

Main Streamlit application.
"""

import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

from config.settings import (
    APP_TITLE,
    APP_ICON,
    APP_LAYOUT,
    AIRPORT_NAME,
    AIRPORT_ICAO,
    AIRPORT_IATA,
    AIRPORT_LATITUDE,
    AIRPORT_LONGITUDE,
)

from utils.map_visualization import create_aircraft_map


# ==========================================
# Paths
# ==========================================

DATA_FILE = Path("data/processed/current_aircraft.csv")


# ==========================================
# Page Configuration
# ==========================================

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout=APP_LAYOUT,
    initial_sidebar_state="expanded",
)


# ==========================================
# Custom Styling
# ==========================================

st.markdown(
    """
    <style>
        .main {
            background-color: #f5f7fb;
        }

        [data-testid="stMetric"] {
            background-color: white;
            border: 1px solid #e5e7eb;
            padding: 18px;
            border-radius: 10px;
        }

        h1, h2, h3 {
            color: #17365D;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# Data Loading and Collection
# ==========================================

def load_aircraft_data():
    """Load the latest processed aircraft snapshot."""

    if not DATA_FILE.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(DATA_FILE)

    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        st.error(f"Could not read aircraft data: {error}")
        return pd.DataFrame()

    except OSError as error:
        st.error(f"Could not access aircraft data file: {error}")
        return pd.DataFrame()


def refresh_aircraft_data():
    """Run the existing OpenSky collection pipeline."""

    try:
        result = subprocess.run(
            [sys.executable, "-m", "scripts.test_opensky"],
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )

        if result.returncode == 0:
            st.success("Aircraft data refreshed successfully.")

            if result.stdout:
                with st.expander("Data collection output"):
                    st.code(result.stdout)

            return True

        st.error("Aircraft data collection failed.")

        if result.stderr:
            st.code(result.stderr)

        return False

    except subprocess.TimeoutExpired:
        st.error("The OpenSky data collection request timed out.")
        return False

    except Exception as error:
        st.error(f"Unexpected error during data collection: {error}")
        return False


# ==========================================
# Load Initial Dataset
# ==========================================

aircraft_df = load_aircraft_data()


# ==========================================
# Sidebar
# ==========================================

with st.sidebar:

    st.title("✈️ Bristol Airport")

    st.caption("Aircraft Monitoring System")

    st.divider()

    st.subheader("Airport Information")

    st.write(f"**Airport:** {AIRPORT_NAME}")
    st.write(f"**ICAO:** {AIRPORT_ICAO}")
    st.write(f"**IATA:** {AIRPORT_IATA}")

    st.write(
        f"**Coordinates:** "
        f"{AIRPORT_LATITUDE}, {AIRPORT_LONGITUDE}"
    )

    st.divider()

    st.subheader("Data Source")

    st.write("OpenSky Network API")

    if not aircraft_df.empty:
        st.success("Aircraft dataset available")
    else:
        st.warning("No processed dataset available")

    st.divider()

    if st.button("🔄 Refresh Aircraft Data", use_container_width=True):

        with st.spinner("Fetching aircraft observations..."):

            if refresh_aircraft_data():
                st.rerun()

    st.divider()

    st.info(
        "Academic decision-support prototype. "
        "Not an operational air traffic control system."
    )


# ==========================================
# Main Dashboard
# ==========================================

st.title("Aircraft Operations Dashboard")

st.caption(
    "Aircraft movement monitoring, traffic analytics "
    "and critical observation analysis."
)

st.divider()


# ==========================================
# Monitoring Status
# ==========================================

col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Airport Monitoring Overview")

with col2:

    if not aircraft_df.empty:
        st.success("OpenSky data available")
    else:
        st.warning("Waiting for aircraft data")


# ==========================================
# KPI Metrics
# ==========================================

st.subheader("Aircraft Statistics")

if not aircraft_df.empty:

    total_aircraft = len(aircraft_df)

    if "movement_status" in aircraft_df.columns:

        status_counts = aircraft_df["movement_status"].value_counts()

        airborne_aircraft = int(
            status_counts.get("Airborne", 0)
        )

        ground_aircraft = int(
            status_counts.get("Ground", 0)
        )

    elif "on_ground" in aircraft_df.columns:

        airborne_aircraft = int(
            (aircraft_df["on_ground"] == False).sum()
        )

        ground_aircraft = int(
            (aircraft_df["on_ground"] == True).sum()
        )

    else:
        airborne_aircraft = 0
        ground_aircraft = 0

else:
    total_aircraft = 0
    airborne_aircraft = 0
    ground_aircraft = 0


col1, col2, col3, col4 = st.columns(4)

col1.metric(
    label="Aircraft Detected",
    value=total_aircraft,
    help="Number of aircraft records in the current snapshot.",
)

col2.metric(
    label="Airborne Aircraft",
    value=airborne_aircraft,
)

col3.metric(
    label="Ground Aircraft",
    value=ground_aircraft,
)

col4.metric(
    label="Potential Indicators",
    value="Not implemented",
    help=(
        "Potential event indicators will be introduced "
        "in a later development milestone."
    ),
)

st.divider()


# ==========================================
# Dashboard Sections
# ==========================================

st.subheader("Monitoring Modules")

col1, col2 = st.columns(2)

with col1:

    st.markdown("### 🗺️ Aircraft Monitoring")

    st.write(
        "Explore aircraft geographical positions, "
        "identification, altitude, speed and direction."
    )

    st.markdown("### 📊 Traffic Analytics")

    st.write(
        "Investigate aircraft activity, estimated "
        "arrivals, departures and historical trends."
    )

with col2:

    st.markdown("### 🚨 Critical Event Monitoring")

    st.write(
        "Investigate potential emergency-related "
        "transponder indicators and unusual observations."
    )

    st.markdown("### 📁 Data Quality")

    st.write(
        "Evaluate data completeness, validity, "
        "consistency and freshness."
    )

st.divider()


# ==========================================
# Interactive Aircraft Tracking Map
# ==========================================

st.subheader("🗺️ Aircraft Geographical Distribution")

if not aircraft_df.empty:

    try:

        st.pydeck_chart(
            create_aircraft_map(aircraft_df),
            use_container_width=True,
        )

        st.caption(
            f"Displaying {total_aircraft} aircraft records "
            "from the latest processed OpenSky snapshot."
        )

        st.markdown(
            """
            **Map legend**

            - 🔵 Blue: Airborne aircraft
            - 🟠 Orange: Aircraft on ground
            - 🔴 Red: Bristol Airport reference marker
            """
        )

    except Exception as error:
        st.error(f"Unable to render the aircraft map: {error}")

else:

    st.info(
        "No processed aircraft data is currently available. "
        "Use the Refresh Aircraft Data button in the sidebar "
        "to collect a new OpenSky snapshot."
    )

st.divider()


# ==========================================
# Aircraft Dataset Preview
# ==========================================

with st.expander("View Aircraft Dataset"):

    if not aircraft_df.empty:

        st.dataframe(
            aircraft_df,
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("No aircraft records available.")


# ==========================================
# Footer
# ==========================================

st.caption(
    "Bristol Airport Aircraft Movement Monitoring Dashboard "
    "| Data source: OpenSky Network API"
)

st.caption(
    "Academic project – 2026/2027"
)
