"""Loads the stylesheets in assets/styles once and injects them on every rerun."""

import streamlit as st

from event_planner.config import STYLES_DIR


@st.cache_resource
def _stylesheet() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(STYLES_DIR.glob("*.css")))


def inject_styles() -> None:
    st.markdown(f"<style>{_stylesheet()}</style>", unsafe_allow_html=True)
