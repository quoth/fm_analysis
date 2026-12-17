from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path

import fmsave
import pandas as pd
import streamlit as st

from utils.flatten import flatten_dict

BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__))).parent

POSITION_ORDER = {
    "GK": 0,
    "DC": 1,
    "DR": 2,
    "DL": 3,
    "WBR": 4,
    "WBL": 5,
    "DM": 6,
    "MR": 7,
    "MC": 8,
    "ML": 9,
    "AMR": 10,
    "AMC": 11,
    "AML": 12,
    "STC": 13,
}

BASE_SQUAD_COLUMNS = [
    "player_uid",
    "player_name",
    "position",
    "on_loan",
    "contract_squad_status",
    "starts",
    "substitute_appearances",
    "minutes",
    "goals",
    "assists",
    "yellow_cards",
    "red_cards",
    "average_rating",
    "fouls_made",
    "fouls_against",
]

RAW_TABLE_NESTED_COLUMNS = ["home", "away", "first_half", "second_half", "rounds_per_venue", "matches", "unknown"]

INJURY_KEEP_COLUMNS = [
    "kind",
    "player_uid",
    "player_name",
    "date",
    "team_id",
    "club_uid",
    "club_name",
    "team_slot",
    "type_name",
    "cause",
    "severity",
]


def resolve_save_path() -> Path:
    """Resolve the active .fm save path from CLI args or the bundled sample save."""
    if sys.argv and len(sys.argv) > 1 and sys.argv[-1].endswith(".fm"):
        return Path(sys.argv[-1])
    return BASE_DIR.joinpath("data", "example_26_27.fm")


@st.cache_resource(max_entries=2)
def open_career_save(save_path: str):
    return fmsave.open(save_path)


@st.cache_data(max_entries=4, show_spinner="Loading injury records...")
def load_all_injuries_df(save_path: str) -> pd.DataFrame:
    """Load and cache all injury records from the save once for fast per-club and per-league filtering."""
    career_save = open_career_save(save_path)
    injuries = career_save.injuries().to_pandas()
    if injuries.empty:
        return pd.DataFrame()
    cols = [c for c in INJURY_KEEP_COLUMNS if c in injuries.columns]
    return injuries[cols].copy()


@st.cache_data(max_entries=8)
def load_locale(lang: str) -> dict[str, str]:
    locale_file_path = BASE_DIR.joinpath("data", f"{lang}.toml")
    if not locale_file_path.exists():
        return {}
    with open(locale_file_path, "rb") as f:
        raw_data = tomllib.load(f)
    return flatten_dict(raw_data)


def get_locale_map() -> dict[str, str]:
    return load_locale(st.session_state.get("lang", "ja"))


def _humanize_column(col: str) -> str:
    clean = col.removeprefix("attributes_")
    return clean.replace("_", " ").title()


def translate_dataframe_columns(
    df: pd.DataFrame,
    locale_map: dict[str, str],
    *,
    prefix: str = "columns",
) -> pd.DataFrame:
    """Return a copy of ``df`` with localized column headers while avoiding duplicates."""
    if df.empty and len(df.columns) == 0:
        return df

    rename_map: dict[str, str] = {}
    used_names: set[str] = set()
    for col in df.columns:
        if col == "view":
            used_names.add(col)
            continue
        label = locale_map.get(f"{prefix}.{col}") or locale_map.get(f"columns.{col}")
        if label is None and col.startswith("attributes_"):
            attr_key = col.removeprefix("attributes_")
            label = locale_map.get(f"attributes.{attr_key}")
        elif label is None:
            label = locale_map.get(f"attributes.{col}")

        candidate = label or _humanize_column(col)
        if candidate in used_names:
            candidate = col
        used_names.add(candidate)
        if candidate != col:
            rename_map[col] = candidate

    return df.rename(columns=rename_map) if rename_map else df
