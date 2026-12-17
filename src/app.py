from pathlib import Path

import streamlit as st

from save_context import load_locale, resolve_save_path

st.set_page_config(layout="wide")

if "fm_save_path" not in st.session_state:
    resolved_path = resolve_save_path()
    if not resolved_path.exists():
        st.error(f"Save file not found: {resolved_path}")
        st.stop()
    st.session_state["fm_save_path"] = str(resolved_path)

if "lang" not in st.session_state:
    st.session_state["lang"] = "ja"

with st.sidebar:
    st.selectbox(
        "Language",
        options=["ja", "en"],
        key="lang",
    )
    st.caption(f"Save: `{Path(st.session_state['fm_save_path']).name}`")

t = load_locale(st.session_state["lang"])

page = st.navigation(
    [
        st.Page(
            "app_pages/league_analysis.py",
            title=t.get("navigation.league_analysis", "League Analysis"),
            icon=":material/leaderboard:",
            default=True,
            help=(
                "Analyze league standings, club stats scatter/percentiles/trends, "
                "and league-wide player style comparisons."
            ),
        ),
        st.Page(
            "app_pages/managed_club.py",
            title=t.get("navigation.managed_club", "Managed Club"),
            icon=":material/shield:",
            help=(
                "Inspect your managed club's squad usage, depth, season performance, "
                "contracts, wages, finances, and injury history from the active save file."
            ),
        ),
    ],
    position="top",
)

page.run()
