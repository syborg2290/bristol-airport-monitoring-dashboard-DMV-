
"""
Central application settings for Bristol Airport Dashboard.
Supports local .env and Streamlit Cloud Secrets.
"""

import os
import streamlit as st
from dotenv import load_dotenv

# Load local .env variables
load_dotenv()


def get_setting(key, default=None):
    """
    Read configuration from Streamlit secrets first,
    then fall back to local environment variables.
    """

    try:
        value = st.secrets.get(key)

        if value is not None:
            return value

    except (FileNotFoundError, KeyError):
        pass

    return os.getenv(key, default)


# ==========================================
# Application Configuration
# ==========================================

APP_TITLE = "Bristol Airport Aircraft Monitoring"
APP_ICON = "✈️"
APP_LAYOUT = "wide"


# ==========================================
# Airport Configuration
# ==========================================

AIRPORT_NAME = "Bristol Airport"
AIRPORT_ICAO = "EGGD"
AIRPORT_IATA = "BRS"

AIRPORT_LATITUDE = 51.3827
AIRPORT_LONGITUDE = -2.7191


# ==========================================
# OpenSky API Configuration
# ==========================================

OPENSKY_BASE_URL = "https://opensky-network.org/api"

OPENSKY_TOKEN_URL = (
    "https://auth.opensky-network.org/"
    "auth/realms/opensky-network/"
    "protocol/openid-connect/token"
)

OPENSKY_CLIENT_ID = get_setting("OPENSKY_CLIENT_ID")
OPENSKY_CLIENT_SECRET = get_setting("OPENSKY_CLIENT_SECRET")


# ==========================================
# Geographic Monitoring Area
# ==========================================

LATITUDE_MIN = 50.80
LATITUDE_MAX = 51.90

LONGITUDE_MIN = -3.50
LONGITUDE_MAX = -1.50


# ==========================================
# API Settings
# ==========================================

OPENSKY_TIMEOUT = 30
OPENSKY_EXTENDED = 1


# ==========================================
# Database Configuration
# ==========================================

DATABASE_URL = get_setting("DATABASE_URL")


# ==========================================
# Dashboard Configuration
# ==========================================

DEFAULT_REFRESH_SECONDS = 60
MAX_AIRCRAFT_DISPLAY = 500
