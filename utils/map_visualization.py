
import pandas as pd
import pydeck as pdk

from config.settings import (
    AIRPORT_LATITUDE,
    AIRPORT_LONGITUDE,
)


def prepare_map_data(aircraft_df: pd.DataFrame) -> pd.DataFrame:
    """Prepare valid aircraft coordinates for the map."""

    if aircraft_df.empty:
        return pd.DataFrame()

    df = aircraft_df.copy()

    df["latitude"] = pd.to_numeric(
        df["latitude"], errors="coerce"
    )

    df["longitude"] = pd.to_numeric(
        df["longitude"], errors="coerce"
    )

    df = df.dropna(subset=["latitude", "longitude"])

    df = df[
        df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
    ].copy()

    if "movement_status" not in df.columns:

        if "on_ground" in df.columns:
            df["movement_status"] = df["on_ground"].map(
                {True: "Ground", False: "Airborne"}
            )
        else:
            df["movement_status"] = "Unknown"

    optional_columns = {
        "callsign": "Unknown",
        "icao24": "Unknown",
        "altitude_ft": None,
        "speed_knots": None,
        "true_track": None,
    }

    for column, default in optional_columns.items():
        if column not in df.columns:
            df[column] = default

    def get_colour(status):

        if status == "Airborne":
            return [30, 144, 255, 190]

        if status == "Ground":
            return [255, 165, 0, 210]

        return [150, 150, 150, 190]

    df["marker_colour"] = df["movement_status"].apply(get_colour)

    return df


def create_aircraft_map(aircraft_df: pd.DataFrame):
    """Create an interactive map of aircraft around Bristol Airport."""

    aircraft = prepare_map_data(aircraft_df)

    airport_df = pd.DataFrame(
        [{
            "latitude": AIRPORT_LATITUDE,
            "longitude": AIRPORT_LONGITUDE,
            "name": "Bristol Airport (EGGD)",
        }]
    )

    layers = [
        pdk.Layer(
            "ScatterplotLayer",
            data=airport_df,
            get_position="[longitude, latitude]",
            get_fill_color=[220, 40, 40, 255],
            get_line_color=[255, 255, 255, 255],
            get_radius=500,
            radius_min_pixels=8,
            radius_max_pixels=14,
            stroked=True,
            filled=True,
            pickable=True,
        )
    ]

    if not aircraft.empty:

        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                data=aircraft,
                get_position="[longitude, latitude]",
                get_fill_color="marker_colour",
                get_line_color=[255, 255, 255, 180],
                get_radius=250,
                radius_min_pixels=5,
                radius_max_pixels=11,
                stroked=True,
                filled=True,
                pickable=True,
                auto_highlight=True,
            )
        )

    view_state = pdk.ViewState(
        latitude=AIRPORT_LATITUDE,
        longitude=AIRPORT_LONGITUDE,
        zoom=8,
        pitch=0,
        bearing=0,
    )

    tooltip = {
        "html": """
            <b>{callsign}</b><br/>
            ICAO24: {icao24}<br/>
            Status: {movement_status}<br/>
            Altitude: {altitude_ft} ft<br/>
            Speed: {speed_knots} knots<br/>
            Track: {true_track}°
        """,
        "style": {
            "backgroundColor": "white",
            "color": "black",
        },
    }

    return pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        tooltip=tooltip,
        map_style="light",
    )
