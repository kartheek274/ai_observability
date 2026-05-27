import os
import sys
import json

import plotly.graph_objects as go
import streamlit as st


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.helpers import COLORS, badge, plotly_dark_layout, section_header


def _truncate(text, limit):
    text = str(text)
    return text if len(text) <= limit else f"{text[:limit]}..."


def render(df):
    section_header(
        "Trace Explorer",
        "End-to-end request pipeline viewer - drill into any AI call",
    )

    model_col, status_col, intent_col = st.columns(3)

    with model_col:
        selected_model = st.selectbox(
            "Filter by Model",
            ["All"] + sorted(df["model_used"].dropna().unique().tolist()),
        )

    with status_col:
        selected_status = st.selectbox(
            "Filter by Status",
            ["All", "Success", "Failed"],
        )

    with intent_col:
        selected_intent = st.selectbox(
            "Filter by Intent",
            ["All"] + sorted(df["intent"].dropna().unique().tolist()),
        )

    filtered = df.copy()
    if selected_model != "All":
        filtered = filtered[filtered["model_used"] == selected_model]
    if selected_status == "Success":
        filtered = filtered[filtered["is_failed"] == False]
    elif selected_status == "Failed":
        filtered = filtered[filtered["is_failed"] == True]
    if selected_intent != "All":
        filtered = filtered[filtered["intent"] == selected_intent]

    st.markdown(
        f"""
        <div style="color:{COLORS["muted"]};font-family:IBM Plex Mono,monospace;font-size:12px;margin:8px 0 16px;">
            Showing {len(filtered)} of {len(df)} traces
        </div>
        """,
        unsafe_allow_html=True,
    )

    top_latency = filtered.head(20).copy()
    top_latency["question_label"] = top_latency["user_question"].apply(
        lambda question: _truncate(question, 40)
    )

    latency_fig = go.Figure(
        data=[
            go.Bar(
                y=top_latency["question_label"],
                x=top_latency["latency_ms"],
                orientation="h",
                marker={
                    "color": top_latency["latency_ms"],
                    "colorscale": [
                        [0, COLORS["success"]],
                        [0.5, COLORS["warning"]],
                        [1, COLORS["danger"]],
                    ],
                    "colorbar": {"title": "ms"},
                },
                name="Latency",
            )
        ]
    )
    latency_fig.update_layout(yaxis={"autorange": "reversed"})
    latency_fig = plotly_dark_layout(
        latency_fig,
        title="Latency Waterfall - Top 20 Traces",
        height=400,
    )
    st.plotly_chart(latency_fig, use_container_width=True)

    for _, row in filtered.head(30).iterrows():
        status_icon = "FAILED" if row["is_failed"] else "SUCCESS"
        expander_title = (
            f'{status_icon} [{row["trace_id"]}] {_truncate(row["user_question"], 70)}'
        )

        with st.expander(expander_title):
            status_card, latency_card, model_card, cost_card = st.columns(4)
            latency_color = COLORS["success"]
            if row["latency_ms"] > 5000:
                latency_color = COLORS["danger"]
            elif row["latency_ms"] > 2000:
                latency_color = COLORS["warning"]

            with status_card:
                status_text = "FAILED" if row["is_failed"] else "SUCCESS"
                status_color = COLORS["danger"] if row["is_failed"] else COLORS["success"]
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">STATUS</div>
                    {badge(status_text, status_color)}
                    """,
                    unsafe_allow_html=True,
                )

            with latency_card:
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">LATENCY</div>
                    <div style="font-family:IBM Plex Mono,monospace;color:{latency_color};font-weight:700;">{row["latency_ms"]}ms</div>
                    """,
                    unsafe_allow_html=True,
                )

            with model_card:
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">MODEL</div>
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["accent"]};font-weight:700;">{row["model_used"]}</div>
                    """,
                    unsafe_allow_html=True,
                )

            with cost_card:
                st.markdown(
                    f"""
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["muted"]};font-size:11px;">COST</div>
                    <div style="font-family:IBM Plex Mono,monospace;color:{COLORS["accent2"]};font-weight:700;">${row["cost_usd"]:.5f}</div>
                    """,
                    unsafe_allow_html=True,
                )

            llm_color = COLORS["danger"] if row["is_failed"] else COLORS["success"]
            steps = [
                ("USER QUERY", COLORS["accent"], row["user_question"]),
                (
                    "INTENT ROUTER",
                    COLORS["accent2"],
                    f'{row["intent"]} · prompt {row["prompt_version"]}',
                ),
                (
                    "RETRIEVER",
                    COLORS["warning"],
                    f'{row["num_chunks_retrieved"]} chunks · avg similarity {row["avg_similarity_score"]:.3f}',
                ),
                (
                    "LLM CALL",
                    llm_color,
                    f'{row["model_used"]} · {row["total_tokens"]} tokens · {row["latency_ms"]}ms',
                ),
                ("RESPONSE", COLORS["text"], f'{_truncate(row["llm_response"], 120)}'),
            ]

            for label, color, content in steps:
                st.markdown(
                    f"""
                    <div style="
                        border-left:3px solid {color};
                        padding:6px 12px;
                        margin:4px 0;
                        background:{COLORS["surface"]};
                        border-radius:0 6px 6px 0;
                    ">
                        <div style="color:{color};font-family:IBM Plex Mono,monospace;font-size:11px;font-weight:700;">{label}</div>
                        <div style="color:{COLORS["text"]};font-family:IBM Plex Mono,monospace;font-size:12px;margin-top:2px;">{content}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            if row["is_failed"] and row["failure_reason"]:
                st.markdown(
                    f"""
                    <div style="
                        border:1px solid {COLORS["danger"]};
                        background:{COLORS["danger"]}22;
                        color:{COLORS["danger"]};
                        border-radius:6px;
                        padding:10px 12px;
                        margin:10px 0;
                        font-family:IBM Plex Mono,monospace;
                        font-size:12px;
                        font-weight:700;
                    ">
                        ⚠️ FAILURE REASON: {str(row["failure_reason"]).upper()}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            trace_json = row.to_dict()
            trace_json["timestamp"] = str(trace_json["timestamp"])
            st.download_button(
                label="Download Trace JSON",
                data=json.dumps(trace_json, indent=2),
                file_name=f'{row["trace_id"]}.json',
                mime="application/json",
                key=f'download_trace_{row["trace_id"]}',
            )
