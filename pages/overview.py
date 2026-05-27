import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.helpers import COLORS, kpi_card, plotly_dark_layout, section_header


def render(df):
    section_header(
        "Platform Overview",
        "Real-time observability across all AI pipeline activity",
    )

    row1 = st.columns(6)
    kpis = [
        ("Total Traces", len(df), None, COLORS["accent"]),
        ("Failed Calls", int(df["is_failed"].sum()), None, COLORS["danger"]),
        ("Avg Latency", f'{int(df["latency_ms"].mean())}ms', None, COLORS["warning"]),
        ("Total Cost", f'${df["cost_usd"].sum():.3f}', None, COLORS["accent2"]),
        ("Faithfulness", f'{df["faithfulness_score"].mean():.2f}', None, COLORS["success"]),
        ("High Risk", int((df["hallucination_risk"] > 0.6).sum()), None, COLORS["danger"]),
    ]

    for col, (label, value, delta, color) in zip(row1, kpis):
        with col:
            st.markdown(
                kpi_card(label=label, value=value, delta=delta, color=color),
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    left, right = st.columns([2, 1])
    daily = df.copy()
    daily["date"] = pd.to_datetime(daily["timestamp"]).dt.date
    daily_counts = (
        daily.groupby(["date", "is_failed"])
        .size()
        .unstack(fill_value=0)
        .sort_index()
    )

    if False not in daily_counts.columns:
        daily_counts[False] = 0
    if True not in daily_counts.columns:
        daily_counts[True] = 0

    with left:
        volume_fig = go.Figure()
        volume_fig.add_trace(
            go.Scatter(
                x=daily_counts.index,
                y=daily_counts[False],
                mode="lines",
                name="Success",
                fill="tozeroy",
                line={"color": COLORS["success"], "width": 2},
            )
        )
        volume_fig.add_trace(
            go.Scatter(
                x=daily_counts.index,
                y=daily_counts[True],
                mode="lines",
                name="Failed",
                fill="tozeroy",
                line={"color": COLORS["danger"], "width": 2},
            )
        )
        volume_fig = plotly_dark_layout(
            volume_fig,
            title="Daily Trace Volume (30 Days)",
            height=280,
        )
        st.plotly_chart(volume_fig, use_container_width=True)

    with right:
        model_counts = df["model_used"].value_counts()
        model_fig = go.Figure(
            data=[
                go.Pie(
                    labels=model_counts.index,
                    values=model_counts.values,
                    hole=0.6,
                    marker={
                        "colors": [
                            COLORS["accent"],
                            COLORS["accent2"],
                            COLORS["success"],
                            COLORS["warning"],
                            COLORS["danger"],
                        ]
                    },
                )
            ]
        )
        model_fig = plotly_dark_layout(
            model_fig,
            title="Model Distribution",
            height=280,
        )
        st.plotly_chart(model_fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        intent_counts = df["intent"].value_counts().sort_values()
        intent_fig = go.Figure(
            data=[
                go.Bar(
                    x=intent_counts.values,
                    y=intent_counts.index,
                    orientation="h",
                    marker={"color": COLORS["accent"]},
                    name="Intent Count",
                )
            ]
        )
        intent_fig = plotly_dark_layout(
            intent_fig,
            title="Top User Intents",
            height=280,
        )
        st.plotly_chart(intent_fig, use_container_width=True)

    with col2:
        prompt_perf = (
            df.groupby("prompt_version")
            .agg(
                faithfulness_score=("faithfulness_score", "mean"),
                failure_rate=("is_failed", "mean"),
            )
            .reset_index()
            .sort_values("prompt_version")
        )
        prompt_fig = go.Figure()
        prompt_fig.add_trace(
            go.Bar(
                x=prompt_perf["prompt_version"],
                y=prompt_perf["faithfulness_score"],
                name="Faithfulness",
                marker={"color": COLORS["success"]},
            )
        )
        prompt_fig.add_trace(
            go.Bar(
                x=prompt_perf["prompt_version"],
                y=prompt_perf["failure_rate"],
                name="Failure Rate",
                marker={"color": COLORS["danger"]},
            )
        )
        prompt_fig.update_layout(barmode="group")
        prompt_fig = plotly_dark_layout(
            prompt_fig,
            title="Prompt Version Performance",
            height=280,
        )
        st.plotly_chart(prompt_fig, use_container_width=True)

    st.markdown(
        f"""
        <div style="margin-top:18px;color:{COLORS["muted"]};font-family:IBM Plex Mono,monospace;font-size:11px;">
            <span style="color:{COLORS["accent"]};">Trace</span>
            <span> / </span>
            <span style="color:{COLORS["accent2"]};">Score</span>
            <span> / </span>
            <span style="color:{COLORS["warning"]};">Flag</span>
            <span> / </span>
            <span style="color:{COLORS["danger"]};">Debug</span>
            <span> / </span>
            <span style="color:{COLORS["success"]};">Fix</span>
            <span> / </span>
            <span style="color:{COLORS["accent"]};">Retest</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
