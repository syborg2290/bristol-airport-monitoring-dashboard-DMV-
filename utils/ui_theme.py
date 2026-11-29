"""
UI theme for the Bristol Airport Aircraft Movement Monitoring Dashboard.

Usage in app.py:
    from utils.ui_theme import (
        get_page_icon, inject_theme, setup_sidebar_logo,
        render_header, section_header, style_figure,
    )
"""

import base64
from pathlib import Path

import plotly.express as px
import plotly.io as pio
import streamlit as st

# ------------------------------------------------------------
# Palette
# ------------------------------------------------------------
NAVY = "#12294A"      # brand / headings
SLATE = "#4A5A70"     # body text
TEAL = "#0E8F8A"      # primary accent
AMBER = "#E8A33D"     # warnings / critical monitoring
MIST = "#F3F6FA"      # page background
LINE = "#DDE4EE"      # borders

CHART_COLORS = [NAVY, TEAL, AMBER, "#5B8DEF", "#8C6BB1", "#C8553D", "#7A8CA5"]


# ------------------------------------------------------------
# Logo helpers
# ------------------------------------------------------------
def _logo_base64(logo_path: Path) -> str | None:
    try:
        return base64.b64encode(Path(logo_path).read_bytes()).decode()
    except OSError:
        return None


def get_page_icon(logo_path: Path, fallback: str = "✈️"):
    """Return the logo as a browser-tab icon, or the fallback emoji."""
    try:
        from PIL import Image

        return Image.open(logo_path)
    except Exception:
        return fallback


def setup_sidebar_logo(logo_path: Path) -> None:
    """Show the logo at the top of the sidebar (and collapsed sidebar)."""
    logo_path = Path(logo_path)

    if not logo_path.exists():
        return

    try:
        # Streamlit >= 1.35
        st.logo(str(logo_path), size="large")
    except Exception:
        st.sidebar.image(str(logo_path), use_container_width=True)


# ------------------------------------------------------------
# Global CSS
# ------------------------------------------------------------
def inject_theme() -> None:
    """Inject fonts, colours and component styling."""

    px.defaults.color_discrete_sequence = CHART_COLORS
    pio.templates.default = "plotly_white"

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"], .stMarkdown, button, input, textarea {{
            font-family: 'Manrope', system-ui, sans-serif;
        }}

        /* Page ------------------------------------------------ */
        [data-testid="stAppViewContainer"] {{
            background: {MIST};
        }}
        .block-container {{
            padding-top: 2rem;
            padding-bottom: 4rem;
            max-width: 1240px;
        }}
        h1, h2, h3, h4 {{
            color: {NAVY};
            letter-spacing: -0.01em;
        }}
        h1 {{ font-weight: 800; }}
        h2 {{ font-weight: 700; }}
        p, li, label {{ color: {SLATE}; }}
        hr {{ border-color: {LINE}; }}

        /* Header card ---------------------------------------- */
        .app-header {{
            display: flex;
            align-items: center;
            gap: 1.5rem;
            background: #fff;
            border: 1px solid {LINE};
            border-left: 6px solid {TEAL};
            border-radius: 12px;
            padding: 1.25rem 1.75rem;
            margin-bottom: 1.5rem;
        }}
        .app-header img {{
            height: 64px;
            width: auto;
            object-fit: contain;
        }}
        .app-header .titles {{ flex: 1; min-width: 0; }}
        .app-header h1 {{
            margin: 0;
            font-size: 1.7rem;
            line-height: 1.2;
        }}
        .app-header p {{
            margin: 0.3rem 0 0;
            font-size: 0.95rem;
            color: {SLATE};
        }}
        .status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.4rem 0.9rem;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 600;
            white-space: nowrap;
        }}
        .status-pill.ok   {{ background: #E3F5F3; color: #0A6B67; }}
        .status-pill.wait {{ background: #FCF0DA; color: #8A5A0B; }}
        .status-pill::before {{
            content: "";
            width: 8px; height: 8px;
            border-radius: 50%;
            background: currentColor;
        }}

        /* Section headers ------------------------------------ */
        .section-head {{
            margin: 2.25rem 0 1rem;
            padding-bottom: 0.6rem;
            border-bottom: 2px solid {LINE};
        }}
        .section-head h2 {{
            margin: 0;
            font-size: 1.35rem;
        }}
        .section-head p {{
            margin: 0.25rem 0 0;
            font-size: 0.9rem;
        }}
        .section-head.critical {{ border-bottom-color: {AMBER}; }}

        /* Metrics -------------------------------------------- */
        [data-testid="stMetric"] {{
            background: #fff;
            border: 1px solid {LINE};
            border-radius: 10px;
            padding: 16px 18px;
        }}
        [data-testid="stMetricLabel"] p {{
            font-size: 0.85rem;
            font-weight: 600;
            color: {SLATE};
        }}
        [data-testid="stMetricValue"] {{
            color: {NAVY};
            font-weight: 800;
        }}

        /* Charts, tables, expanders --------------------------- */
        [data-testid="stPlotlyChart"],
        [data-testid="stDataFrame"],
        [data-testid="stDeckGlJsonChart"] {{
            background: #fff;
            border: 1px solid {LINE};
            border-radius: 10px;
            padding: 6px;
        }}
        [data-testid="stExpander"] {{
            background: #fff;
            border: 1px solid {LINE};
            border-radius: 10px;
        }}

        /* Buttons -------------------------------------------- */
        .stButton > button, .stDownloadButton > button {{
            border-radius: 8px;
            border: 1px solid {NAVY};
            background: #fff;
            color: {NAVY};
            font-weight: 600;
            transition: background 0.15s, color 0.15s;
        }}
        .stButton > button:hover, .stDownloadButton > button:hover {{
            background: {NAVY};
            color: #fff;
            border-color: {NAVY};
        }}
        .stButton > button:focus-visible,
        .stDownloadButton > button:focus-visible {{
            outline: 3px solid {TEAL};
            outline-offset: 2px;
        }}

        /* Tabs ----------------------------------------------- */
        [data-baseweb="tab-list"] {{
            gap: 0.25rem;
            border-bottom: 2px solid {LINE};
            flex-wrap: wrap;
        }}
        [data-baseweb="tab"] {{
            height: auto;
            padding: 0.6rem 1rem;
            border-radius: 8px 8px 0 0;
            font-weight: 600;
            color: {SLATE};
        }}
        [data-baseweb="tab"][aria-selected="true"] {{
            color: {NAVY};
            background: #fff;
        }}
        [data-baseweb="tab-highlight"] {{
            background-color: {TEAL};
            height: 3px;
        }}

        /* Sidebar -------------------------------------------- */
        [data-testid="stSidebar"] {{
            background: #fff;
            border-right: 1px solid {LINE};
        }}
        [data-testid="stSidebar"] h1 {{ font-size: 1.3rem; }}
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {{ font-size: 1.05rem; }}

        /* Responsive ----------------------------------------- */
        @media (max-width: 768px) {{
            .app-header {{ flex-direction: column; align-items: flex-start; }}
            .app-header img {{ height: 48px; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------
# Components
# ------------------------------------------------------------
def render_header(
    title: str,
    subtitle: str,
    logo_path: Path,
    data_available: bool,
) -> None:
    """Top-of-page header card with the logo and data status."""

    encoded = _logo_base64(logo_path)
    logo_html = (
        f'<img src="data:image/png;base64,{encoded}" alt="Bristol Airport logo">'
        if encoded
        else ""
    )

    status_class = "ok" if data_available else "wait"
    status_text = "Live data available" if data_available else "Waiting for data"

    st.markdown(
        f"""
        <div class="app-header">
            {logo_html}
            <div class="titles">
                <h1>{title}</h1>
                <p>{subtitle}</p>
            </div>
            <span class="status-pill {status_class}">{status_text}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(title: str, caption: str = "", critical: bool = False) -> None:
    """Consistent section heading used in place of st.header + st.caption."""

    css_class = "section-head critical" if critical else "section-head"
    caption_html = f"<p>{caption}</p>" if caption else ""

    st.markdown(
        f'<div class="{css_class}"><h2>{title}</h2>{caption_html}</div>',
        unsafe_allow_html=True,
    )


def style_figure(fig, height: int | None = None):
    """Apply a consistent look to a Plotly figure."""

    fig.update_layout(
        template="plotly_white",
        font={"family": "Manrope, sans-serif", "color": SLATE},
        title={"font": {"size": 16, "color": NAVY}},
        margin={"l": 16, "r": 16, "t": 56, "b": 16},
        paper_bgcolor="white",
        plot_bgcolor="white",
        colorway=CHART_COLORS,
    )

    if height:
        fig.update_layout(height=height)

    return fig