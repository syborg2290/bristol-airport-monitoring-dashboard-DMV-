"""
Bristol Airport Aircraft Movement Monitoring Dashboard

Main Streamlit application (upgraded UI).
Requires utils/ui_theme.py and assets/bristol_airport_logo.png.
"""

import datetime as dt
import subprocess
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from config.settings import (
    AIRPORT_IATA,
    AIRPORT_ICAO,
    AIRPORT_LATITUDE,
    AIRPORT_LONGITUDE,
    AIRPORT_NAME,
    APP_ICON,
    APP_LAYOUT,
    APP_TITLE,
)
from processing.flight_processing import (
    load_airport_flight_history,
    process_flight_records,
    save_airport_flight_records,
)
from services.flight_client import OpenSkyFlightClient
from utils.activity_patterns import (
    calculate_day_of_week_patterns,
    calculate_hour_of_day_patterns,
    calculate_movement_status_patterns,
    calculate_origin_country_patterns,
    generate_activity_insights,
)
from utils.dashboard_filters import (
    filter_aircraft_data,
    get_aircraft_details,
    get_filter_options,
)
from utils.data_quality import generate_quality_report
from utils.event_monitoring import detect_abnormal_observations
from utils.historical_analysis import (
    calculate_aircraft_activity,
    calculate_daily_observations,
    calculate_hourly_observations,
    filter_history_by_date_range,
    get_aircraft_timeline,
)
from utils.map_visualization import create_aircraft_map
from utils.traffic_analytics import (
    calculate_snapshot_counts,
    load_aircraft_history,
    prepare_traffic_history,
)
from utils.ui_theme import (
    get_page_icon,
    inject_theme,
    render_header,
    section_header,
    setup_sidebar_logo,
    style_figure,
)

# ==========================================
# Paths
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = Path("data/processed/current_aircraft.csv")
HISTORY_FILE = Path("data/processed/aircraft_history.csv")
LOGO_FILE = BASE_DIR / "assets" / "bristol_airport_logo.png"

# ==========================================
# Page configuration and theme
# ==========================================

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=get_page_icon(LOGO_FILE, APP_ICON),
    layout=APP_LAYOUT,
    initial_sidebar_state="expanded",
)

inject_theme()
setup_sidebar_logo(LOGO_FILE)


def show_chart(fig, height=None):
    """Apply the shared chart style and render a Plotly figure."""
    style_figure(fig, height)
    st.plotly_chart(fig, use_container_width=True)


# ==========================================
# Data loading and collection
# ==========================================

def load_aircraft_data():
    """Load the latest processed aircraft snapshot."""
    if not DATA_FILE.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(DATA_FILE)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        st.error(f"Could not read aircraft data: {error}")
    except OSError as error:
        st.error(f"Could not access aircraft data file: {error}")

    return pd.DataFrame()


def refresh_aircraft_data():
    """Refresh current aircraft data and archive a historical snapshot."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "scripts.collect_aircraft"],
            cwd=BASE_DIR,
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
    except Exception as error:
        st.error(f"Unable to refresh aircraft data: {error}")

    return False


def get_last_collection_time():
    if not HISTORY_FILE.exists():
        return None
    return pd.Timestamp(HISTORY_FILE.stat().st_mtime, unit="s", tz="UTC")


def numeric_series(df, column):
    if column in df.columns:
        return pd.to_numeric(df[column], errors="coerce").dropna()
    return pd.Series(dtype=float)


aircraft_df = load_aircraft_data()
history_df = prepare_traffic_history(load_aircraft_history())
filter_options = get_filter_options(aircraft_df)

# ==========================================
# Sidebar
# ==========================================

with st.sidebar:
    st.caption("Aircraft Monitoring System")

    last_collection = get_last_collection_time()
    if last_collection is not None:
        st.caption(
            "Last archived collection: "
            f"{last_collection.strftime('%Y-%m-%d %H:%M:%S UTC')}"
        )
    else:
        st.caption("No historical collection is available yet.")

    if st.button("🔄 Refresh Aircraft Data", use_container_width=True):
        with st.spinner("Fetching aircraft observations..."):
            if refresh_aircraft_data():
                st.rerun()

    st.divider()
    st.subheader("Filter Aircraft")

    with st.expander("Filters", expanded=True):
        if st.button(
            "Reset Aircraft Filters",
            use_container_width=True,
            key="reset_aircraft_filters",
        ):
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
        altitude_values = numeric_series(aircraft_df, "altitude_ft")
        if not altitude_values.empty:
            low, high = float(altitude_values.min()), float(altitude_values.max())
            if low < high:
                altitude_range = st.slider(
                    "Altitude Range (ft)",
                    min_value=low,
                    max_value=high,
                    value=(low, high),
                    step=100.0,
                    key="aircraft_altitude_filter",
                )

        speed_range = None
        speed_values = numeric_series(aircraft_df, "speed_knots")
        if not speed_values.empty:
            low, high = float(speed_values.min()), float(speed_values.max())
            if low < high:
                speed_range = st.slider(
                    "Speed Range (knots)",
                    min_value=low,
                    max_value=high,
                    value=(low, high),
                    step=5.0,
                    key="aircraft_speed_filter",
                )

    filtered_aircraft_df = filter_aircraft_data(
        aircraft_df=aircraft_df,
        search_query=search_query,
        movement_statuses=selected_statuses,
        origin_countries=selected_countries,
        altitude_range=altitude_range,
        speed_range=speed_range,
    )
    filtered_aircraft_count = len(filtered_aircraft_df)

    st.caption(
        f"Showing {filtered_aircraft_count:,} of "
        f"{len(aircraft_df):,} aircraft observations."
    )

    st.divider()
    st.subheader("Airport Information")
    st.write(f"**Airport:** {AIRPORT_NAME}")
    st.write(f"**ICAO:** {AIRPORT_ICAO}")
    st.write(f"**IATA:** {AIRPORT_IATA}")
    st.write(f"**Coordinates:** {AIRPORT_LATITUDE}, {AIRPORT_LONGITUDE}")

    st.divider()
    st.subheader("Data Source")
    st.write("OpenSky Network API")
    if not aircraft_df.empty:
        st.success("Aircraft dataset available")
    else:
        st.warning("No processed dataset available")

    st.info(
        "Academic decision-support prototype. "
        "Not an operational air traffic control system."
    )

# ==========================================
# Header
# ==========================================

render_header(
    "Aircraft Operations Dashboard",
    "Aircraft movement monitoring, traffic analytics "
    "and critical observation analysis.",
    LOGO_FILE,
    data_available=not aircraft_df.empty,
)

# ==========================================
# KPI metrics
# ==========================================

if not filtered_aircraft_df.empty and "movement_status" in filtered_aircraft_df:
    status_counts = filtered_aircraft_df["movement_status"].value_counts()
    airborne_aircraft = int(status_counts.get("Airborne", 0))
    ground_aircraft = int(status_counts.get("Ground", 0))
else:
    airborne_aircraft = 0
    ground_aircraft = 0

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Filtered Aircraft",
    filtered_aircraft_count,
    help="Aircraft matching the selected filters.",
)
col2.metric("Airborne Aircraft", airborne_aircraft)
col3.metric("Ground Aircraft", ground_aircraft)
col4.metric(
    "Total Dataset",
    len(aircraft_df),
    help="Total aircraft records before filtering.",
)

# ==========================================
# Dashboard tabs
# ==========================================

(tab_map, tab_traffic, tab_history, tab_patterns, tab_flights, tab_critical, tab_quality) = st.tabs([
    "🗺️ Live Map",
    "📊 Traffic",
    "🕒 History",
    "📈 Patterns",
    "🛫 Flight Records",
    "🚨 Critical Events",
    "📁 Data Quality",
])

with tab_map:

    # ==========================================
    # Map
    # ==========================================

    section_header(
        "🗺️ Aircraft Geographical Distribution",
        f"Displaying {filtered_aircraft_count} of {len(aircraft_df)} aircraft records.",
    )

    if filtered_aircraft_df.empty:
        st.info(
            "No aircraft match the selected filters. "
            "Adjust or reset the filters to display aircraft."
        )
    else:
        try:
            st.pydeck_chart(
                create_aircraft_map(filtered_aircraft_df),
                use_container_width=True,
            )
        except Exception as error:
            st.error(f"Unable to render the aircraft map: {error}")

    # ==========================================
    # Interactive aircraft explorer
    # ==========================================

    section_header(
        "Interactive Aircraft Explorer",
        "Search and inspect aircraft observations matching your selected filters.",
    )

    if filtered_aircraft_df.empty:
        st.info("No aircraft are available to explore.")

    elif "icao24" not in filtered_aircraft_df.columns:
        st.warning("The aircraft dataset does not contain ICAO24 identifiers.")

    else:
        if "movement_status" in filtered_aircraft_df.columns:
            airborne_count = int((filtered_aircraft_df["movement_status"] == "Airborne").sum())
            ground_count = int((filtered_aircraft_df["movement_status"] == "Ground").sum())
        else:
            airborne_count = ground_count = 0

        e1, e2, e3 = st.columns(3)
        e1.metric("Filtered Aircraft", f"{filtered_aircraft_df['icao24'].nunique():,}")
        e2.metric("Airborne Observations", f"{airborne_count:,}")
        e3.metric("Ground Observations", f"{ground_count:,}")

        aircraft_ids = sorted(
            filtered_aircraft_df["icao24"].dropna().astype(str).unique().tolist()
        )

        selected_aircraft = st.selectbox(
            "Select an aircraft to inspect",
            options=aircraft_ids,
            key="explorer_selected_aircraft",
        )

        selected_details = get_aircraft_details(filtered_aircraft_df, selected_aircraft)

        if selected_details is not None:
            st.subheader("Selected Aircraft Details")

            d1, d2, d3 = st.columns(3)
            d1.metric("ICAO24", str(selected_details.get("icao24", "Unknown")))
            d2.metric("Callsign", str(selected_details.get("callsign", "Unknown")))
            d3.metric("Movement Status", str(selected_details.get("movement_status", "Unknown")))

            d4, d5, d6 = st.columns(3)
            d4.metric("Origin Country", str(selected_details.get("origin_country", "Unknown")))

            altitude = selected_details.get("altitude_ft")
            d5.metric("Altitude", f"{altitude:,.0f} ft" if pd.notna(altitude) else "Unknown")

            speed = selected_details.get("speed_knots")
            d6.metric("Speed", f"{speed:,.1f} knots" if pd.notna(speed) else "Unknown")

            st.subheader("Selected Aircraft Historical Observations")
            explorer_timeline = get_aircraft_timeline(history_df, selected_aircraft)

            if explorer_timeline.empty:
                st.info("No historical observations are available for this aircraft.")
            else:
                timeline_columns = [
                    c
                    for c in [
                        "snapshot_time",
                        "callsign",
                        "movement_status",
                        "altitude_ft",
                        "speed_knots",
                        "origin_country",
                    ]
                    if c in explorer_timeline.columns
                ]
                st.dataframe(
                    explorer_timeline[timeline_columns],
                    use_container_width=True,
                    hide_index=True,
                )

                if (
                    "altitude_ft" in explorer_timeline.columns
                    and explorer_timeline["altitude_ft"].notna().any()
                ):
                    show_chart(
                        px.line(
                            explorer_timeline,
                            x="snapshot_time",
                            y="altitude_ft",
                            markers=True,
                            title=f"Recorded Altitude History – {selected_aircraft}",
                            labels={
                                "snapshot_time": "Observation Time (UTC)",
                                "altitude_ft": "Altitude (ft)",
                            },
                        )
                    )

        st.download_button(
            label="Download Filtered Aircraft Data",
            data=filtered_aircraft_df.to_csv(index=False).encode("utf-8"),
            file_name="bristol_filtered_aircraft.csv",
            mime="text/csv",
        )

    # ==========================================
    # Aircraft record details
    # ==========================================

    section_header("Aircraft Record Details")

    if not filtered_aircraft_df.empty:
        record_options = {}

        for index, row in filtered_aircraft_df.iterrows():
            callsign = str(row.get("callsign", "")).strip()
            icao24 = str(row.get("icao24", "")).strip()
            label = f"{callsign or 'Unknown'} | {icao24} | Record {index}"
            record_options[label] = index

        selected_label = st.selectbox(
            "Select an aircraft record",
            options=list(record_options.keys()),
            key="record_selected_aircraft",
        )
        record = filtered_aircraft_df.loc[record_options[selected_label]]

        r1, r2, r3 = st.columns(3)
        r1.metric("Callsign", str(record.get("callsign", "Unknown")).strip() or "Unknown")
        r2.metric("ICAO24", str(record.get("icao24", "Unknown")))
        r3.metric("Movement Status", str(record.get("movement_status", "Unknown")))

        r4, r5, r6 = st.columns(3)
        r4.metric(
            "Altitude",
            f"{record['altitude_ft']:.0f} ft"
            if pd.notna(record.get("altitude_ft"))
            else "Unavailable",
        )
        r5.metric(
            "Speed",
            f"{record['speed_knots']:.1f} knots"
            if pd.notna(record.get("speed_knots"))
            else "Unavailable",
        )
        r6.metric(
            "Direction",
            f"{record['true_track']:.1f}°"
            if pd.notna(record.get("true_track"))
            else "Unavailable",
        )

        with st.expander("View complete aircraft record"):
            st.dataframe(record.to_frame(name="Value"), use_container_width=True)
    else:
        st.info("No aircraft details available for the current filters.")


with tab_traffic:

    # ==========================================
    # Traffic analytics
    # ==========================================

    section_header(
        "📊 Traffic Analytics",
        "Analysis of aircraft observations collected from "
        "successive OpenSky Network snapshots.",
    )

    if not history_df.empty:
        snapshot_counts = calculate_snapshot_counts(history_df)

        t1, t2, t3 = st.columns(3)
        t1.metric("Collected Snapshots", len(snapshot_counts))
        t2.metric("Total Observations", len(history_df))
        t3.metric(
            "Unique Aircraft Observed",
            history_df["icao24"].nunique() if "icao24" in history_df.columns else 0,
        )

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
            trend_chart.update_layout(hovermode="x unified")
            show_chart(trend_chart)
            st.caption(
                "Each point represents the number of unique aircraft "
                "observed in one collected snapshot."
            )

        left, right = st.columns(2)

        with left:
            st.subheader("Movement Status Distribution")
            if "movement_status" in history_df.columns:
                status_data = (
                    history_df["movement_status"].fillna("Unknown").value_counts().reset_index()
                )
                status_data.columns = ["movement_status", "observations"]
                show_chart(
                    px.pie(
                        status_data,
                        names="movement_status",
                        values="observations",
                        hole=0.4,
                        title="Ground vs Airborne Observations",
                    )
                )
            else:
                st.info("Movement status information is unavailable.")

        with right:
            st.subheader("Aircraft Origin Countries")
            if "origin_country" in history_df.columns:
                country_data = (
                    history_df["origin_country"]
                    .fillna("Unknown")
                    .value_counts()
                    .head(10)
                    .reset_index()
                )
                country_data.columns = ["origin_country", "observations"]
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
                country_chart.update_layout(yaxis={"categoryorder": "total ascending"})
                show_chart(country_chart)
            else:
                st.info("Origin country information is unavailable.")

        st.subheader("Aircraft Altitude Distribution")
        if "altitude_ft" in history_df.columns:
            altitude_data = history_df.dropna(subset=["altitude_ft"])
            if not altitude_data.empty:
                show_chart(
                    px.histogram(
                        altitude_data,
                        x="altitude_ft",
                        nbins=30,
                        title="Distribution of Reported Aircraft Altitudes",
                        labels={"altitude_ft": "Altitude (feet)", "count": "Observations"},
                    )
                )
            else:
                st.info("No valid altitude observations available.")
        else:
            st.info("Altitude information is unavailable.")

        st.subheader("Aircraft Speed Distribution")
        if "speed_knots" in history_df.columns:
            speed_data = history_df.dropna(subset=["speed_knots"])
            if not speed_data.empty:
                show_chart(
                    px.histogram(
                        speed_data,
                        x="speed_knots",
                        nbins=30,
                        title="Distribution of Reported Aircraft Speeds",
                        labels={"speed_knots": "Speed (knots)", "count": "Observations"},
                    )
                )
            else:
                st.info("No valid speed observations available.")
        else:
            st.info("Speed information is unavailable.")

        with st.expander("View Historical Aircraft Observations"):
            st.dataframe(
                history_df.sort_values("snapshot_time", ascending=False),
                use_container_width=True,
                hide_index=True,
            )
    else:
        st.info(
            "Historical traffic data is not available yet. Use Refresh Aircraft "
            "Data in the sidebar to start building traffic analytics."
        )


with tab_history:

    # ==========================================
    # Historical aircraft activity analysis
    # ==========================================

    section_header(
        "Historical Aircraft Activity Analysis",
        "Explore aircraft observations collected from OpenSky snapshots. "
        "These records do not independently confirm airport arrivals or departures.",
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
                    history_df, start_date, end_date
                )

                if filtered_history.empty:
                    st.warning("No aircraft observations were found for this date range.")

                else:
                    aircraft_activity = calculate_aircraft_activity(filtered_history)

                    m1, m2, m3 = st.columns(3)
                    m1.metric("Aircraft Observations", f"{len(filtered_history):,}")
                    m2.metric("Unique Aircraft", f"{filtered_history['icao24'].nunique():,}")
                    m3.metric(
                        "Aircraft with Repeated Observations",
                        int((aircraft_activity["snapshot_count"] > 1).sum()),
                    )

                    st.caption(
                        f"Observation period: {filtered_history['snapshot_time'].min()} "
                        f"to {filtered_history['snapshot_time'].max()}"
                    )

                    st.subheader("Daily Aircraft Observation Trend")
                    daily_data = calculate_daily_observations(filtered_history)
                    if not daily_data.empty:
                        show_chart(
                            px.line(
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
                        )

                    st.subheader("Hourly Aircraft Observation Trend")
                    hourly_data = calculate_hourly_observations(filtered_history)
                    if not hourly_data.empty:
                        show_chart(
                            px.bar(
                                hourly_data,
                                x="observation_hour",
                                y="observed_aircraft_count",
                                title="Unique Aircraft Observed per Hour",
                                labels={
                                    "observation_hour": "Hour (UTC)",
                                    "observed_aircraft_count": "Unique Aircraft",
                                },
                            )
                        )

                    st.subheader("Most Frequently Observed Aircraft")
                    if not aircraft_activity.empty:
                        show_chart(
                            px.bar(
                                aircraft_activity.head(10).sort_values("snapshot_count"),
                                x="snapshot_count",
                                y="icao24",
                                orientation="h",
                                title="Top 10 Aircraft by Snapshot Count",
                                labels={
                                    "snapshot_count": "Number of Snapshots",
                                    "icao24": "Aircraft ICAO24",
                                },
                            )
                        )

                        st.dataframe(
                            aircraft_activity, use_container_width=True, hide_index=True
                        )

                        st.subheader("Individual Aircraft Observation Timeline")
                        history_aircraft = st.selectbox(
                            "Select an aircraft",
                            options=aircraft_activity["icao24"].tolist(),
                            key="historical_selected_aircraft",
                        )
                        history_timeline = get_aircraft_timeline(
                            filtered_history, history_aircraft
                        )

                        if not history_timeline.empty:
                            st.write(f"Observation history for **{history_aircraft}**")

                            display_columns = [
                                c
                                for c in [
                                    "snapshot_time",
                                    "callsign",
                                    "origin_country",
                                    "movement_status",
                                    "altitude_ft",
                                    "speed_knots",
                                ]
                                if c in history_timeline.columns
                            ]
                            st.dataframe(
                                history_timeline[display_columns],
                                use_container_width=True,
                                hide_index=True,
                            )

                            if (
                                "altitude_ft" in history_timeline.columns
                                and history_timeline["altitude_ft"].notna().any()
                            ):
                                show_chart(
                                    px.scatter(
                                        history_timeline,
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
                                )

                    st.download_button(
                        label="Download Historical Analysis CSV",
                        data=filtered_history.to_csv(index=False).encode("utf-8"),
                        file_name="bristol_aircraft_historical_observations.csv",
                        mime="text/csv",
                    )

                    with st.expander("Historical Analysis – Methodology and Limitations"):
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


with tab_patterns:

    # ==========================================
    # Airport activity patterns and insights
    # ==========================================

    section_header(
        "Airport Activity Patterns and Insights",
        "Explore time-based and categorical patterns in aircraft observations "
        "collected from OpenSky snapshots. All time-based analysis uses UTC.",
    )

    if history_df.empty:
        st.info(
            "Historical observations are required before activity patterns "
            "can be calculated. Refresh the dashboard periodically to collect data."
        )

    else:
        hourly_patterns = calculate_hour_of_day_patterns(history_df)
        weekday_patterns = calculate_day_of_week_patterns(history_df)
        country_patterns = calculate_origin_country_patterns(history_df)
        movement_patterns = calculate_movement_status_patterns(history_df)

        st.subheader("Automatically Generated Insights")
        insights = generate_activity_insights(history_df)
        if insights:
            for insight in insights:
                st.markdown(f"- {insight}")
        else:
            st.info("No activity insights are available.")

        st.subheader("Aircraft Activity by Time of Day")
        if not hourly_patterns.empty:
            hour_chart = px.bar(
                hourly_patterns,
                x="hour_of_day",
                y="observation_count",
                title="Aircraft Observation Records by Hour (UTC)",
                labels={
                    "hour_of_day": "Hour of Day (UTC)",
                    "observation_count": "Observation Records",
                },
                hover_data=["unique_aircraft", "average_aircraft_per_snapshot"],
            )
            hour_chart.update_xaxes(tickmode="linear", dtick=1)
            show_chart(hour_chart)
            st.caption(
                "Observation records count how often aircraft appear in collected "
                "snapshots. They are not counts of individual flights."
            )
            st.dataframe(hourly_patterns, use_container_width=True, hide_index=True)
        else:
            st.info("No hourly observations are available.")

        st.subheader("Aircraft Activity by Day of Week")
        if not weekday_patterns.empty:
            show_chart(
                px.bar(
                    weekday_patterns,
                    x="day_of_week",
                    y="average_aircraft_per_day",
                    title="Average Unique Aircraft Observed per Recorded Day",
                    labels={
                        "day_of_week": "Day of Week",
                        "average_aircraft_per_day": "Average Unique Aircraft",
                    },
                    hover_data=["observation_count", "unique_aircraft", "days_recorded"],
                )
            )
            st.caption(
                "The average is calculated from the dates available in your "
                "historical dataset. It is not a forecast or a full-week "
                "airport traffic average."
            )
            st.dataframe(weekday_patterns, use_container_width=True, hide_index=True)
        else:
            st.info("No weekday observations are available.")

        st.subheader("Aircraft Observations by Reported Origin Country")
        if not country_patterns.empty:
            show_chart(
                px.bar(
                    country_patterns.head(10).sort_values("observation_count"),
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
            )
            st.caption(
                "Origin country is the country reported in the OpenSky state "
                "vector. It does not necessarily identify the aircraft's "
                "immediately preceding airport."
            )
        else:
            st.info("No origin-country observations are available.")

        st.subheader("Recorded Aircraft Movement Status")
        if not movement_patterns.empty:
            show_chart(
                px.pie(
                    movement_patterns,
                    names="movement_status",
                    values="observation_count",
                    title="Distribution of Recorded Movement Status Observations",
                    hole=0.4,
                )
            )
            st.dataframe(movement_patterns, use_container_width=True, hide_index=True)
            st.caption(
                "Ground and Airborne represent recorded observation states. "
                "Unknown indicates that the status could not be determined "
                "from the available data."
            )
        else:
            st.info("No movement-status observations are available.")

        st.subheader("Export Activity Pattern Data")
        x1, x2 = st.columns(2)
        with x1:
            st.download_button(
                label="Download Hourly Patterns",
                data=hourly_patterns.to_csv(index=False).encode("utf-8"),
                file_name="bristol_hourly_activity_patterns.csv",
                mime="text/csv",
            )
        with x2:
            st.download_button(
                label="Download Weekday Patterns",
                data=weekday_patterns.to_csv(index=False).encode("utf-8"),
                file_name="bristol_weekday_activity_patterns.csv",
                mime="text/csv",
            )


with tab_flights:

    # ==========================================
    # Bristol Airport flight records
    # ==========================================

    section_header(
        "Bristol Airport Flight Records",
        "Flight records retrieved from OpenSky's airport arrival and departure "
        "endpoints. These records are separate from live aircraft observations.",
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

    if st.button("Fetch Bristol Airport Flight Records", key="fetch_airport_flight_records"):
        try:
            with st.spinner("Retrieving Bristol Airport arrival and departure records..."):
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

                arrival_df = process_flight_records(arrival_records, AIRPORT_ICAO, "arrival")
                departure_df = process_flight_records(
                    departure_records, AIRPORT_ICAO, "departure"
                )

                new_flight_records = pd.concat([arrival_df, departure_df], ignore_index=True)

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
            st.error(f"Unable to retrieve flight records: {error}")

    flight_history_df = load_airport_flight_history()

    if flight_history_df.empty:
        st.info(
            "No airport flight records have been saved yet. "
            "Select a completed date and fetch the records."
        )

    else:
        arrival_count = int((flight_history_df["movement_type"] == "arrival").sum())
        departure_count = int((flight_history_df["movement_type"] == "departure").sum())

        f1, f2, f3 = st.columns(3)
        f1.metric("Recorded Arrivals", f"{arrival_count:,}")
        f2.metric("Recorded Departures", f"{departure_count:,}")
        f3.metric("Unique Aircraft", f"{flight_history_df['icao24'].nunique():,}")

        st.subheader("Recorded Airport Movements")
        movement_summary = (
            flight_history_df.groupby("movement_type")
            .size()
            .reset_index(name="flight_record_count")
        )
        show_chart(
            px.bar(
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
        )

        flight_columns = [
            c
            for c in [
                "icao24",
                "callsign",
                "movement_type",
                "first_seen_utc",
                "last_seen_utc",
                "estimated_departure_airport",
                "estimated_arrival_airport",
                "estimated_elapsed_minutes",
            ]
            if c in flight_history_df.columns
        ]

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

        st.write(f"Displaying {len(filtered_flights):,} flight records.")
        st.dataframe(
            filtered_flights[flight_columns],
            use_container_width=True,
            hide_index=True,
        )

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


with tab_critical:

    # ==========================================
    # Critical event and abnormal observation monitoring
    # ==========================================

    section_header(
        "🚨 Critical Event and Abnormal Observation Monitoring",
        "Screening of selected aircraft transponder indicators "
        "and unusual data observations.",
        critical=True,
    )

    observation_df = detect_abnormal_observations(aircraft_df)

    if not aircraft_df.empty:
        total_observations = len(observation_df)

        if total_observations > 0:
            types = observation_df["observation_type"]
            code_observations = observation_df[
                types.isin(
                    [
                        "Reported transponder code 7700",
                        "Reported transponder code 7600",
                    ]
                )
            ]
            spi_observations = observation_df[
                types == "Special-purpose indicator reported"
            ]
            vertical_observations = observation_df[
                types == "Vertical-rate threshold exceeded"
            ]
            stale_observations = observation_df[
                types == "Potentially stale aircraft observation"
            ]
        else:
            code_observations = spi_observations = pd.DataFrame()
            vertical_observations = stale_observations = pd.DataFrame()

        st.subheader("Observation Summary")
        o1, o2, o3, o4 = st.columns(4)
        o1.metric("Observations for Review", total_observations)
        o2.metric("Transponder Code Records", len(code_observations))
        o3.metric("SPI Records", len(spi_observations))
        o4.metric(
            "Other Unusual Records",
            len(vertical_observations) + len(stale_observations),
        )

        st.subheader("Observation Categories")
        if not observation_df.empty:
            category_data = observation_df["observation_type"].value_counts().reset_index()
            category_data.columns = ["observation_type", "count"]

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
            category_chart.update_layout(xaxis_tickangle=-25)
            show_chart(category_chart)
        else:
            st.success(
                "No observations matched the configured screening rules "
                "in the current snapshot."
            )

        st.subheader("Observation Details")
        if not observation_df.empty:
            selected_category = st.selectbox(
                "Filter by observation category",
                options=[
                    "All categories",
                    *sorted(observation_df["observation_type"].unique()),
                ],
            )

            if selected_category == "All categories":
                displayed_observations = observation_df
            else:
                displayed_observations = observation_df[
                    observation_df["observation_type"] == selected_category
                ]

            st.dataframe(
                displayed_observations, use_container_width=True, hide_index=True
            )
            st.download_button(
                label="Download Observation Report",
                data=displayed_observations.to_csv(index=False).encode("utf-8"),
                file_name="aircraft_observation_report.csv",
                mime="text/csv",
            )
        else:
            st.info(
                "There are no matching aircraft observations "
                "to display for this snapshot."
            )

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


with tab_quality:

    # ==========================================
    # Data quality monitoring
    # ==========================================

    section_header(
        "📁 Data Quality Monitoring",
        "Evaluate the completeness, validity, consistency "
        "and freshness of the collected OpenSky observations.",
    )

    quality_report = generate_quality_report(aircraft_df, history_df)

    if not aircraft_df.empty:
        st.subheader("Dataset Overview")
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("Total Records", quality_report["total_records"])
        q2.metric("Dataset Columns", quality_report["total_columns"])
        q3.metric("Unique Aircraft", quality_report["unique_aircraft"])
        q4.metric(
            "Average Field Completeness",
            f'{quality_report["overall_completeness"]:.2f}%',
        )
        st.caption(
            "Average field completeness is the mean of the "
            "non-missing percentages for the selected important fields."
        )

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
                labels={"completeness": "Completeness (%)", "column": "Data Field"},
            )
            completeness_chart.update_layout(
                xaxis_range=[0, 100],
                yaxis={"categoryorder": "total ascending"},
            )
            completeness_chart.update_traces(
                texttemplate="%{text:.1f}%", textposition="outside"
            )
            show_chart(completeness_chart)
        else:
            st.info("No completeness information available.")

        st.subheader("Missing Value Analysis")
        missing_df = quality_report["missing_values"]
        missing_df = missing_df[missing_df["missing"] > 0]

        if not missing_df.empty:
            show_chart(
                px.bar(
                    missing_df,
                    x="column",
                    y="missing",
                    text="missing",
                    title="Missing Values by Data Field",
                    labels={"column": "Data Field", "missing": "Missing Records"},
                )
            )
            with st.expander("View Missing Value Details"):
                st.dataframe(missing_df, use_container_width=True, hide_index=True)
        else:
            st.success("No missing values detected in the dataset.")

        st.subheader("Geographic Coordinate Validation")
        coordinate_data = quality_report["coordinates"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Valid Coordinates", coordinate_data["valid_coordinates"])
        c2.metric("Missing Coordinates", coordinate_data["missing_coordinates"])
        c3.metric("Invalid Coordinates", coordinate_data["invalid_coordinates"])
        st.caption(
            "Valid geographic coordinates must have latitude "
            "between -90 and 90 and longitude between -180 and 180."
        )

        st.subheader("Duplicate Record Detection")
        dup1, dup2 = st.columns(2)
        dup1.metric("Duplicate Aircraft Records", quality_report["duplicate_records"])
        dup2.metric("Unique Aircraft Identifiers", quality_report["unique_aircraft"])
        st.caption(
            "Duplicate records are identified using ICAO24. "
            "Historical records are compared within the same snapshot."
        )

        st.subheader("Data Freshness")
        freshness = quality_report["freshness"]

        if freshness["latest_time"] is not None:
            fr1, fr2 = st.columns(2)
            fr1.metric("Latest Data Age", f'{freshness["age_minutes"]:.1f} minutes')
            fr2.metric(
                "Latest Timestamp (UTC)",
                freshness["latest_time"].strftime("%Y-%m-%d %H:%M:%S"),
            )
            st.caption(f"Timestamp source: {freshness['source']}")
            st.info(
                "Data age is measured from the latest stored snapshot "
                "or file modification time. It does not guarantee that "
                "every aircraft observation is equally recent."
            )
        else:
            st.warning("Data freshness information is unavailable.")

        with st.expander("View Complete Data Quality Report"):
            st.markdown("**Field completeness**")
            st.dataframe(
                quality_report["completeness"], use_container_width=True, hide_index=True
            )
            st.markdown("**Missing values**")
            st.dataframe(
                quality_report["missing_values"], use_container_width=True, hide_index=True
            )
    else:
        st.info(
            "No aircraft dataset is available for quality assessment. "
            "Use Refresh Aircraft Data to collect an OpenSky snapshot."
        )

    # ==========================================
    # Dataset preview and footer
    # ==========================================

    with st.expander("View Aircraft Dataset"):
        if not aircraft_df.empty:
            st.dataframe(aircraft_df, use_container_width=True, hide_index=True)
        else:
            st.info("No aircraft records available.")


st.divider()
st.caption(
    "Bristol Airport Aircraft Movement Monitoring Dashboard "
    "| Data source: OpenSky Network API | Academic project – 2026/2027"
)