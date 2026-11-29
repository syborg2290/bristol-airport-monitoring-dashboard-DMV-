
"""
Bristol Airport Aircraft Movement Monitoring Dashboard

Main Streamlit application.
"""

import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

import datetime as dt

from services.flight_client import OpenSkyFlightClient

from processing.flight_processing import (
    process_flight_records,
    load_airport_flight_history,
    save_airport_flight_records,
)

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

from utils.traffic_analytics import (
    append_aircraft_snapshot,
    load_aircraft_history,
    prepare_traffic_history,
    calculate_snapshot_counts,
)

from utils.data_quality import generate_quality_report


from utils.event_monitoring import detect_abnormal_observations

from utils.historical_analysis import (
    filter_history_by_date_range,
    calculate_hourly_observations,
    calculate_daily_observations,
    calculate_aircraft_activity,
    get_aircraft_timeline,
)

from utils.activity_patterns import (
    calculate_hour_of_day_patterns,
    calculate_day_of_week_patterns,
    calculate_origin_country_patterns,
    calculate_movement_status_patterns,
    generate_activity_insights,
)

from utils.dashboard_filters import (
    get_filter_options,
    filter_aircraft_data,
    get_aircraft_details,
)

from utils.historical_analysis import get_aircraft_timeline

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
    """Refresh current aircraft data and archive a historical snapshot."""

    try:
        result = subprocess.run(
            [sys.executable, "-m", "scripts.collect_aircraft"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=200,
            check=False,
        )

        if result.returncode != 0:
            st.error("Aircraft data refresh failed.")

            if result.stderr:
                st.code(result.stderr[-2000:])

            return False

        st.success("Aircraft data refreshed successfully.")
        return True

    except subprocess.TimeoutExpired:
        st.error("Aircraft data refresh timed out.")
        return False

    except Exception as error:
        st.error(f"Unable to refresh aircraft data: {error}")
        return False


def get_last_collection_time():
    history_file = Path("data/processed/aircraft_history.csv")

    if not history_file.exists():
        return None

    return pd.Timestamp(
        history_file.stat().st_mtime,
        unit="s",
        tz="UTC",
    )

# ==========================================
# Load Initial Dataset
# ==========================================

aircraft_df = load_aircraft_data()

history_df = prepare_traffic_history(
    load_aircraft_history()
)


# ============================================================
# ADVANCED AIRCRAFT FILTERS
# ============================================================

filter_options = get_filter_options(aircraft_df)

st.sidebar.divider()
st.sidebar.subheader("Aircraft Explorer Filters")


with st.sidebar.expander("Filter Aircraft", expanded=True):

    reset_filters = st.button(
        "Reset Aircraft Filters",
        use_container_width=True,
        key="reset_aircraft_filters",
    )

    if reset_filters:
        for key in [
            "aircraft_search_filter",
            "aircraft_status_filter",
            "aircraft_country_filter",
            "aircraft_altitude_filter",
            "aircraft_speed_filter",
        ]:
            st.session_state.pop(key, None)

        st.rerun()

    search_query = st.text_input(
        "Search ICAO24 or Callsign",
        placeholder="e.g. BA123 or abc123",
        key="aircraft_search_filter",
    )

    selected_statuses = st.multiselect(
        "Movement Status",
        options=filter_options["movement_statuses"],
        default=filter_options["movement_statuses"],
        key="aircraft_status_filter",
    )

    selected_countries = st.multiselect(
        "Reported Origin Country",
        options=filter_options["origin_countries"],
        default=filter_options["origin_countries"],
        key="aircraft_country_filter",
    )

    altitude_range = None
    speed_range = None

    altitude_values = (
        pd.to_numeric(
            aircraft_df["altitude_ft"],
            errors="coerce",
        ).dropna()
        if "altitude_ft" in aircraft_df.columns
        else pd.Series(dtype=float)
    )

    if not altitude_values.empty:
        altitude_min = float(altitude_values.min())
        altitude_max = float(altitude_values.max())

        if altitude_min < altitude_max:
            altitude_range = st.slider(
                "Altitude Range (ft)",
                min_value=altitude_min,
                max_value=altitude_max,
                value=(altitude_min, altitude_max),
                step=100.0,
                key="aircraft_altitude_filter",
            )

    speed_values = (
        pd.to_numeric(
            aircraft_df["speed_knots"],
            errors="coerce",
        ).dropna()
        if "speed_knots" in aircraft_df.columns
        else pd.Series(dtype=float)
    )

    if not speed_values.empty:
        speed_min = float(speed_values.min())
        speed_max = float(speed_values.max())

        if speed_min < speed_max:
            speed_range = st.slider(
                "Speed Range (knots)",
                min_value=speed_min,
                max_value=speed_max,
                value=(speed_min, speed_max),
                step=5.0,
                key="aircraft_speed_filter",
            )


# ------------------------------------------------------------
# Apply selected filters
# ------------------------------------------------------------

filtered_aircraft_df = filter_aircraft_data(
    aircraft_df=aircraft_df,
    search_query=search_query,
    movement_statuses=selected_statuses,
    origin_countries=selected_countries,
    altitude_range=altitude_range,
    speed_range=speed_range,
)

st.sidebar.caption(
    f"Showing {len(filtered_aircraft_df):,} of "
    f"{len(aircraft_df):,} aircraft observations."
)


# ==========================================
# Sidebar
# ==========================================

with st.sidebar:

    st.title("✈️ Bristol Airport")

    st.caption("Aircraft Monitoring System")

    last_collection = get_last_collection_time()

    if last_collection is not None:
        st.caption(
            f"Last archived collection: "
            f"{last_collection.strftime('%Y-%m-%d %H:%M:%S UTC')}"
        )
    else:
        st.caption("No historical collection is available yet.")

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
        if filtered_aircraft_df.empty:
            st.warning(
                "No aircraft match the selected filters. "
                "Try changing or resetting the filters."
            )
        else:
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


# ============================================================
# INTERACTIVE AIRCRAFT EXPLORER
# ============================================================

st.header("Interactive Aircraft Explorer")

st.caption(
    "Search and inspect aircraft observations matching your selected filters."
)

if filtered_aircraft_df.empty:

    st.info("No aircraft are available to explore.")

elif "icao24" not in filtered_aircraft_df.columns:

    st.warning("The aircraft dataset does not contain ICAO24 identifiers.")

else:
    # --------------------------------------------------------
    # Filtered aircraft overview
    # --------------------------------------------------------

    explorer_col1, explorer_col2, explorer_col3 = st.columns(3)

    explorer_col1.metric(
        "Filtered Aircraft",
        f"{filtered_aircraft_df['icao24'].nunique():,}",
    )

    if "movement_status" in filtered_aircraft_df.columns:
        airborne_count = int(
            (
                filtered_aircraft_df["movement_status"] == "Airborne"
            ).sum()
        )
    else:
        airborne_count = 0

    explorer_col2.metric(
        "Airborne Observations",
        f"{airborne_count:,}",
    )

    if "movement_status" in filtered_aircraft_df.columns:
        ground_count = int(
            (
                filtered_aircraft_df["movement_status"] == "Ground"
            ).sum()
        )
    else:
        ground_count = 0

    explorer_col3.metric(
        "Ground Observations",
        f"{ground_count:,}",
    )

    # --------------------------------------------------------
    # Aircraft selection
    # --------------------------------------------------------

    aircraft_options = sorted(
        filtered_aircraft_df["icao24"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    selected_aircraft = st.selectbox(
        "Select an aircraft to inspect",
        options=aircraft_options,
        key="explorer_selected_aircraft",
    )

    selected_details = get_aircraft_details(
        filtered_aircraft_df,
        selected_aircraft,
    )

    if selected_details is not None:

        st.subheader("Selected Aircraft Details")

        detail_col1, detail_col2, detail_col3 = st.columns(3)

        detail_col1.metric(
            "ICAO24",
            str(selected_details.get("icao24", "Unknown")),
        )

        detail_col2.metric(
            "Callsign",
            str(selected_details.get("callsign", "Unknown")),
        )

        detail_col3.metric(
            "Movement Status",
            str(selected_details.get("movement_status", "Unknown")),
        )

        detail_col4, detail_col5, detail_col6 = st.columns(3)

        detail_col4.metric(
            "Origin Country",
            str(selected_details.get("origin_country", "Unknown")),
        )

        altitude = selected_details.get("altitude_ft")

        detail_col5.metric(
            "Altitude",
            f"{altitude:,.0f} ft"
            if pd.notna(altitude)
            else "Unknown",
        )

        speed = selected_details.get("speed_knots")

        detail_col6.metric(
            "Speed",
            f"{speed:,.1f} knots"
            if pd.notna(speed)
            else "Unknown",
        )

        # ----------------------------------------------------
        # Historical aircraft observations
        # ----------------------------------------------------

        st.subheader("Selected Aircraft Historical Observations")

        aircraft_timeline = get_aircraft_timeline(
            history_df,
            selected_aircraft,
        )

        if aircraft_timeline.empty:

            st.info(
                "No historical observations are available for this aircraft."
            )

        else:
            timeline_columns = [
                column
                for column in [
                    "snapshot_time",
                    "callsign",
                    "movement_status",
                    "altitude_ft",
                    "speed_knots",
                    "origin_country",
                ]
                if column in aircraft_timeline.columns
            ]

            st.dataframe(
                aircraft_timeline[timeline_columns],
                use_container_width=True,
                hide_index=True,
            )

            if (
                "altitude_ft" in aircraft_timeline.columns
                and aircraft_timeline["altitude_ft"].notna().any()
            ):

                selected_timeline_chart = px.line(
                    aircraft_timeline,
                    x="snapshot_time",
                    y="altitude_ft",
                    markers=True,
                    title=f"Recorded Altitude History – {selected_aircraft}",
                    labels={
                        "snapshot_time": "Observation Time (UTC)",
                        "altitude_ft": "Altitude (ft)",
                    },
                )

                st.plotly_chart(
                    selected_timeline_chart,
                    use_container_width=True,
                )

    # --------------------------------------------------------
    # Export filtered aircraft
    # --------------------------------------------------------

    st.download_button(
        label="Download Filtered Aircraft Data",
        data=filtered_aircraft_df.to_csv(
            index=False
        ).encode("utf-8"),
        file_name="bristol_filtered_aircraft.csv",
        mime="text/csv",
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
# Traffic Analytics
# ==========================================

st.divider()

st.header("📊 Traffic Analytics")

st.caption(
    "Analysis of aircraft observations collected from "
    "successive OpenSky Network snapshots."
)

if not history_df.empty:

    # --------------------------------------
    # Historical Snapshot Summary
    # --------------------------------------

    snapshot_counts = calculate_snapshot_counts(history_df)

    total_snapshots = len(snapshot_counts)

    total_observations = len(history_df)

    unique_aircraft = (
        history_df["icao24"].nunique()
        if "icao24" in history_df.columns
        else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Collected Snapshots",
        total_snapshots,
    )

    col2.metric(
        "Total Observations",
        total_observations,
    )

    col3.metric(
        "Unique Aircraft Observed",
        unique_aircraft,
    )

    st.divider()

    # --------------------------------------
    # Aircraft Observation Trend
    # --------------------------------------

    st.subheader("Aircraft Observation Trend")

    if not snapshot_counts.empty:

        trend_chart = px.line(
            snapshot_counts,
            x="snapshot_time",
            y="aircraft_count",
            markers=True,
            title="Observed Aircraft per Snapshot",
            labels={
                "snapshot_time": "Snapshot Time (UTC)",
                "aircraft_count": "Unique Aircraft Observed",
            },
        )

        trend_chart.update_layout(
            template="plotly_white",
            hovermode="x unified",
        )

        st.plotly_chart(
            trend_chart,
            use_container_width=True,
        )

        st.caption(
            "Each point represents the number of unique aircraft "
            "observed in one collected snapshot."
        )

    # --------------------------------------
    # Aircraft Movement Status
    # --------------------------------------

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Movement Status Distribution")

        if "movement_status" in history_df.columns:

            status_data = (
                history_df["movement_status"]
                .fillna("Unknown")
                .value_counts()
                .reset_index()
            )

            status_data.columns = [
                "movement_status",
                "observations",
            ]

            status_chart = px.pie(
                status_data,
                names="movement_status",
                values="observations",
                hole=0.4,
                title="Ground vs Airborne Observations",
            )

            status_chart.update_layout(
                template="plotly_white",
            )

            st.plotly_chart(
                status_chart,
                use_container_width=True,
            )

        else:
            st.info("Movement status information is unavailable.")

    # --------------------------------------
    # Origin Country Distribution
    # --------------------------------------

    with col2:

        st.subheader("Aircraft Origin Countries")

        if "origin_country" in history_df.columns:

            country_data = (
                history_df["origin_country"]
                .fillna("Unknown")
                .value_counts()
                .head(10)
                .reset_index()
            )

            country_data.columns = [
                "origin_country",
                "observations",
            ]

            country_chart = px.bar(
                country_data,
                x="observations",
                y="origin_country",
                orientation="h",
                title="Top 10 Origin Countries by Observations",
                labels={
                    "observations": "Observations",
                    "origin_country": "Origin Country",
                },
            )

            country_chart.update_layout(
                template="plotly_white",
                yaxis={"categoryorder": "total ascending"},
            )

            st.plotly_chart(
                country_chart,
                use_container_width=True,
            )

        else:
            st.info("Origin country information is unavailable.")

    st.divider()

    # --------------------------------------
    # Altitude Distribution
    # --------------------------------------

    st.subheader("Aircraft Altitude Distribution")

    if "altitude_ft" in history_df.columns:

        altitude_data = history_df.dropna(
            subset=["altitude_ft"]
        )

        if not altitude_data.empty:

            altitude_chart = px.histogram(
                altitude_data,
                x="altitude_ft",
                nbins=30,
                title="Distribution of Reported Aircraft Altitudes",
                labels={
                    "altitude_ft": "Altitude (feet)",
                    "count": "Observations",
                },
            )

            altitude_chart.update_layout(
                template="plotly_white",
            )

            st.plotly_chart(
                altitude_chart,
                use_container_width=True,
            )

        else:
            st.info("No valid altitude observations available.")

    else:
        st.info("Altitude information is unavailable.")

    # --------------------------------------
    # Speed Distribution
    # --------------------------------------

    st.subheader("Aircraft Speed Distribution")

    if "speed_knots" in history_df.columns:

        speed_data = history_df.dropna(
            subset=["speed_knots"]
        )

        if not speed_data.empty:

            speed_chart = px.histogram(
                speed_data,
                x="speed_knots",
                nbins=30,
                title="Distribution of Reported Aircraft Speeds",
                labels={
                    "speed_knots": "Speed (knots)",
                    "count": "Observations",
                },
            )

            speed_chart.update_layout(
                template="plotly_white",
            )

            st.plotly_chart(
                speed_chart,
                use_container_width=True,
            )

        else:
            st.info("No valid speed observations available.")

    else:
        st.info("Speed information is unavailable.")

    # --------------------------------------
    # Historical Data Table
    # --------------------------------------

    with st.expander("View Historical Aircraft Observations"):

        st.dataframe(
            history_df.sort_values(
                "snapshot_time",
                ascending=False,
            ),
            use_container_width=True,
            hide_index=True,
        )

else:

    st.info(
        "Historical traffic data is not available yet. "
        "Collect aircraft snapshots using the Refresh Aircraft Data "
        "button to start building traffic analytics."
    )



# ============================================================
# HISTORICAL AIRCRAFT ACTIVITY ANALYSIS
# ============================================================

st.header("Historical Aircraft Activity Analysis")

st.caption(
    "Explore aircraft observations collected from OpenSky snapshots. "
    "These records do not independently confirm airport arrivals or departures."
)

if history_df.empty or "snapshot_time" not in history_df.columns:

    st.info(
        "No historical observations are available yet. "
        "Refresh the aircraft data periodically to build a history."
    )

else:
    historical_dates = history_df["snapshot_time"].dropna()

    if historical_dates.empty:
        st.info("No valid historical timestamps are available.")

    else:
        minimum_date = historical_dates.min().date()
        maximum_date = historical_dates.max().date()

        selected_dates = st.date_input(
            "Select observation date range",
            value=(minimum_date, maximum_date),
            min_value=minimum_date,
            max_value=maximum_date,
            key="historical_analysis_date_range",
        )

        if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:

            start_date, end_date = selected_dates

            filtered_history = filter_history_by_date_range(
                history_df,
                start_date,
                end_date,
            )

            if filtered_history.empty:
                st.warning(
                    "No aircraft observations were found for this date range."
                )

            else:
                aircraft_activity = calculate_aircraft_activity(
                    filtered_history
                )

                total_observations = len(filtered_history)
                unique_aircraft = filtered_history["icao24"].nunique()

                first_observation = filtered_history["snapshot_time"].min()
                last_observation = filtered_history["snapshot_time"].max()

                metric1, metric2, metric3 = st.columns(3)

                metric1.metric(
                    "Aircraft Observations",
                    f"{total_observations:,}",
                )

                metric2.metric(
                    "Unique Aircraft",
                    f"{unique_aircraft:,}",
                )

                metric3.metric(
                    "Aircraft with Repeated Observations",
                    int(
                        (
                            aircraft_activity["snapshot_count"] > 1
                        ).sum()
                    ),
                )

                st.caption(
                    f"Observation period: {first_observation} to {last_observation}"
                )

                # ------------------------------------------------
                # Daily observation trend
                # ------------------------------------------------

                st.subheader("Daily Aircraft Observation Trend")

                daily_data = calculate_daily_observations(
                    filtered_history
                )

                if not daily_data.empty:
                    daily_chart = px.line(
                        daily_data,
                        x="observation_date",
                        y="observed_aircraft_count",
                        markers=True,
                        title="Unique Aircraft Observed per Day",
                        labels={
                            "observation_date": "Date (UTC)",
                            "observed_aircraft_count": "Unique Aircraft",
                        },
                    )

                    st.plotly_chart(
                        daily_chart,
                        use_container_width=True,
                    )

                # ------------------------------------------------
                # Hourly observation trend
                # ------------------------------------------------

                st.subheader("Hourly Aircraft Observation Trend")

                hourly_data = calculate_hourly_observations(
                    filtered_history
                )

                if not hourly_data.empty:
                    hourly_chart = px.bar(
                        hourly_data,
                        x="observation_hour",
                        y="observed_aircraft_count",
                        title="Unique Aircraft Observed per Hour",
                        labels={
                            "observation_hour": "Hour (UTC)",
                            "observed_aircraft_count": "Unique Aircraft",
                        },
                    )

                    st.plotly_chart(
                        hourly_chart,
                        use_container_width=True,
                    )

                # ------------------------------------------------
                # Most frequently observed aircraft
                # ------------------------------------------------

                st.subheader("Most Frequently Observed Aircraft")

                if not aircraft_activity.empty:
                    top_aircraft = aircraft_activity.head(10)

                    aircraft_chart = px.bar(
                        top_aircraft.sort_values("snapshot_count"),
                        x="snapshot_count",
                        y="icao24",
                        orientation="h",
                        title="Top 10 Aircraft by Snapshot Count",
                        labels={
                            "snapshot_count": "Number of Snapshots",
                            "icao24": "Aircraft ICAO24",
                        },
                    )

                    st.plotly_chart(
                        aircraft_chart,
                        use_container_width=True,
                    )

                    st.dataframe(
                        aircraft_activity,
                        use_container_width=True,
                        hide_index=True,
                    )

                    # --------------------------------------------
                    # Individual aircraft timeline
                    # --------------------------------------------

                    st.subheader("Individual Aircraft Observation Timeline")

                    aircraft_options = aircraft_activity[
                        "icao24"
                    ].tolist()

                    selected_aircraft = st.selectbox(
                        "Select an aircraft",
                        options=aircraft_options,
                        key="historical_selected_aircraft",
                    )

                    aircraft_timeline = get_aircraft_timeline(
                        filtered_history,
                        selected_aircraft,
                    )

                    if not aircraft_timeline.empty:
                        st.write(
                            f"Observation history for **{selected_aircraft}**"
                        )

                        display_columns = [
                            column
                            for column in [
                                "snapshot_time",
                                "callsign",
                                "origin_country",
                                "movement_status",
                                "altitude_ft",
                                "speed_knots",
                            ]
                            if column in aircraft_timeline.columns
                        ]

                        st.dataframe(
                            aircraft_timeline[display_columns],
                            use_container_width=True,
                            hide_index=True,
                        )

                        if (
                            "altitude_ft" in aircraft_timeline.columns
                            and aircraft_timeline["altitude_ft"].notna().any()
                        ):
                            timeline_chart = px.scatter(
                                aircraft_timeline,
                                x="snapshot_time",
                                y="altitude_ft",
                                color="movement_status",
                                title="Recorded Altitude Across Observations",
                                labels={
                                    "snapshot_time": "Observation Time (UTC)",
                                    "altitude_ft": "Altitude (ft)",
                                    "movement_status": "Recorded Status",
                                },
                            )

                            st.plotly_chart(
                                timeline_chart,
                                use_container_width=True,
                            )

                st.download_button(
                    label="Download Historical Analysis CSV",
                    data=filtered_history.to_csv(index=False).encode("utf-8"),
                    file_name="bristol_aircraft_historical_observations.csv",
                    mime="text/csv",
                )

                with st.expander(
                    "Historical Analysis – Methodology and Limitations"
                ):
                    st.markdown(
                        """
                        - Historical records are collected from OpenSky state snapshots.
                        - Hourly and daily charts count unique aircraft identifiers
                          observed within each time period.
                        - Snapshot count measures how often an aircraft appeared
                          in the collected dataset.
                        - Observed time span is the difference between the first
                          and last recorded observations.
                        - Gaps between snapshots mean this time span is not a
                          confirmed flight duration.
                        - Aircraft observations do not independently establish
                          Bristol Airport arrivals or departures.
                        - All timestamps are displayed in UTC.
                        """
                    )



# ============================================================
# AIRPORT ACTIVITY PATTERNS AND INSIGHTS
# ============================================================

st.header("Airport Activity Patterns and Insights")

st.caption(
    "Explore time-based and categorical patterns in aircraft observations "
    "collected from OpenSky snapshots. All time-based analysis uses UTC."
)

if history_df.empty:

    st.info(
        "Historical observations are required before activity patterns "
        "can be calculated. Refresh the dashboard periodically to collect data."
    )

else:
    # Calculate activity patterns
    hourly_patterns = calculate_hour_of_day_patterns(history_df)
    weekday_patterns = calculate_day_of_week_patterns(history_df)
    country_patterns = calculate_origin_country_patterns(history_df)
    movement_patterns = calculate_movement_status_patterns(history_df)

    # --------------------------------------------------------
    # Automatic insights
    # --------------------------------------------------------

    st.subheader("Automatically Generated Insights")

    insights = generate_activity_insights(history_df)

    if insights:
        for insight in insights:
            st.markdown(f"- {insight}")
    else:
        st.info("No activity insights are available.")

    st.divider()

    # --------------------------------------------------------
    # Time-of-day analysis
    # --------------------------------------------------------

    st.subheader("Aircraft Activity by Time of Day")

    if not hourly_patterns.empty:

        hourly_chart = px.bar(
            hourly_patterns,
            x="hour_of_day",
            y="observation_count",
            title="Aircraft Observation Records by Hour (UTC)",
            labels={
                "hour_of_day": "Hour of Day (UTC)",
                "observation_count": "Observation Records",
            },
            hover_data=[
                "unique_aircraft",
                "average_aircraft_per_snapshot",
            ],
        )

        hourly_chart.update_xaxes(
            tickmode="linear",
            dtick=1,
        )

        st.plotly_chart(
            hourly_chart,
            use_container_width=True,
        )

        st.caption(
            "Observation records count how often aircraft appear in collected "
            "snapshots. They are not counts of individual flights."
        )

        st.dataframe(
            hourly_patterns,
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("No hourly observations are available.")

    st.divider()

    # --------------------------------------------------------
    # Day-of-week analysis
    # --------------------------------------------------------

    st.subheader("Aircraft Activity by Day of Week")

    if not weekday_patterns.empty:

        weekday_chart = px.bar(
            weekday_patterns,
            x="day_of_week",
            y="average_aircraft_per_day",
            title="Average Unique Aircraft Observed per Recorded Day",
            labels={
                "day_of_week": "Day of Week",
                "average_aircraft_per_day": "Average Unique Aircraft",
            },
            hover_data=[
                "observation_count",
                "unique_aircraft",
                "days_recorded",
            ],
        )

        st.plotly_chart(
            weekday_chart,
            use_container_width=True,
        )

        st.caption(
            "The average is calculated from the dates available in your "
            "historical dataset. It is not a forecast or a full-week "
            "airport traffic average."
        )

        st.dataframe(
            weekday_patterns,
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("No weekday observations are available.")

    st.divider()

    # --------------------------------------------------------
    # Origin-country analysis
    # --------------------------------------------------------

    st.subheader("Aircraft Observations by Reported Origin Country")

    if not country_patterns.empty:

        top_countries = country_patterns.head(10)

        country_chart = px.bar(
            top_countries.sort_values("observation_count"),
            x="observation_count",
            y="origin_country",
            orientation="h",
            title="Top 10 Reported Origin Countries",
            labels={
                "origin_country": "Reported Origin Country",
                "observation_count": "Observation Records",
            },
            hover_data=["unique_aircraft"],
        )

        st.plotly_chart(
            country_chart,
            use_container_width=True,
        )

        st.caption(
            "Origin country is the country reported in the OpenSky state "
            "vector. It does not necessarily identify the aircraft's "
            "immediately preceding airport."
        )

    else:
        st.info("No origin-country observations are available.")

    st.divider()

    # --------------------------------------------------------
    # Movement-status analysis
    # --------------------------------------------------------

    st.subheader("Recorded Aircraft Movement Status")

    if not movement_patterns.empty:

        status_chart = px.pie(
            movement_patterns,
            names="movement_status",
            values="observation_count",
            title="Distribution of Recorded Movement Status Observations",
            hole=0.4,
        )

        st.plotly_chart(
            status_chart,
            use_container_width=True,
        )

        st.dataframe(
            movement_patterns,
            use_container_width=True,
            hide_index=True,
        )

        st.caption(
            "Ground and Airborne represent recorded observation states. "
            "Unknown indicates that the status could not be determined "
            "from the available data."
        )

    else:
        st.info("No movement-status observations are available.")

    # --------------------------------------------------------
    # Export activity pattern data
    # --------------------------------------------------------

    st.divider()

    st.subheader("Export Activity Pattern Data")

    export_col1, export_col2 = st.columns(2)

    with export_col1:
        st.download_button(
            label="Download Hourly Patterns",
            data=hourly_patterns.to_csv(index=False).encode("utf-8"),
            file_name="bristol_hourly_activity_patterns.csv",
            mime="text/csv",
        )

    with export_col2:
        st.download_button(
            label="Download Weekday Patterns",
            data=weekday_patterns.to_csv(index=False).encode("utf-8"),
            file_name="bristol_weekday_activity_patterns.csv",
            mime="text/csv",
        )




# ============================================================
# BRISTOL AIRPORT FLIGHT RECORDS
# ============================================================

st.header("Bristol Airport Flight Records")

st.caption(
    "Flight records retrieved from OpenSky's airport arrival and "
    "departure endpoints. These records are separate from live "
    "aircraft observations."
)

today_utc = dt.datetime.now(dt.timezone.utc).date()
latest_available_date = today_utc - dt.timedelta(days=1)

selected_flight_date = st.date_input(
    "Select completed UTC date",
    value=latest_available_date,
    max_value=latest_available_date,
    key="airport_flight_date",
)

st.caption(
    "OpenSky processes flight records in a nightly batch. "
    "Recent records may not yet be available."
)

if st.button(
    "Fetch Bristol Airport Flight Records",
    key="fetch_airport_flight_records",
):
    try:
        with st.spinner(
            "Retrieving Bristol Airport arrival and departure records..."
        ):
            client = OpenSkyFlightClient()

            arrival_records = client.fetch_airport_flights(
                airport=AIRPORT_ICAO,
                selected_date=selected_flight_date,
                movement_type="arrival",
            )

            departure_records = client.fetch_airport_flights(
                airport=AIRPORT_ICAO,
                selected_date=selected_flight_date,
                movement_type="departure",
            )

            arrival_df = process_flight_records(
                arrival_records,
                AIRPORT_ICAO,
                "arrival",
            )

            departure_df = process_flight_records(
                departure_records,
                AIRPORT_ICAO,
                "departure",
            )

            new_flight_records = pd.concat(
                [arrival_df, departure_df],
                ignore_index=True,
            )

            if new_flight_records.empty:
                st.info(
                    "OpenSky returned no flight records for the selected "
                    "date. This does not prove that no flights operated."
                )
            else:
                save_airport_flight_records(new_flight_records)

                st.success(
                    f"Retrieved {len(arrival_df)} arrival records and "
                    f"{len(departure_df)} departure records."
                )

    except Exception as error:
        st.error(
            f"Unable to retrieve flight records: {error}"
        )


# ------------------------------------------------------------
# Load saved flight records
# ------------------------------------------------------------

flight_history_df = load_airport_flight_history()

if flight_history_df.empty:

    st.info(
        "No airport flight records have been saved yet. "
        "Select a completed date and fetch the records."
    )

else:
    # --------------------------------------------------------
    # Summary metrics
    # --------------------------------------------------------

    arrival_count = int(
        (
            flight_history_df["movement_type"] == "arrival"
        ).sum()
    )

    departure_count = int(
        (
            flight_history_df["movement_type"] == "departure"
        ).sum()
    )

    unique_flight_aircraft = flight_history_df["icao24"].nunique()

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Recorded Arrivals",
        f"{arrival_count:,}",
    )

    metric2.metric(
        "Recorded Departures",
        f"{departure_count:,}",
    )

    metric3.metric(
        "Unique Aircraft",
        f"{unique_flight_aircraft:,}",
    )

    # --------------------------------------------------------
    # Arrival and departure comparison
    # --------------------------------------------------------

    st.subheader("Recorded Airport Movements")

    movement_summary = (
        flight_history_df.groupby("movement_type")
        .size()
        .reset_index(name="flight_record_count")
    )

    movement_chart = px.bar(
        movement_summary,
        x="movement_type",
        y="flight_record_count",
        color="movement_type",
        title="Recorded Bristol Airport Arrivals and Departures",
        labels={
            "movement_type": "Movement Type",
            "flight_record_count": "Flight Records",
        },
    )

    st.plotly_chart(
        movement_chart,
        use_container_width=True,
    )

    # --------------------------------------------------------
    # Flight record table
    # --------------------------------------------------------

    st.subheader("Airport Flight Record History")

    display_columns = [
        "icao24",
        "callsign",
        "movement_type",
        "first_seen_utc",
        "last_seen_utc",
        "estimated_departure_airport",
        "estimated_arrival_airport",
        "estimated_elapsed_minutes",
    ]

    available_columns = [
        column
        for column in display_columns
        if column in flight_history_df.columns
    ]

    st.dataframe(
        flight_history_df[available_columns],
        use_container_width=True,
        hide_index=True,
    )

    # --------------------------------------------------------
    # Filter by movement type
    # --------------------------------------------------------

    st.subheader("Filter Airport Flight Records")

    selected_movement = st.selectbox(
        "Movement type",
        ["All", "arrival", "departure"],
        key="airport_movement_filter",
    )

    filtered_flights = flight_history_df.copy()

    if selected_movement != "All":
        filtered_flights = filtered_flights[
            filtered_flights["movement_type"] == selected_movement
        ]

    st.write(
        f"Displaying {len(filtered_flights):,} flight records."
    )

    st.dataframe(
        filtered_flights[available_columns],
        use_container_width=True,
        hide_index=True,
    )

    # --------------------------------------------------------
    # Download
    # --------------------------------------------------------

    st.download_button(
        label="Download Airport Flight Records",
        data=filtered_flights.to_csv(index=False).encode("utf-8"),
        file_name="bristol_airport_flight_records.csv",
        mime="text/csv",
    )

    with st.expander("Flight Records – Data Interpretation"):
        st.markdown(
            """
            - Arrival records are returned by the OpenSky airport-arrival
              endpoint using Bristol Airport's ICAO code.
            - Departure records are returned by the airport-departure endpoint.
            - First-seen and last-seen timestamps are OpenSky estimated
              flight timestamps, not independently verified runway times.
            - Estimated elapsed minutes are calculated from these timestamps.
            - Airport candidate counts provide context about the estimated
              airport identification.
            - Missing records do not prove that no flight operated.
            - This dashboard is an academic monitoring prototype, not an
              operational airport or air traffic control system.
            """
        )


# ==========================================
# Critical Event and Abnormal Observation Monitoring
# ==========================================

st.divider()

st.header("🚨 Critical Event and Abnormal Observation Monitoring")

st.caption(
    "Screening of selected aircraft transponder indicators "
    "and unusual data observations."
)

observation_df = detect_abnormal_observations(
    aircraft_df
)

if not aircraft_df.empty:

    # --------------------------------------
    # Observation Summary
    # --------------------------------------

    st.subheader("Observation Summary")

    total_observations = len(observation_df)

    if total_observations > 0:

        code_observations = observation_df[
            observation_df["observation_type"].isin([
                "Reported transponder code 7700",
                "Reported transponder code 7600",
            ])
        ]

        spi_observations = observation_df[
            observation_df["observation_type"]
            == "Special-purpose indicator reported"
        ]

        vertical_observations = observation_df[
            observation_df["observation_type"]
            == "Vertical-rate threshold exceeded"
        ]

        stale_observations = observation_df[
            observation_df["observation_type"]
            == "Potentially stale aircraft observation"
        ]

    else:

        code_observations = pd.DataFrame()
        spi_observations = pd.DataFrame()
        vertical_observations = pd.DataFrame()
        stale_observations = pd.DataFrame()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Observations for Review",
        total_observations,
    )

    col2.metric(
        "Transponder Code Records",
        len(code_observations),
    )

    col3.metric(
        "SPI Records",
        len(spi_observations),
    )

    col4.metric(
        "Other Unusual Records",
        len(vertical_observations) + len(stale_observations),
    )

    st.divider()

    # --------------------------------------
    # Observation Distribution
    # --------------------------------------

    st.subheader("Observation Categories")

    if not observation_df.empty:

        category_data = (
            observation_df["observation_type"]
            .value_counts()
            .reset_index()
        )

        category_data.columns = [
            "observation_type",
            "count",
        ]

        category_chart = px.bar(
            category_data,
            x="observation_type",
            y="count",
            text="count",
            title="Aircraft Observations Requiring Review",
            labels={
                "observation_type": "Observation Category",
                "count": "Number of Records",
            },
        )

        category_chart.update_layout(
            template="plotly_white",
            xaxis_tickangle=-25,
        )

        st.plotly_chart(
            category_chart,
            use_container_width=True,
        )

    else:

        st.success(
            "No observations matched the configured screening rules "
            "in the current snapshot."
        )

    st.divider()

    # --------------------------------------
    # Observation Details
    # --------------------------------------

    st.subheader("Observation Details")

    if not observation_df.empty:

        selected_category = st.selectbox(
            "Filter by observation category",
            options=[
                "All categories",
                *sorted(
                    observation_df["observation_type"].unique()
                ),
            ],
        )

        if selected_category == "All categories":

            displayed_observations = observation_df

        else:

            displayed_observations = observation_df[
                observation_df["observation_type"]
                == selected_category
            ]

        st.dataframe(
            displayed_observations,
            use_container_width=True,
            hide_index=True,
        )

        st.download_button(
            label="Download Observation Report",
            data=displayed_observations.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="aircraft_observation_report.csv",
            mime="text/csv",
        )

    else:

        st.info(
            "There are no matching aircraft observations "
            "to display for this snapshot."
        )

    st.divider()

    # --------------------------------------
    # Methodology and Limitations
    # --------------------------------------

    with st.expander("Monitoring Rules and Limitations"):

        st.markdown(
            """
            **Screening rules**

            - Transponder codes 7700 and 7600 are identified
              for further review.
            - An active SPI indicator is recorded as an
              observation requiring context.
            - Absolute vertical rates above 6,000 ft/min
              are flagged for review.
            - Observations older than 120 seconds are
              flagged as potentially stale.

            **Limitations**

            - These thresholds are exploratory project settings,
              not official aviation safety limits.
            - A transponder code or SPI flag does not independently
              confirm an emergency.
            - A stale observation does not establish an aircraft
              problem.
            - This academic dashboard is not an operational
              alerting or air traffic control system.
            """
        )

else:

    st.info(
        "Aircraft data is unavailable. Collect an OpenSky "
        "snapshot to begin observation monitoring."
    )


# ==========================================
# Data Quality Monitoring
# ==========================================

st.divider()

st.header("📁 Data Quality Monitoring")

st.caption(
    "Evaluate the completeness, validity, consistency "
    "and freshness of the collected OpenSky observations."
)

quality_report = generate_quality_report(
    aircraft_df,
    history_df,
)

if not aircraft_df.empty:

    # --------------------------------------
    # Dataset Overview
    # --------------------------------------

    st.subheader("Dataset Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Records",
        quality_report["total_records"],
    )

    col2.metric(
        "Dataset Columns",
        quality_report["total_columns"],
    )

    col3.metric(
        "Unique Aircraft",
        quality_report["unique_aircraft"],
    )

    col4.metric(
        "Average Field Completeness",
        f'{quality_report["overall_completeness"]:.2f}%',
    )

    st.caption(
        "Average field completeness is the mean of the "
        "non-missing percentages for the selected important fields."
    )

    st.divider()

    # --------------------------------------
    # Data Completeness
    # --------------------------------------

    st.subheader("Data Completeness")

    completeness_df = quality_report["completeness"]

    if not completeness_df.empty:

        completeness_chart = px.bar(
            completeness_df,
            x="completeness",
            y="column",
            orientation="h",
            text="completeness",
            title="Completeness Percentage by Field",
            labels={
                "completeness": "Completeness (%)",
                "column": "Data Field",
            },
        )

        completeness_chart.update_layout(
            template="plotly_white",
            xaxis_range=[0, 100],
            yaxis={"categoryorder": "total ascending"},
        )

        completeness_chart.update_traces(
            texttemplate="%{text:.1f}%",
            textposition="outside",
        )

        st.plotly_chart(
            completeness_chart,
            use_container_width=True,
        )

    else:
        st.info("No completeness information available.")

    st.divider()

    # --------------------------------------
    # Missing Values
    # --------------------------------------

    st.subheader("Missing Value Analysis")

    missing_df = quality_report["missing_values"]

    missing_df = missing_df[
        missing_df["missing"] > 0
    ]

    if not missing_df.empty:

        missing_chart = px.bar(
            missing_df,
            x="column",
            y="missing",
            text="missing",
            title="Missing Values by Data Field",
            labels={
                "column": "Data Field",
                "missing": "Missing Records",
            },
        )

        missing_chart.update_layout(
            template="plotly_white",
        )

        st.plotly_chart(
            missing_chart,
            use_container_width=True,
        )

        with st.expander("View Missing Value Details"):

            st.dataframe(
                missing_df,
                use_container_width=True,
                hide_index=True,
            )

    else:
        st.success("No missing values detected in the dataset.")

    st.divider()

    # --------------------------------------
    # Geographic Coordinate Validation
    # --------------------------------------

    st.subheader("Geographic Coordinate Validation")

    coordinate_data = quality_report["coordinates"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Valid Coordinates",
        coordinate_data["valid_coordinates"],
    )

    col2.metric(
        "Missing Coordinates",
        coordinate_data["missing_coordinates"],
    )

    col3.metric(
        "Invalid Coordinates",
        coordinate_data["invalid_coordinates"],
    )

    st.caption(
        "Valid geographic coordinates must have latitude "
        "between -90 and 90 and longitude between -180 and 180."
    )

    st.divider()

    # --------------------------------------
    # Duplicate Record Detection
    # --------------------------------------

    st.subheader("Duplicate Record Detection")

    duplicate_count = quality_report["duplicate_records"]

    col1, col2 = st.columns(2)

    col1.metric(
        "Duplicate Aircraft Records",
        duplicate_count,
    )

    col2.metric(
        "Unique Aircraft Identifiers",
        quality_report["unique_aircraft"],
    )

    st.caption(
        "Duplicate records are identified using ICAO24. "
        "Historical records are compared within the same snapshot."
    )

    st.divider()

    # --------------------------------------
    # Data Freshness
    # --------------------------------------

    st.subheader("Data Freshness")

    freshness = quality_report["freshness"]

    if freshness["latest_time"] is not None:

        col1, col2 = st.columns(2)

        col1.metric(
            "Latest Data Age",
            f'{freshness["age_minutes"]:.1f} minutes',
        )

        col2.metric(
            "Latest Timestamp (UTC)",
            freshness["latest_time"].strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        )

        st.caption(
            f"Timestamp source: {freshness['source']}"
        )

        st.info(
            "Data age is measured from the latest stored snapshot "
            "or file modification time. It does not guarantee that "
            "every aircraft observation is equally recent."
        )

    else:
        st.warning("Data freshness information is unavailable.")

    st.divider()

    # --------------------------------------
    # Full Quality Report
    # --------------------------------------

    with st.expander("View Complete Data Quality Report"):

        st.markdown("**Field completeness**")

        st.dataframe(
            quality_report["completeness"],
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("**Missing values**")

        st.dataframe(
            quality_report["missing_values"],
            use_container_width=True,
            hide_index=True,
        )

else:

    st.info(
        "No aircraft dataset is available for quality assessment. "
        "Use Refresh Aircraft Data to collect an OpenSky snapshot."
    )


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
