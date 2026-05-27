import os
import sys

import plotly.graph_objects as go
import streamlit as st


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.helpers import COLORS, badge, kpi_card, plotly_dark_layout, section_header


REASON_COLORS = {
    "hallucination": COLORS["danger"],
    "no_retrieval": COLORS["warning"],
    "irrelevant_chunks": COLORS["accent2"],
    "timeout": COLORS["muted"],
    "tool_failure": COLORS["warning"],
    "prompt_regression": COLORS["danger"],
}


def _truncate(text, limit):
    text = str(text)
    return text if len(text) <= limit else f"{text[:limit]}..."


def _score_badge(label, value, reverse=False):
    if reverse:
        color = COLORS["danger"] if value > 0.6 else COLORS["warning"] if value > 0.3 else COLORS["success"]
    else:
        color = COLORS["success"] if value >= 0.8 else COLORS["warning"] if value >= 0.5 else COLORS["danger"]
    return badge(f"{label}: {value:.2f}", color)


def render(df):
    failed = df[df["is_failed"] == True].copy()

    section_header(
        "Bad Answers Dashboard",
        "Triage and debug all failed AI responses in one place",
    )

    failure_rate = (len(failed) / len(df) * 100) if len(df) else 0
    avg_fail_latency = int(failed["latency_ms"].mean()) if len(failed) else 0

    kpi_cols = st.columns(4)
    kpis = [
        ("Total Failures", len(failed), COLORS["danger"]),
        ("Failure Rate", f"{failure_rate:.1f}%", COLORS["danger"]),
        ("Avg Fail Latency", f"{avg_fail_latency}ms", COLORS["warning"]),
        ("Fail Cost", f'${failed["cost_usd"].sum():.4f}', COLORS["accent2"]),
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
        reason_counts = failed["failure_reason"].value_counts()
        reason_fig = go.Figure(
            data=[
                go.Bar(
                    x=reason_counts.values,
                    y=reason_counts.index,
                    orientation="h",
                    marker={
                        "color": [
                            COLORS["danger"],
                            COLORS["warning"],
                            COLORS["accent2"],
                            COLORS["accent"],
                            COLORS["success"],
                            COLORS["muted"],
                        ][: len(reason_counts)]
                    },
                    name="Failures",
                )
            ]
        )
        reason_fig = plotly_dark_layout(
            reason_fig,
            title="Failures by Reason",
            height=300,
        )
        st.plotly_chart(reason_fig, use_container_width=True)

    with col2:
        model_counts = failed["model_used"].value_counts()
        model_fig = go.Figure(
            data=[
                go.Pie(
                    labels=model_counts.index,
                    values=model_counts.values,
                    hole=0.55,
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
        model_fig = plotly_dark_layout(
            model_fig,
            title="Failures by Model",
            height=300,
        )
        st.plotly_chart(model_fig, use_container_width=True)

    selected_reason = st.selectbox(
        "Filter by Failure Reason",
        ["All"] + sorted(failed["failure_reason"].dropna().unique().tolist()),
    )
    if selected_reason != "All":
        failed = failed[failed["failure_reason"] == selected_reason]

    st.markdown(
        f"""
        <div style="color:{COLORS["muted"]};font-family:IBM Plex Mono,monospace;font-size:12px;margin:8px 0 16px;">
            Showing {len(failed)} failed traces
        </div>
        """,
        unsafe_allow_html=True,
    )

    for _, row in failed.head(25).iterrows():
        with st.expander(f'FAILED [{row["trace_id"]}] {_truncate(row["user_question"], 65)}'):
            reason_col, latency_col, prompt_col, cost_col, feedback_col = st.columns(5)
            reason = str(row["failure_reason"])
            reason_color = REASON_COLORS.get(reason, COLORS["danger"])

            with reason_col:
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">REASON</div>
                    {badge(reason.upper(), reason_color)}
                    """,
                    unsafe_allow_html=True,
                )

            with latency_col:
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">LATENCY</div>
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["danger"]};font-weight:700;">{row["latency_ms"]}ms</div>
                    """,
                    unsafe_allow_html=True,
                )

            with prompt_col:
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">PROMPT VER</div>
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["accent"]};font-weight:700;">{row["prompt_version"]}</div>
                    """,
                    unsafe_allow_html=True,
                )

            with cost_col:
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">COST</div>
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["accent2"]};font-weight:700;">${row["cost_usd"]:.5f}</div>
                    """,
                    unsafe_allow_html=True,
                )

            with feedback_col:
                feedback_icon = "POS" if row["user_feedback"] == 1 else "NEG" if row["user_feedback"] == -1 else "NEU"
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">FEEDBACK</div>
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["text"]};font-size:12px;font-weight:700;">{feedback_icon}</div>
                    """,
                    unsafe_allow_html=True,
                )

            question_col, response_col = st.columns(2)
            with question_col:
                st.markdown(
                    f"""
                    <div style="background:{COLORS["surface"]};border:1px solid {COLORS["border"]};border-radius:8px;padding:12px;">
                        <div style="color:{COLORS["accent"]};font-family:IBM Plex Mono,monospace;font-size:11px;font-weight:700;">USER QUESTION</div>
                        <div style="color:{COLORS["text"]};font-family:IBM Plex Mono,monospace;font-size:12px;margin-top:6px;">{row["user_question"]}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with response_col:
                st.markdown(
                    f"""
                    <div style="background:{COLORS["danger"]}22;border:1px solid {COLORS["danger"]};border-radius:8px;padding:12px;">
                        <div style="color:{COLORS["danger"]};font-family:IBM Plex Mono,monospace;font-size:11px;font-weight:700;">AI RESPONSE (FAILED)</div>
                        <div style="color:{COLORS["text"]};font-family:IBM Plex Mono,monospace;font-size:12px;margin-top:6px;">{_truncate(row["llm_response"], 200)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            chunks_color = COLORS["danger"] if row["num_chunks_retrieved"] == 0 else COLORS["success"]
            st.markdown(
                f"""
                <div style="margin-top:10px;">
                    {_score_badge("Faithfulness", row["faithfulness_score"])}
                    {_score_badge("Hallucination Risk", row["hallucination_risk"], reverse=True)}
                    {badge(f'Chunks Retrieved: {row["num_chunks_retrieved"]}', chunks_color)}
                </div>
                """,
                unsafe_allow_html=True,
            )
