import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.helpers import COLORS, kpi_card, plotly_dark_layout, section_header


def render(df):
    section_header(
        "RAG Retrieval Monitoring",
        "Track chunk quality, similarity distributions, and retrieval failures",
    )

    kpi_cols = st.columns(4)
    kpis = [
        ("Total Queries", len(df), COLORS["accent"]),
        ("Failed Retrievals", int((df["num_chunks_retrieved"] == 0).sum()), COLORS["danger"]),
        ("Avg Similarity", f'{df["avg_similarity_score"].mean():.3f}', COLORS["success"]),
        ("Avg Chunks/Query", f'{df["num_chunks_retrieved"].mean():.1f}', COLORS["accent"]),
    ]

    for col, (label, value, color) in zip(kpi_cols, kpis):
        with col:
            st.markdown(
                kpi_card(label=label, value=value, color=color),
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        similarity_fig = go.Figure(
            data=[
                go.Histogram(
                    x=df["avg_similarity_score"],
                    nbinsx=30,
                    marker={"color": COLORS["accent"]},
                    name="Avg Similarity",
                )
            ]
        )
        similarity_fig.add_vline(
            x=0.7,
            line_dash="dash",
            line_color=COLORS["warning"],
            annotation_text="Threshold: 0.7",
            annotation_font_color=COLORS["warning"],
        )
        similarity_fig = plotly_dark_layout(
            similarity_fig,
            title="Chunk Similarity Score Distribution",
            height=320,
        )
        st.plotly_chart(similarity_fig, use_container_width=True)

    with col2:
        chunk_counts = df["num_chunks_retrieved"].value_counts().sort_index()
        chunks_fig = go.Figure(
            data=[
                go.Bar(
                    x=chunk_counts.index,
                    y=chunk_counts.values,
                    marker={"color": COLORS["accent2"]},
                    name="Query Count",
                )
            ]
        )
        chunks_fig = plotly_dark_layout(
            chunks_fig,
            title="Chunks Retrieved per Query",
            height=320,
        )
        st.plotly_chart(chunks_fig, use_container_width=True)

    col3, col4 = st.columns(2)
    dated = df.copy()
    dated["date"] = pd.to_datetime(dated["timestamp"]).dt.date

    with col3:
        latency_by_date = (
            dated.groupby("date")["latency_ms"].mean().reset_index().sort_values("date")
        )
        latency_fig = go.Figure(
            data=[
                go.Scatter(
                    x=latency_by_date["date"],
                    y=latency_by_date["latency_ms"],
                    mode="lines",
                    fill="tozeroy",
                    line={"color": COLORS["warning"], "width": 2},
                    name="Avg Latency",
                )
            ]
        )
        latency_fig.add_hline(
            y=3000,
            line_dash="dash",
            line_color=COLORS["danger"],
            annotation_text="SLA: 3000ms",
            annotation_font_color=COLORS["danger"],
        )
        latency_fig = plotly_dark_layout(
            latency_fig,
            title="Retrieval Latency Trend (ms)",
            height=320,
        )
        st.plotly_chart(latency_fig, use_container_width=True)

    with col4:
        failed_retrievals = df[df["avg_similarity_score"] < 0.6]
        failed_intents = failed_retrievals["intent"].value_counts()
        failed_fig = go.Figure(
            data=[
                go.Pie(
                    labels=failed_intents.index,
                    values=failed_intents.values,
                    marker={
                        "colors": [
                            COLORS["danger"],
                            COLORS["warning"],
                            COLORS["accent2"],
                            COLORS["accent"],
                            COLORS["success"],
                        ]
                    },
                )
            ]
        )
        failed_fig = plotly_dark_layout(
            failed_fig,
            title="Failed Retrievals by Intent",
            height=320,
        )
        st.plotly_chart(failed_fig, use_container_width=True)

    heatmap_data = df.pivot_table(
        index="intent",
        columns="model_used",
        values="avg_similarity_score",
        aggfunc="mean",
    )
    heatmap_text = heatmap_data.map(lambda value: "" if pd.isna(value) else f"{value:.2f}")
    heatmap_fig = go.Figure(
        data=[
            go.Heatmap(
                z=heatmap_data.values,
                x=heatmap_data.columns,
                y=heatmap_data.index,
                colorscale=[
                    [0, COLORS["danger"]],
                    [0.5, COLORS["warning"]],
                    [1, COLORS["success"]],
                ],
                text=heatmap_text.values,
                texttemplate="%{text}",
                textfont={"family": "IBM Plex Mono", "size": 11},
                colorbar={"title": "Similarity"},
            )
        ]
    )
    heatmap_fig = plotly_dark_layout(
        heatmap_fig,
        title="Avg Similarity Score: Intent x Model Heatmap",
        height=300,
    )
    st.plotly_chart(heatmap_fig, use_container_width=True)
