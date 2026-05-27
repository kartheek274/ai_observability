import os
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.helpers import COLORS, kpi_card, plotly_dark_layout, section_header


def _truncate(text, limit):
    text = str(text)
    return text if len(text) <= limit else f"{text[:limit]}..."


def render(df):
    section_header(
        "Cost & Performance Analytics",
        "Token usage, model cost breakdowns, latency SLAs, and optimization signals",
    )

    sla_breaches = int((df["latency_ms"] > 3000).sum())
    p95_latency = int(df["latency_ms"].quantile(0.95))

    kpi_cols = st.columns(5)
    kpis = [
        ("Total Spend", f'${df["cost_usd"].sum():.4f}', COLORS["danger"]),
        ("Total Tokens", f'{int(df["total_tokens"].sum()):,}', COLORS["accent2"]),
        ("Cost / Request", f'${df["cost_usd"].mean():.5f}', COLORS["accent"]),
        ("P95 Latency", f"{p95_latency}ms", COLORS["warning"]),
        ("SLA Breaches", sla_breaches, COLORS["danger"]),
    ]

    for col, (label, value, color) in zip(kpi_cols, kpis):
        with col:
            st.markdown(
                kpi_card(label=label, value=value, color=color),
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    dated = df.copy()
    dated["date"] = pd.to_datetime(dated["timestamp"]).dt.date

    col1, col2 = st.columns(2)

    with col1:
        cost_by_model = (
            df.groupby("model_used")["cost_usd"].sum().sort_values(ascending=False)
        )
        model_cost_fig = go.Figure(
            data=[
                go.Bar(
                    x=cost_by_model.index,
                    y=cost_by_model.values,
                    marker={"color": COLORS["accent2"]},
                    name="Total Cost",
                )
            ]
        )
        model_cost_fig = plotly_dark_layout(
            model_cost_fig,
            title="Total Cost by Model",
            height=300,
        )
        st.plotly_chart(model_cost_fig, use_container_width=True)

    with col2:
        daily_cost = (
            dated.groupby(["date", "model_used"])["cost_usd"]
            .sum()
            .reset_index()
            .sort_values("date")
        )
        daily_cost_fig = px.area(
            daily_cost,
            x="date",
            y="cost_usd",
            color="model_used",
            color_discrete_sequence=[
                COLORS["accent"],
                COLORS["accent2"],
                COLORS["success"],
                COLORS["warning"],
                COLORS["danger"],
            ],
        )
        daily_cost_fig = plotly_dark_layout(
            daily_cost_fig,
            title="Daily Cost Trend by Model",
            height=300,
        )
        st.plotly_chart(daily_cost_fig, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        latency_fig = go.Figure()
        for model in sorted(df["model_used"].dropna().unique()):
            model_df = df[df["model_used"] == model]
            latency_fig.add_trace(
                go.Box(
                    y=model_df["latency_ms"],
                    name=model,
                    boxmean=True,
                )
            )
        latency_fig = plotly_dark_layout(
            latency_fig,
            title="Latency Distribution by Model",
            height=300,
        )
        st.plotly_chart(latency_fig, use_container_width=True)

    with col4:
        scatter_fig = go.Figure(
            data=[
                go.Scatter(
                    x=df["total_tokens"],
                    y=df["cost_usd"],
                    mode="markers",
                    marker={
                        "color": df["latency_ms"],
                        "colorscale": [
                            [0, COLORS["success"]],
                            [1, COLORS["danger"]],
                        ],
                        "size": 7,
                        "opacity": 0.75,
                        "colorbar": {"title": "Latency ms"},
                    },
                    text=df["model_used"],
                    hovertemplate=(
                        "Model: %{text}<br>"
                        "Tokens: %{x:,}<br>"
                        "Cost: $%{y:.5f}<extra></extra>"
                    ),
                    name="Requests",
                )
            ]
        )
        scatter_fig = plotly_dark_layout(
            scatter_fig,
            title="Tokens vs Cost (colored by latency)",
            height=300,
        )
        st.plotly_chart(scatter_fig, use_container_width=True)

    st.markdown(
        f"""
        <h4 style="color:{COLORS["text"]};font-family:Inter,sans-serif;font-weight:700;margin:18px 0 10px;">
            Top 15 Most Expensive Requests
        </h4>
        """,
        unsafe_allow_html=True,
    )

    expensive = df.nlargest(15, "cost_usd")[
        [
            "trace_id",
            "user_question",
            "model_used",
            "total_tokens",
            "cost_usd",
            "latency_ms",
            "prompt_version",
        ]
    ].copy()
    expensive["user_question"] = expensive["user_question"].apply(
        lambda question: _truncate(question, 70)
    )
    expensive["cost_usd"] = expensive["cost_usd"].map(lambda value: f"${value:.5f}")
    st.dataframe(expensive, use_container_width=True)
