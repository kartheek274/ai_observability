import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.helpers import COLORS, badge, kpi_card, plotly_dark_layout, section_header


ALERT_RULES = [
    {
        "id": "ALT-001",
        "name": "High Latency Spike",
        "condition": lambda df: df[df["latency_ms"] > 5000],
        "severity": "CRITICAL",
        "color": COLORS["danger"],
        "icon": "LAT",
    },
    {
        "id": "ALT-002",
        "name": "Hallucination Risk > 0.7",
        "condition": lambda df: df[df["hallucination_risk"] > 0.7],
        "severity": "HIGH",
        "color": COLORS["danger"],
        "icon": "RISK",
    },
    {
        "id": "ALT-003",
        "name": "Retrieval Failure",
        "condition": lambda df: df[df["num_chunks_retrieved"] == 0],
        "severity": "HIGH",
        "color": COLORS["warning"],
        "icon": "RET",
    },
    {
        "id": "ALT-004",
        "name": "Cost Spike (>$0.05)",
        "condition": lambda df: df[df["cost_usd"] > 0.05],
        "severity": "MEDIUM",
        "color": COLORS["warning"],
        "icon": "COST",
    },
    {
        "id": "ALT-005",
        "name": "Prompt Regression",
        "condition": lambda df: df[
            (df["prompt_version"] == "v2.0") & (df["faithfulness_score"] < 0.6)
        ],
        "severity": "HIGH",
        "color": COLORS["danger"],
        "icon": "PRM",
    },
    {
        "id": "ALT-006",
        "name": "Negative User Feedback",
        "condition": lambda df: df[df["user_feedback"] == -1],
        "severity": "MEDIUM",
        "color": COLORS["warning"],
        "icon": "FBK",
    },
    {
        "id": "ALT-007",
        "name": "Tool Call Failure",
        "condition": lambda df: df[df["failure_reason"] == "tool_failure"],
        "severity": "HIGH",
        "color": COLORS["danger"],
        "icon": "TOOL",
    },
    {
        "id": "ALT-008",
        "name": "Low Similarity Score (<0.5)",
        "condition": lambda df: df[df["avg_similarity_score"] < 0.5],
        "severity": "LOW",
        "color": COLORS["muted"],
        "icon": "SIM",
    },
]


SEVERITY_COLORS = {
    "CRITICAL": COLORS["danger"],
    "HIGH": COLORS["warning"],
    "MEDIUM": COLORS["accent2"],
    "LOW": COLORS["muted"],
}


def _truncate(text, limit):
    text = str(text)
    return text if len(text) <= limit else f"{text[:limit]}..."


def _incident_reason(row):
    if row["failure_reason"] == "tool_failure":
        return "TOOL FAILURE"
    if row["hallucination_risk"] > 0.7:
        return "HIGH HALLUCINATION RISK"
    if row["latency_ms"] > 5000:
        return "HIGH LATENCY"
    return "CRITICAL SIGNAL"


def render(df):
    dated = df.copy()
    dated["date"] = pd.to_datetime(dated["timestamp"]).dt.date

    evaluated_rules = []
    for rule in ALERT_RULES:
        hits_df = rule["condition"](df)
        evaluated_rules.append({**rule, "hits": len(hits_df), "active": len(hits_df) > 0})

    section_header(
        "Alerts Center",
        "SOC-style real-time rule engine monitoring all AI pipeline signals",
    )

    active_alerts = sum(rule["active"] for rule in evaluated_rules)
    critical_alerts = sum(
        rule["active"] and rule["severity"] == "CRITICAL" for rule in evaluated_rules
    )
    high_alerts = sum(
        rule["active"] and rule["severity"] == "HIGH" for rule in evaluated_rules
    )
    medium_low_alerts = sum(
        rule["active"] and rule["severity"] in ["MEDIUM", "LOW"]
        for rule in evaluated_rules
    )

    kpi_cols = st.columns(4)
    kpis = [
        ("Active Alerts", active_alerts, COLORS["danger"]),
        ("Critical", critical_alerts, COLORS["danger"]),
        ("High", high_alerts, COLORS["warning"]),
        ("Medium/Low", medium_low_alerts, COLORS["muted"]),
    ]

    for col, (label, value, color) in zip(kpi_cols, kpis):
        with col:
            st.markdown(
                kpi_card(label=label, value=value, color=color),
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

    for rule in evaluated_rules:
        active = rule["active"]
        if not active:
            status_icon = "OK"
        elif rule["severity"] == "CRITICAL":
            status_icon = "CRIT"
        elif rule["severity"] == "HIGH":
            status_icon = "HIGH"
        else:
            status_icon = "MED"

        background_color = f'{rule["color"]}22' if active else f'{rule["color"]}11'
        border_color = rule["color"] if active else COLORS["success"]

        st.markdown(
            f"""
            <div style="
                display:flex;
                align-items:center;
                justify-content:space-between;
                gap:16px;
                background:{background_color};
                border-left:4px solid {border_color};
                border-radius:8px;
                padding:12px 16px;
                margin:6px 0;
            ">
                <div style="display:flex;align-items:center;gap:10px;min-width:0;">
                    <span style="color:{border_color};font-family:IBM Plex Mono,monospace;font-size:11px;font-weight:700;min-width:34px;">{status_icon}</span>
                    <span style="color:{rule["color"]};font-family:IBM Plex Mono,monospace;font-size:11px;font-weight:700;min-width:34px;">{rule["icon"]}</span>
                    <div>
                        <div style="color:{COLORS["text"]};font-family:Inter,sans-serif;font-weight:700;">{rule["name"]}</div>
                        <div style="color:{COLORS["muted"]};font-family:IBM Plex Mono,monospace;font-size:11px;">{rule["id"]}</div>
                    </div>
                </div>
                <div style="display:flex;align-items:center;gap:12px;white-space:nowrap;">
                    {badge(rule["severity"], SEVERITY_COLORS[rule["severity"]])}
                    <span style="color:{rule["color"]};font-family:IBM Plex Mono,monospace;font-weight:700;">{rule["hits"]} hits</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    col1, col2 = st.columns(2)

    with col1:
        active_by_severity = pd.Series(
            [rule["severity"] for rule in evaluated_rules if rule["active"]]
        ).value_counts()
        severity_order = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
        active_by_severity = active_by_severity.reindex(severity_order, fill_value=0)
        severity_fig = go.Figure(
            data=[
                go.Bar(
                    x=active_by_severity.index,
                    y=active_by_severity.values,
                    marker={
                        "color": [SEVERITY_COLORS[severity] for severity in active_by_severity.index]
                    },
                    name="Active Alerts",
                )
            ]
        )
        severity_fig = plotly_dark_layout(
            severity_fig,
            title="Alert Distribution by Severity",
            height=280,
        )
        st.plotly_chart(severity_fig, use_container_width=True)

    with col2:
        daily_failures = (
            dated[dated["is_failed"] == True].groupby("date").size().rename("Failures")
        )
        daily_latency = (
            dated[dated["latency_ms"] > 5000]
            .groupby("date")
            .size()
            .rename("High Latency")
        )
        signals = (
            pd.concat([daily_failures, daily_latency], axis=1, join="outer")
            .fillna(0)
            .sort_index()
        )
        signals_fig = go.Figure()
        signals_fig.add_trace(
            go.Scatter(
                x=signals.index,
                y=signals["Failures"],
                mode="lines",
                name="Failures",
                line={"color": COLORS["danger"], "width": 2},
            )
        )
        signals_fig.add_trace(
            go.Scatter(
                x=signals.index,
                y=signals["High Latency"],
                mode="lines",
                name="High Latency",
                line={"color": COLORS["warning"], "width": 2},
            )
        )
        signals_fig = plotly_dark_layout(
            signals_fig,
            title="Alert Signals Over Time",
            height=280,
        )
        st.plotly_chart(signals_fig, use_container_width=True)

    st.markdown(
        f"""
        <h4 style="color:{COLORS["text"]};font-family:Inter,sans-serif;font-weight:700;margin:18px 0 10px;">
            RECENT CRITICAL INCIDENTS
        </h4>
        """,
        unsafe_allow_html=True,
    )

    incidents = dated[
        (dated["hallucination_risk"] > 0.7)
        | (dated["latency_ms"] > 5000)
        | (dated["failure_reason"] == "tool_failure")
    ].sort_values("timestamp", ascending=False)

    for _, row in incidents.head(10).iterrows():
        timestamp = pd.to_datetime(row["timestamp"]).strftime("%Y-%m-%d %H:%M")
        st.markdown(
            f"""
            <div style="
                display:grid;
                grid-template-columns:150px 1fr auto;
                align-items:center;
                gap:12px;
                background:{COLORS["danger"]}11;
                border:1px solid {COLORS["danger"]}33;
                border-radius:8px;
                padding:10px 12px;
                margin:6px 0;
            ">
                <div style="color:{COLORS["muted"]};font-family:IBM Plex Mono,monospace;font-size:11px;">{timestamp}</div>
                <div style="color:{COLORS["text"]};font-family:IBM Plex Mono,monospace;font-size:12px;">{_truncate(row["user_question"], 60)}</div>
                <div style="color:{COLORS["danger"]};font-family:IBM Plex Mono,monospace;font-size:11px;font-weight:700;">{_incident_reason(row)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
