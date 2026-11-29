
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

from utils.aircraft_filters import (
    prepare_filter_data,
    filter_aircraft,
)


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


    st.divider()

    st.subheader("Aircraft Filters")

    filter_df = prepare_filter_data(aircraft_df)

    available_statuses = (
        sorted(filter_df["movement_status"].dropna().unique().tolist())
        if not filter_df.empty
        else ["Airborne", "Ground", "Unknown"]
    )

    selected_statuses = st.multiselect(
        "Movement Status",
        options=available_statuses,
        default=available_statuses,
        help="Choose which aircraft movement statuses to display.",
    )

    search_text = st.text_input(
        "Search Aircraft",
        placeholder="Enter callsign or ICAO24",
    )

    # Altitude filter.
    if (
        not filter_df.empty
        and "altitude_ft" in filter_df.columns
        and filter_df["altitude_ft"].notna().any()
    ):

        altitude_values = filter_df["altitude_ft"].dropna()

        altitude_min = float(altitude_values.min())
        altitude_max = float(altitude_values.max())

        if altitude_min < altitude_max:

            altitude_range = st.slider(
                "Altitude Range (ft)",
                min_value=altitude_min,
                max_value=altitude_max,
                value=(altitude_min, altitude_max),
            )

        else:
            altitude_range = (altitude_min, altitude_max)

    else:
        altitude_range = (0.0, 60000.0)

    # Speed filter.
    if (
        not filter_df.empty
        and "speed_knots" in filter_df.columns
        and filter_df["speed_knots"].notna().any()
    ):

        speed_values = filter_df["speed_knots"].dropna()

        speed_min = float(speed_values.min())
        speed_max = float(speed_values.max())

        if speed_min < speed_max:

            speed_range = st.slider(
                "Speed Range (knots)",
                min_value=speed_min,
                max_value=speed_max,
                value=(speed_min, speed_max),
            )

        else:
            speed_range = (speed_min, speed_max)

    else:
        speed_range = (0.0, 700.0)




# ==========================================
# Apply Aircraft Filters
# ==========================================

filtered_aircraft_df = filter_aircraft(
    aircraft_df=aircraft_df,
    movement_status=selected_statuses,
    search_text=search_text,
    min_altitude=altitude_range[0],
    max_altitude=altitude_range[1],
    min_speed=speed_range[0],
    max_speed=speed_range[1],
)

filtered_aircraft_count = len(filtered_aircraft_df)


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

if not filtered_aircraft_df.empty:

    status_counts = (
        filtered_aircraft_df["movement_status"].value_counts()
    )

    total_aircraft = filtered_aircraft_count

    airborne_aircraft = int(
        status_counts.get("Airborne", 0)
    )

    ground_aircraft = int(
        status_counts.get("Ground", 0)
    )

else:
    total_aircraft = 0
    airborne_aircraft = 0
    ground_aircraft = 0


col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Filtered Aircraft",
    total_aircraft,
    help="Aircraft matching the selected filters.",
)

col2.metric(
    "Airborne Aircraft",
    airborne_aircraft,
)

col3.metric(
    "Ground Aircraft",
    ground_aircraft,
)

col4.metric(
    "Total Dataset",
    len(aircraft_df),
    help="Total aircraft records before filtering.",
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

st.caption(
    f"Displaying {filtered_aircraft_count} of "
    f"{len(aircraft_df)} aircraft records."
)

if not filtered_aircraft_df.empty:

    try:
        st.pydeck_chart(
            create_aircraft_map(filtered_aircraft_df),
            use_container_width=True,
        )

    except Exception as error:
        st.error(f"Unable to render the aircraft map: {error}")

else:
    st.info(
        "No aircraft match the selected filters. "
        "Adjust your filters to display aircraft."
    )

st.divider()


# ==========================================
# Aircraft Details
# ==========================================

st.subheader("Aircraft Details")

if not filtered_aircraft_df.empty:

    aircraft_options = {}

    for index, row in filtered_aircraft_df.iterrows():

        callsign = str(row.get("callsign", "")).strip()
        icao24 = str(row.get("icao24", "")).strip()

        display_callsign = callsign if callsign else "Unknown"

        label = f"{display_callsign} | {icao24} | Record {index}"

        aircraft_options[label] = index

    selected_aircraft_label = st.selectbox(
        "Select an aircraft",
        options=list(aircraft_options.keys()),
    )

    selected_index = aircraft_options[selected_aircraft_label]

    selected_aircraft = filtered_aircraft_df.loc[selected_index]

    detail_col1, detail_col2, detail_col3 = st.columns(3)

    detail_col1.metric(
        "Callsign",
        str(selected_aircraft.get("callsign", "Unknown")).strip()
        or "Unknown",
    )

    detail_col2.metric(
        "ICAO24",
        str(selected_aircraft.get("icao24", "Unknown")),
    )

    detail_col3.metric(
        "Movement Status",
        str(selected_aircraft.get("movement_status", "Unknown")),
    )

    detail_col1, detail_col2, detail_col3 = st.columns(3)

    detail_col1.metric(
        "Altitude",
        (
            f"{selected_aircraft['altitude_ft']:.0f} ft"
            if pd.notna(selected_aircraft.get("altitude_ft"))
            else "Unavailable"
        ),
    )

    detail_col2.metric(
        "Speed",
        (
            f"{selected_aircraft['speed_knots']:.1f} knots"
            if pd.notna(selected_aircraft.get("speed_knots"))
            else "Unavailable"
        ),
    )

    detail_col3.metric(
        "Direction",
        (
            f"{selected_aircraft['true_track']:.1f}°"
            if pd.notna(selected_aircraft.get("true_track"))
            else "Unavailable"
        ),
    )

    with st.expander("View complete aircraft record"):

        details_df = selected_aircraft.to_frame(
            name="Value"
        )

        st.dataframe(
            details_df,
            use_container_width=True,
        )

else:
    st.info("No aircraft details available for the current filters.")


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
