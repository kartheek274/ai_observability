import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import json
import sys
import os


COLORS = {
    "bg": "#060A10",
    "surface": "#0D1420",
    "surface2": "#121C2B",
    "border": "#25364A",
    "accent": "#7EA6C8",
    "accent2": "#C6A15B",
    "success": "#4FAD78",
    "warning": "#D39B2A",
    "danger": "#C8463A",
    "text": "#E8EDF3",
    "muted": "#8A97A8",
}


def apply_theme():
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&family=Inter:wght@400;500;600;700;800&display=swap');

        :root {{
            --color-bg: {COLORS["bg"]};
            --color-surface: {COLORS["surface"]};
            --color-surface2: {COLORS["surface2"]};
            --color-border: {COLORS["border"]};
            --color-accent: {COLORS["accent"]};
            --color-accent2: {COLORS["accent2"]};
            --color-success: {COLORS["success"]};
            --color-warning: {COLORS["warning"]};
            --color-danger: {COLORS["danger"]};
            --color-text: {COLORS["text"]};
            --color-muted: {COLORS["muted"]};
            --font-mono: 'IBM Plex Mono', monospace;
            --font-display: 'Inter', sans-serif;
        }}

        html, body, .stApp {{
            background-color: var(--color-bg);
            color: var(--color-text);
            font-family: var(--font-display);
        }}

        .block-container {{
            padding-top: 24px;
            padding-bottom: 36px;
        }}

        [data-testid="stSidebar"] {{
            background-color: var(--color-surface);
            border-right: 1px solid var(--color-border);
        }}

        [data-testid="stSidebar"] * {{
            color: var(--color-text);
        }}

        .stButton > button {{
            background: transparent;
            border: 1px solid transparent;
            border-radius: 4px;
            color: var(--color-muted);
            font-family: var(--font-mono);
            font-size: 12px;
            font-weight: 600;
            letter-spacing: 0;
            text-align: left;
            transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease;
        }}

        .stButton > button:hover {{
            background-color: var(--color-surface2);
            border-color: var(--color-border);
            color: var(--color-text);
        }}

        .stButton > button:focus {{
            border-color: var(--color-accent2);
            box-shadow: 0 0 0 1px var(--color-accent2);
        }}

        .stSelectbox [data-baseweb="select"],
        .stTextInput [data-baseweb="input"] {{
            background-color: var(--color-surface2);
            border-color: var(--color-border);
            color: var(--color-text);
            font-family: var(--font-mono);
        }}

        .stMetric {{
            background-color: var(--color-surface2);
            border: 1px solid var(--color-border);
            border-radius: 6px;
            padding: 16px;
        }}

        .stMetric [data-testid="stMetricValue"] {{
            color: var(--color-accent);
            font-family: var(--font-display);
            font-weight: 800;
        }}

        .stMetric [data-testid="stMetricLabel"],
        .stMetric [data-testid="stMetricDelta"] {{
            font-family: var(--font-mono);
        }}

        [data-testid="stExpander"] {{
            background-color: var(--color-surface2);
            border: 1px solid var(--color-border);
            border-radius: 6px;
        }}

        [data-testid="stDataFrame"] {{
            border: 1px solid var(--color-border);
            border-radius: 6px;
            overflow: hidden;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label, value, delta=None, color=None, icon=""):
    card_color = color or COLORS["accent"]
    delta_html = ""

    if delta is not None:
        delta_color = COLORS["success"] if "+" in str(delta) else COLORS["danger"]
        delta_html = (
            f'<div style="margin-top:8px;color:{delta_color};'
            f'font-family:IBM Plex Mono,monospace;font-size:12px;">{delta}</div>'
        )

    return f"""
    <div style="
        background:{COLORS["surface2"]};
        border:1px solid {COLORS["border"]};
        border-top:3px solid {card_color};
        border-radius:6px;
        padding:16px 16px 15px;
        box-shadow:0 10px 28px rgba(0,0,0,0.12);
    ">
        <div style="
            color:{COLORS["muted"]};
            font-family:IBM Plex Mono,monospace;
            font-size:10px;
            font-weight:600;
            letter-spacing:0;
            text-transform:uppercase;
        ">{icon} {label}</div>
        <div style="
            color:{card_color};
            font-family:Inter,sans-serif;
            font-size:24px;
            font-weight:700;
            margin-top:8px;
        ">{value}</div>
        {delta_html}
    </div>
    """


def badge(text, color):
    return (
        f'<span style="background:{color}22;color:{color};'
        f'border:1px solid {color}55;border-radius:4px;padding:3px 7px;'
        f'font-family:IBM Plex Mono,monospace;font-size:10px;'
        f'font-weight:600;">{text}</span>'
    )


def risk_badge(score, reverse=False):
    if reverse:
        if score > 0.7:
            return badge("HIGH RISK", COLORS["danger"])
        if score > 0.4:
            return badge("MEDIUM", COLORS["warning"])
        return badge("LOW RISK", COLORS["success"])

    if score >= 0.8:
        return badge("GOOD", COLORS["success"])
    if score >= 0.5:
        return badge("FAIR", COLORS["warning"])
    return badge("POOR", COLORS["danger"])


def section_header(title, subtitle=""):
    subtitle_html = ""
    if subtitle:
        subtitle_html = (
            f'<p style="margin:4px 0 0;color:{COLORS["muted"]};'
            f'font-family:IBM Plex Mono,monospace;font-size:13px;">{subtitle}</p>'
        )

    st.markdown(
        f"""
        <div style="border-bottom:1px solid {COLORS["border"]};margin:8px 0 20px;padding-bottom:14px;">
            <h2 style="color:{COLORS["text"]};font-family:Inter,sans-serif;font-size:25px;font-weight:700;margin:0;">
                {title}
            </h2>
            <div style="width:44px;height:2px;background:{COLORS["accent2"]};margin-top:10px;"></div>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def plotly_dark_layout(fig, title="", height=350):
    fig.update_layout(
        paper_bgcolor=COLORS["surface2"],
        plot_bgcolor=COLORS["surface2"],
        height=height,
        font={"color": COLORS["muted"], "family": "IBM Plex Mono"},
        title={
            "text": title,
            "font": {"color": COLORS["text"], "family": "Inter", "size": 14},
        },
        legend={"bgcolor": "rgba(0,0,0,0)"},
        colorway=[
            COLORS["accent"],
            COLORS["accent2"],
            COLORS["success"],
            COLORS["warning"],
            COLORS["danger"],
        ],
        margin={"l": 40, "r": 24, "t": 48, "b": 40},
    )
    fig.update_xaxes(gridcolor=COLORS["border"], linecolor=COLORS["border"])
    fig.update_yaxes(gridcolor=COLORS["border"], linecolor=COLORS["border"])
    return fig


@st.cache_data
def load_data():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    from data.generator import generate_dataset

    return generate_dataset(n=250)
