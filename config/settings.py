
"""
Central application settings for Bristol Airport Dashboard.
"""

import os
from dotenv import load_dotenv

load_dotenv()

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

OPENSKY_USERNAME = os.getenv("OPENSKY_USERNAME")
OPENSKY_PASSWORD = os.getenv("OPENSKY_PASSWORD")

# Initial geographical monitoring area.
# These boundaries can be adjusted after testing.

LATITUDE_MIN = 51.20
LATITUDE_MAX = 51.60

LONGITUDE_MIN = -2.95
LONGITUDE_MAX = -2.45

# ==========================================
# Database Configuration
# ==========================================

DATABASE_URL = os.getenv("DATABASE_URL")

# ==========================================
# Dashboard Configuration
# ==========================================

DEFAULT_REFRESH_SECONDS = 60

MAX_AIRCRAFT_DISPLAY = 500
