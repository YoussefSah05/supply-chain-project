import os
import streamlit as st


def load_css():
    base_dir = os.path.dirname(os.path.dirname(__file__))  # project root
    css_path = os.path.join(base_dir, "web", "style.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


def badge(text: str, kind: str = "info"):
    # kinds: info, success, warning, danger
    st.markdown(f'<span class="badge badge-{kind}">{text}</span>', unsafe_allow_html=True)


def kpi(label: str, value: str, hint: str | None = None):
    hint_html = f'<div class="kpi-hint">{hint}</div>' if hint else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {hint_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def section(title: str, subtitle: str | None = None):
    sub = f'<div class="section-subtitle">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="section">
          <div class="section-title">{title}</div>
          {sub}
        </div>
        """,
        unsafe_allow_html=True,
    )


def topbar(title: str, subtitle: str = ""):
    st.markdown(
        f"""
        <div class="topbar">
          <div>
            <div class="topbar-title">{title}</div>
            <div class="topbar-subtitle">{subtitle}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_shell(page_title: str, page_subtitle: str = ""):
    """
    Call once per page (or once near the top of app.py).
    It loads CSS + draws the top header and source badge.
    """
    load_css()
    topbar(page_title, page_subtitle)

    # Source badge (internal vs override)
    overrides_on = st.session_state.get("data_overrides") is not None
    with st.container():
        st.markdown('<div class="badge-row">', unsafe_allow_html=True)
        if overrides_on:
            badge("OVERRIDE ACTIVE", "warning")
        else:
            badge("INTERNAL DATA", "success")
        st.markdown("</div>", unsafe_allow_html=True)


def sidebar_brand(app_name="Supply Chain Globe"):
    st.sidebar.markdown(
        f"""
        <div class="sidebar-brand">
          <div class="sidebar-brand-title">{app_name}</div>
          <div class="sidebar-brand-subtitle">Analytics • Flows • Forecast</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
