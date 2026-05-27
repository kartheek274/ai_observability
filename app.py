import streamlit as st


st.set_page_config(
    page_title="AI Observability Platform",
    page_icon=":bar_chart:",
    layout="wide",
    initial_sidebar_state="expanded",
)

import os
import sys


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.helpers import COLORS, apply_theme, load_data


apply_theme()
df = load_data()

PAGES = {
    "Overview": "overview",
    "Trace Explorer": "trace_explorer",
    "RAG Monitoring": "rag_monitoring",
    "Quality Evaluation": "quality_eval",
    "Bad Answers": "bad_answers",
    "Cost Analytics": "cost_analytics",
    "Alerts Center": "alerts",
}

if "page" not in st.session_state:
    st.session_state.page = "overview"

with st.sidebar:
    st.markdown(
        f"""
        <div style="border-bottom:1px solid {COLORS["border"]};padding-bottom:16px;margin-bottom:16px;">
            <div style="color:{COLORS["text"]};font-family:Inter,sans-serif;font-size:18px;font-weight:700;">
                AI Observability
            </div>
            <div style="width:36px;height:2px;background:{COLORS["accent2"]};margin:9px 0 8px;"></div>
            <div style="color:{COLORS["muted"]};font-family:IBM Plex Mono,monospace;font-size:10px;">
                COMMERCIAL BANKING CONTROL TOWER
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for label, page_key in PAGES.items():
        if st.sidebar.button(label, use_container_width=True):
            st.session_state.page = page_key
            st.rerun()

    st.markdown(
        f"""
        <div style="
            color:{COLORS["muted"]};
            font-family:IBM Plex Mono,monospace;
            font-size:10px;
            line-height:1.8;
            margin-top:28px;
            border-top:1px solid {COLORS["border"]};
            padding-top:14px;
        ">
            <div>{len(df)} traces monitored</div>
            <div>Commercial Banking</div>
            <div>Synthetic dataset</div>
            <div>Streamlit observability console</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

if st.session_state.page == "overview":
    from pages.overview import render

    render(df)
elif st.session_state.page == "trace_explorer":
    from pages.trace_explorer import render

    render(df)
elif st.session_state.page == "rag_monitoring":
    from pages.rag_monitoring import render

    render(df)
elif st.session_state.page == "quality_eval":
    from pages.quality_eval import render

    render(df)
elif st.session_state.page == "bad_answers":
    from pages.bad_answers import render

    render(df)
elif st.session_state.page == "cost_analytics":
    from pages.cost_analytics import render

    render(df)
elif st.session_state.page == "alerts":
    from pages.alerts import render

    render(df)
