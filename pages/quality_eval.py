import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.helpers import COLORS, kpi_card, plotly_dark_layout, section_header


def _truncate(text, limit):
    text = str(text)
    return text if len(text) <= limit else f"{text[:limit]}..."


def render(df):
    section_header(
        "AI Quality Evaluation",
        "Faithfulness, hallucination risk, safety, and user feedback scoring",
    )

    positive_feedback = int((df["user_feedback"] == 1).sum())
    negative_feedback = int((df["user_feedback"] == -1).sum())

    kpi_cols = st.columns(5)
    kpis = [
        ("Faithfulness", f'{df["faithfulness_score"].mean():.2f}', COLORS["success"]),
        ("Relevance", f'{df["answer_relevance"].mean():.2f}', COLORS["accent"]),
        ("Hallucination Risk", f'{df["hallucination_risk"].mean():.2f}', COLORS["danger"]),
        ("Safety", f'{df["safety_score"].mean():.2f}', COLORS["success"]),
        ("Positive / Negative", f"{positive_feedback}/{negative_feedback}", COLORS["warning"]),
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
        violin_fig = go.Figure()
        violin_fig.add_trace(
            go.Violin(
                y=df["faithfulness_score"],
                name="Faithfulness",
                box_visible=True,
                meanline_visible=True,
                line={"color": COLORS["success"]},
            )
        )
        violin_fig.add_trace(
            go.Violin(
                y=df["answer_relevance"],
                name="Relevance",
                box_visible=True,
                meanline_visible=True,
                line={"color": COLORS["accent"]},
            )
        )
        violin_fig.add_trace(
            go.Violin(
                y=df["safety_score"],
                name="Safety",
                box_visible=True,
                meanline_visible=True,
                line={"color": COLORS["accent2"]},
            )
        )
        violin_fig = plotly_dark_layout(
            violin_fig,
            title="Quality Score Distributions",
            height=350,
        )
        st.plotly_chart(violin_fig, use_container_width=True)

    with col2:
        risk_buckets = pd.cut(
            df["hallucination_risk"],
            bins=[-float("inf"), 0.3, 0.6, float("inf")],
            labels=["Low (<0.3)", "Medium (0.3-0.6)", "High (>0.6)"],
        )
        bucket_counts = risk_buckets.value_counts().reindex(
            ["Low (<0.3)", "Medium (0.3-0.6)", "High (>0.6)"],
            fill_value=0,
        )
        bucket_fig = go.Figure(
            data=[
                go.Bar(
                    x=bucket_counts.index,
                    y=bucket_counts.values,
                    marker={
                        "color": [
                            COLORS["success"],
                            COLORS["warning"],
                            COLORS["danger"],
                        ]
                    },
                    name="Trace Count",
                )
            ]
        )
        bucket_fig = plotly_dark_layout(
            bucket_fig,
            title="Hallucination Risk Buckets",
            height=350,
        )
        st.plotly_chart(bucket_fig, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        scatter_fig = go.Figure(
            data=[
                go.Scatter(
                    x=df["faithfulness_score"],
                    y=df["hallucination_risk"],
                    mode="markers",
                    marker={
                        "color": df["hallucination_risk"],
                        "colorscale": [
                            [0, COLORS["success"]],
                            [1, COLORS["danger"]],
                        ],
                        "size": 6,
                        "opacity": 0.7,
                        "colorbar": {"title": "Risk"},
                    },
                    text=df["user_question"].apply(lambda question: _truncate(question, 50)),
                    hovertemplate=(
                        "Question: %{text}<br>"
                        "Faithfulness: %{x:.2f}<br>"
                        "Hallucination Risk: %{y:.2f}<extra></extra>"
                    ),
                    name="Trace",
                )
            ]
        )
        scatter_fig = plotly_dark_layout(
            scatter_fig,
            title="Faithfulness vs Hallucination Risk",
            height=320,
        )
        st.plotly_chart(scatter_fig, use_container_width=True)

    with col4:
        prompt_quality = (
            df.groupby("prompt_version")
            .agg(
                faithfulness=("faithfulness_score", "mean"),
                hallucination_risk=("hallucination_risk", "mean"),
                relevance=("answer_relevance", "mean"),
            )
            .reset_index()
            .sort_values("prompt_version")
        )
        prompt_fig = go.Figure()
        prompt_fig.add_trace(
            go.Bar(
                x=prompt_quality["prompt_version"],
                y=prompt_quality["faithfulness"],
                name="Faithfulness",
                marker={"color": COLORS["success"]},
            )
        )
        prompt_fig.add_trace(
            go.Bar(
                x=prompt_quality["prompt_version"],
                y=prompt_quality["hallucination_risk"],
                name="Hallucination Risk",
                marker={"color": COLORS["danger"]},
            )
        )
        prompt_fig.add_trace(
            go.Bar(
                x=prompt_quality["prompt_version"],
                y=prompt_quality["relevance"],
                name="Relevance",
                marker={"color": COLORS["accent"]},
            )
        )
        prompt_fig.update_layout(barmode="group")
        prompt_fig = plotly_dark_layout(
            prompt_fig,
            title="Quality Scores by Prompt Version",
            height=320,
        )
        st.plotly_chart(prompt_fig, use_container_width=True)

    st.markdown(
        f"""
        <h4 style="color:{COLORS["text"]};font-family:Inter,sans-serif;font-weight:700;margin:18px 0 10px;">
            Per-Trace Quality Scores
        </h4>
        """,
        unsafe_allow_html=True,
    )

    table_df = df[
        [
            "trace_id",
            "user_question",
            "model_used",
            "faithfulness_score",
            "answer_relevance",
            "hallucination_risk",
            "safety_score",
            "user_feedback",
        ]
    ].head(50).copy()
    table_df["user_question"] = table_df["user_question"].apply(
        lambda question: _truncate(question, 60)
    )
    st.dataframe(table_df, height=350, use_container_width=True)
