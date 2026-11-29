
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

OPENSKY_TOKEN_URL = (
    "https://auth.opensky-network.org/"
    "auth/realms/opensky-network/"
    "protocol/openid-connect/token"
)

OPENSKY_CLIENT_ID = os.getenv("OPENSKY_CLIENT_ID")
OPENSKY_CLIENT_SECRET = os.getenv("OPENSKY_CLIENT_SECRET")

# Geographic monitoring area around Bristol Airport

# ==========================================
# Geographic Monitoring Area
# ==========================================

# Expanded research area around Bristol

LATITUDE_MIN = 50.80
LATITUDE_MAX = 51.90

LONGITUDE_MIN = -3.50
LONGITUDE_MAX = -1.50

# API settings

OPENSKY_TIMEOUT = 30
OPENSKY_EXTENDED = 1

# ==========================================
# Database Configuration
# ==========================================

DATABASE_URL = os.getenv("DATABASE_URL")

# ==========================================
# Dashboard Configuration
# ==========================================

DEFAULT_REFRESH_SECONDS = 60

MAX_AIRCRAFT_DISPLAY = 500
