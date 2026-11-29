# Bristol Airport Aircraft Movement Monitoring Dashboard

An interactive aircraft movement monitoring, traffic analytics and critical-event analysis dashboard for Bristol Airport (EGGD), developed using Python, Streamlit and the OpenSky Network API.

## 1. Project Overview

This project aims to develop an aircraft movement monitoring and operational decision-support dashboard for Bristol Airport, United Kingdom.

The system uses publicly available aircraft surveillance information from the **OpenSky Network API** to monitor aircraft movements, analyse traffic patterns and investigate potentially abnormal aircraft observations.

The dashboard will transform aircraft surveillance data into meaningful visual information through data acquisition, processing, management, analysis and interactive visualisation.

This is an academic decision-support prototype. It does not control aircraft, provide landing instructions or replace authorised air traffic control and emergency-response procedures.

## 2. Project Objectives

- Retrieve aircraft surveillance information using the OpenSky Network API.
- Monitor aircraft movements around Bristol Airport (EGGD).
- Visualise aircraft geographical positions.
- Analyse aircraft altitude, speed, direction and movement status.
- Investigate estimated arrival and departure patterns.
- Identify potential abnormal aircraft observations.
- Analyse emergency-related transponder indicators.
- Evaluate aircraft data quality and reliability.
- Store and analyse historical aircraft movement information.
- Develop an interactive Streamlit dashboard.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Interactive dashboard |
| OpenSky Network API | Aircraft surveillance data |
| Pandas | Data manipulation and processing |
| NumPy | Numerical operations |
| Plotly | Interactive charts |
| PyDeck | Geographical aircraft visualisation |
| PostgreSQL | Historical data storage |
| SQLAlchemy | Database integration |
| python-dotenv | Environment configuration |

## 4. Project Architecture

```text
bristol-airport-dashboard/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
│
├── config/
│   └── settings.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── services/
│   ├── opensky_client.py
│   ├── data_collector.py
│   └── database.py
│
├── processing/
│   ├── data_cleaning.py
│   ├── aircraft_processing.py
│   └── event_detection.py
│
├── pages/
│   ├── 1_Overview.py
│   ├── 2_Live_Aircraft.py
│   ├── 3_Traffic_Analytics.py
│   ├── 4_Critical_Events.py
│   ├── 5_Historical_Analysis.py
│   └── 6_Data_Quality.py
│
└── utils/
    ├── map_visualization.py
    └── chart_visualization.py
```

## 5. Dashboard Modules

### 5.1 Overview

- Total aircraft detected.
- Airborne and ground aircraft counts.
- Aircraft geographical distribution.
- Traffic activity summary.
- Potential critical observation summary.
- Data freshness information.

### 5.2 Live Aircraft Monitoring

- Aircraft ICAO24 identification.
- Callsign information.
- Aircraft geographical positions.
- Altitude and ground speed.
- Aircraft direction.
- Vertical movement rate.
- Ground and airborne status.

### 5.3 Traffic Analytics

- Estimated arrivals and departures.
- Aircraft movement trends.
- Traffic activity over time.
- Altitude distribution.
- Aircraft speed analysis.
- Historical traffic comparisons.

### 5.4 Critical Event Monitoring

- Emergency-related transponder indicators.
- Squawk-code analysis.
- Unusual aircraft observations.
- Unusual recorded movement changes.
- Missing aircraft observations.
- Data freshness and monitoring interruptions.

**Important:** Detected indicators are not confirmed emergencies. All findings require appropriate interpretation and further investigation.

### 5.5 Historical Analysis

- Historical aircraft movement records.
- Traffic activity comparisons.
- Aircraft movement trends.
- Historical observation summaries.

### 5.6 Data Quality

- Data completeness.
- Data validity.
- Duplicate observations.
- Missing-value analysis.
- Data consistency.
- Data timeliness.
- Geographical coverage.

## 6. Installation and Setup

### Prerequisites

- Python 3.10 or later.
- Git.
- Visual Studio Code or another Python IDE.
- Internet connection.

### Step 1: Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
```

Navigate into the project:

```bash
cd bristol-airport-dashboard
```

### Step 2: Create a Virtual Environment

**Windows:**

```bash
python -m venv .venv
```

Activate:

```bash
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv .venv
```

Activate:

```bash
source .venv/scripts/activate
```

### Step 3: Upgrade pip

```bash
python -m pip install --upgrade pip
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Create a `.env` file in the project root.

Example:

```env
OPENSKY_USERNAME=your_username
OPENSKY_PASSWORD=your_password

DATABASE_URL=postgresql://username:password@localhost:5432/bristol_airport
```

Use the credentials and authentication method applicable to your OpenSky API access.

Never commit `.env` to GitHub.

### Step 6: Run the Dashboard

```bash
streamlit run app.py
```

The dashboard will normally be available at:

```text
http://localhost:8501
```

## 7. Development Commands

### Streamlit

```bash
# Start dashboard
streamlit run app.py

# Start on a custom port
streamlit run app.py --server.port 8502

# Stop the running application
Ctrl + C
```

### Python

```bash
# Check Python version
python --version

# Check installed packages
pip list

# Install a package
pip install package_name

# Update requirements.txt
pip freeze > requirements.txt
```

### Git

```bash
# Check working changes
git status

# Stage all changes
git add .

# Commit changes
git commit -m "Initial project setup"

# Push to GitHub
git push origin main

# Pull latest changes
git pull origin main

# View commit history
git log --oneline
```

## 8. Data Source

### OpenSky Network API

The project uses the OpenSky Network API as its exclusive external aviation data source.

Official documentation:

https://openskynetwork.github.io/opensky-api/

Expected aircraft data fields, subject to endpoint availability:

| Field | Description |
|---|---|
| icao24 | Aircraft transponder identifier |
| callsign | Aircraft callsign |
| origin_country | Origin country information |
| longitude | Aircraft longitude |
| latitude | Aircraft latitude |
| baro_altitude | Barometric altitude |
| velocity | Aircraft ground speed |
| true_track | Aircraft direction |
| vertical_rate | Vertical movement rate |
| on_ground | Ground status |
| squawk | Transponder code |
| spi | Special-purpose indicator |
| last_contact | Last recorded contact timestamp |
| category | Aircraft category, where available |

Data availability, API access restrictions and historical data limitations will be considered throughout development.

## 9. Data Management Approach

The proposed data pipeline consists of:

1. Data extraction from OpenSky.
2. Raw data collection.
3. Data cleaning and transformation.
4. Data validation.
5. Duplicate handling.
6. Missing-value management.
7. Historical data storage.
8. Analytical processing.
9. Dashboard integration.

The processing pipeline will aim to preserve data provenance and reproducibility.

## 10. Responsible Data Usage

The dashboard is an academic analytical prototype.

- Potential abnormal observations must not be treated as confirmed emergencies.
- Automated indicators must be evaluated for false positives and false negatives.
- Missing or outdated information must be clearly identified.
- OpenSky API usage restrictions must be respected.
- The system must not independently make aviation safety decisions.

## 11. Development Roadmap

- Project structure and environment setup.
- Streamlit dashboard initialization.
- OpenSky API integration.
- Aircraft data extraction.
- Data cleaning and validation.
- Aircraft monitoring map.
- Aircraft details and filtering.
- Traffic analytics.
- Critical-event indicator analysis.
- Historical data storage.
- Historical traffic analysis.
- Data quality dashboard.
- Testing and performance evaluation.
- Final dashboard documentation.

## 12. Expected Outcome

The expected outcome is an interactive aircraft movement monitoring and analytical dashboard for Bristol Airport.

The system will demonstrate how publicly available aircraft surveillance information can be collected, managed, analysed and visualised to support airport-related operational research.

---

**Project:** Bristol Airport Aircraft Movement Monitoring Dashboard

**Organisation:** Bristol Airport (EGGD), United Kingdom

**Module:** UFCEQ9-30-M – Data Management and Visualisation for AI

**Academic Year:** 2026–2027

**Primary Data Source:** OpenSky Network API
