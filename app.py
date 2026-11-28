
"""
Bristol Airport Aircraft Movement Monitoring Dashboard

Main Streamlit application.
"""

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
    st.warning("Demo mode – API not connected")

# ==========================================
# KPI Metrics
# ==========================================

st.subheader("Aircraft Statistics")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    label="Aircraft Detected",
    value="--",
    help="Awaiting OpenSky API integration.",
)

col2.metric(
    label="Airborne Aircraft",
    value="--",
)

col3.metric(
    label="Ground Aircraft",
    value="--",
)

col4.metric(
    label="Potential Indicators",
    value="--",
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
# Initial Map Placeholder
# ==========================================

st.subheader("Aircraft Geographical Distribution")

st.info(
    "The interactive aircraft map will be implemented "
    "after connecting the OpenSky Network API."
)

st.divider()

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
