from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
import plotly.graph_objects as go

from player_radar import _add_derived_player_metrics
from theme_palette import (
    CRIMSON,
    GRID_LINE,
    LEADER_DEFAULT,
    LEADER_HIGHLIGHT,
    POSITION_COLORS,
    REF_LINE,
    TEXT_MUTED,
    TEXT_PRIMARY,
    WHITE,
)


@dataclass(frozen=True)
class PlayerMetricDef:
    column: str
    label: str
    style: str
    unit: str = ""
    decimals: int = 2
    lower_is_better: bool = False

    def format_value(self, value: float) -> str:
        if pd.isna(value):
            return "-"
        formatted = f"{value:.{self.decimals}f}"
        if self.unit == "%":
            return f"{formatted}%"
        if self.unit:
            return f"{formatted} {self.unit}"
        return formatted


POSITION_GROUPS: dict[str, tuple[str, ...]] = {
    "All outfield": ("DC", "DR", "DL", "WBR", "WBL", "DM", "MR", "MC", "ML", "AMR", "AMC", "AML", "STC"),
    "DF (Center backs)": ("DC",),
    "SB (Fullbacks / Wingbacks)": ("DR", "DL", "WBR", "WBL"),
    "DM (Defensive mids)": ("DM",),
    "CM (Central mids)": ("MC",),
    "AM (Attacking mids)": ("AMC",),
    "WG (Wingers)": ("AML", "AMR", "ML", "MR"),
    "FW (Strikers)": ("STC",),
    "GK (Goalkeepers)": ("GK",),
}

POSITION_COLOR_ORDER: tuple[str, ...] = ("GK", "DF", "SB", "DM", "CM", "WG", "AM", "FW")

POSITION_BUCKET_MAP: dict[str, str] = {
    "GK": "GK",
    "DC": "DF",
    "DR": "SB",
    "DL": "SB",
    "WBR": "SB",
    "WBL": "SB",
    "DM": "DM",
    "MC": "CM",
    "ML": "WG",
    "MR": "WG",
    "AML": "WG",
    "AMR": "WG",
    "AMC": "AM",
    "STC": "FW",
}

PLAYER_METRICS: dict[str, PlayerMetricDef] = {
    # Attacking style
    "shots_per_90": PlayerMetricDef("shots_per_90", "Shots / 90", "Attacking style", decimals=2),
    "expected_goals_per_shot": PlayerMetricDef("expected_goals_per_shot", "xG / shot", "Attacking style", decimals=3),
    "non_penalty_expected_goals_per_90": PlayerMetricDef(
        "non_penalty_expected_goals_per_90", "npxG / 90", "Attacking style", decimals=2
    ),
    "goals_per_90": PlayerMetricDef("goals_per_90", "Goals / 90", "Attacking style", decimals=2),
    "shots_on_target_percent": PlayerMetricDef(
        "shots_on_target_percent", "Shots on target %", "Attacking style", unit="%", decimals=1
    ),
    "conversion_percent": PlayerMetricDef(
        "conversion_percent", "Shot conversion %", "Attacking style", unit="%", decimals=1
    ),
    # Creation & dribbling
    "expected_assists_per_90": PlayerMetricDef(
        "expected_assists_per_90", "xA / 90", "Creation & dribbling", decimals=2
    ),
    "open_play_key_passes_per_90": PlayerMetricDef(
        "open_play_key_passes_per_90", "Open-play key passes / 90", "Creation & dribbling", decimals=2
    ),
    "clear_cut_chances_created_per_90": PlayerMetricDef(
        "clear_cut_chances_created_per_90", "Big chances created / 90", "Creation & dribbling", decimals=2
    ),
    "dribbles_per_90": PlayerMetricDef("dribbles_per_90", "Dribbles / 90", "Creation & dribbling", decimals=2),
    "open_play_crosses_completed_per_90": PlayerMetricDef(
        "open_play_crosses_completed_per_90", "Open-play crosses cmp / 90", "Creation & dribbling", decimals=2
    ),
    "fouls_against_per_90": PlayerMetricDef(
        "fouls_against_per_90", "Fouls drawn / 90", "Creation & dribbling", decimals=2
    ),
    # Passing style
    "passes_attempted_per_90": PlayerMetricDef(
        "passes_attempted_per_90", "Passes attempted / 90", "Passing style", decimals=1
    ),
    "passes_completed_per_90": PlayerMetricDef(
        "passes_completed_per_90", "Passes completed / 90", "Passing style", decimals=1
    ),
    "pass_completion_percent": PlayerMetricDef(
        "pass_completion_percent", "Pass accuracy %", "Passing style", unit="%", decimals=1
    ),
    "progressive_passes_per_90": PlayerMetricDef(
        "progressive_passes_per_90", "Progressive passes / 90", "Passing style", decimals=2
    ),
    # Defensive style
    "tackles_completed_per_90": PlayerMetricDef(
        "tackles_completed_per_90", "Tackles won / 90", "Defensive style", decimals=2
    ),
    "tackle_completion_percent": PlayerMetricDef(
        "tackle_completion_percent", "Tackle win %", "Defensive style", unit="%", decimals=1
    ),
    "interceptions_per_90": PlayerMetricDef(
        "interceptions_per_90", "Interceptions / 90", "Defensive style", decimals=2
    ),
    "possession_won_per_90": PlayerMetricDef(
        "possession_won_per_90", "Possession won / 90", "Defensive style", decimals=2
    ),
    "blocks_per_90": PlayerMetricDef("blocks_per_90", "Blocks / 90", "Defensive style", decimals=2),
    "clearances_per_90": PlayerMetricDef("clearances_per_90", "Clearances / 90", "Defensive style", decimals=2),
    # Pressing & work rate
    "pressures_completed_per_90": PlayerMetricDef(
        "pressures_completed_per_90", "Pressures completed / 90", "Pressing & work rate", decimals=2
    ),
    "distance_km_per_90": PlayerMetricDef(
        "distance_km_per_90", "Distance / 90", "Pressing & work rate", unit="km", decimals=2
    ),
    "high_intensity_sprints_per_90": PlayerMetricDef(
        "high_intensity_sprints_per_90", "High-intensity sprints / 90", "Pressing & work rate", decimals=1
    ),
    # Aerial & duels
    "aerial_challenges_attempted_per_90": PlayerMetricDef(
        "aerial_challenges_attempted_per_90", "Aerial duels / 90", "Aerial & duels", decimals=2
    ),
    "headers_won_per_90": PlayerMetricDef("headers_won_per_90", "Headers won / 90", "Aerial & duels", decimals=2),
    "headers_won_percent": PlayerMetricDef(
        "headers_won_percent", "Aerial win %", "Aerial & duels", unit="%", decimals=1
    ),
    # Goalkeeping
    "expected_goals_prevented_per_90": PlayerMetricDef(
        "expected_goals_prevented_per_90", "xG prevented / 90", "Goalkeeping", decimals=2
    ),
    "save_percent": PlayerMetricDef("save_percent", "Save %", "Goalkeeping", unit="%", decimals=1),
    "goals_allowed_per_90": PlayerMetricDef(
        "goals_allowed_per_90", "Goals conceded / 90", "Goalkeeping", decimals=2, lower_is_better=True
    ),
    "clean_sheet_pct": PlayerMetricDef("clean_sheet_pct", "Clean sheet %", "Goalkeeping", unit="%", decimals=1),
}

STYLE_PRESETS: dict[str, dict[str, Any]] = {
    "Attacking style": {
        "x": "shots_per_90",
        "y": "expected_goals_per_shot",
        "diagonal": False,
        "gk_only": False,
        "leaders": [
            "non_penalty_expected_goals_per_90",
            "goals_per_90",
            "shots_per_90",
            "expected_goals_per_shot",
        ],
        "description": "Shot volume vs. shot quality: top-right players combine frequent shooting with high-value chances.",
    },
    "Finishing": {
        "x": "non_penalty_expected_goals_per_90",
        "y": "goals_per_90",
        "diagonal": True,
        "gk_only": False,
        "leaders": [
            "goals_per_90",
            "non_penalty_expected_goals_per_90",
            "shots_on_target_percent",
            "conversion_percent",
        ],
        "description": "Goal output vs. non-penalty xG: players above the diagonal outperform their expected goal quality.",
    },
    "Creation & dribbling": {
        "x": "open_play_key_passes_per_90",
        "y": "dribbles_per_90",
        "diagonal": False,
        "gk_only": False,
        "leaders": [
            "expected_assists_per_90",
            "open_play_key_passes_per_90",
            "dribbles_per_90",
            "clear_cut_chances_created_per_90",
        ],
        "description": "Separates pass-first creators (bottom-right), ball-carriers (top-left), and dual threats (top-right).",
    },
    "Passing style": {
        "x": "passes_attempted_per_90",
        "y": "progressive_passes_per_90",
        "size": "open_play_key_passes_per_90",
        "diagonal": False,
        "gk_only": False,
        "leaders": [
            "progressive_passes_per_90",
            "open_play_key_passes_per_90",
            "passes_attempted_per_90",
            "pass_completion_percent",
            "passes_completed_per_90",
        ],
        "description": "Passing volume vs. vertical progression; bubble size reflects open-play key passes / 90.",
    },
    "Defensive style": {
        "x": "tackles_completed_per_90",
        "y": "interceptions_per_90",
        "diagonal": False,
        "gk_only": False,
        "leaders": [
            "tackles_completed_per_90",
            "interceptions_per_90",
            "possession_won_per_90",
            "clearances_per_90",
            "blocks_per_90",
        ],
        "description": "Ball-winning tacklers (right) vs. proactive lane-readers (top); top-right players dominate both.",
    },
    "Pressing & work rate": {
        "x": "pressures_completed_per_90",
        "y": "distance_km_per_90",
        "diagonal": False,
        "gk_only": False,
        "leaders": [
            "pressures_completed_per_90",
            "distance_km_per_90",
            "high_intensity_sprints_per_90",
            "possession_won_per_90",
        ],
        "description": "Pressing output vs. ground covered per 90: identifies relentless pressing engines.",
    },
    "Aerial & duels": {
        "x": "aerial_challenges_attempted_per_90",
        "y": "headers_won_percent",
        "diagonal": False,
        "gk_only": False,
        "leaders": [
            "headers_won_per_90",
            "headers_won_percent",
            "aerial_challenges_attempted_per_90",
            "tackle_completion_percent",
        ],
        "description": "Aerial volume vs. win rate: top-right players are high-volume, dominant aerial winners.",
    },
    "Goalkeeping": {
        "x": "expected_goals_prevented_per_90",
        "y": "pass_completion_percent",
        "diagonal": False,
        "gk_only": True,
        "leaders": [
            "expected_goals_prevented_per_90",
            "save_percent",
            "clean_sheet_pct",
            "pass_completion_percent",
        ],
        "description": "Shot-stopping value added (xG prevented / 90) vs. distribution accuracy.",
    },
    "Custom": {
        "x": "passes_attempted_per_90",
        "y": "expected_assists_per_90",
        "diagonal": False,
        "gk_only": False,
        "leaders": [
            "non_penalty_expected_goals_per_90",
            "expected_assists_per_90",
            "progressive_passes_per_90",
            "tackles_completed_per_90",
        ],
        "description": "Compare any two per-90 or percentage player metrics across the league.",
    },
}

OVERVIEW_PRESET_KEYS: tuple[str, ...] = (
    "Attacking style",
    "Creation & dribbling",
    "Passing style",
    "Defensive style",
)


def prepare_league_players(
    league_squad_players: pd.DataFrame,
    *,
    position_group: str = "All outfield",
    min_minutes: int = 600,
    max_age: int = 45,
) -> pd.DataFrame:
    """Filter league players by position group, minimum minutes, and max age, adding derived per-90 metrics."""
    if league_squad_players.empty:
        return pd.DataFrame()

    enriched = _add_derived_player_metrics(league_squad_players)
    enriched = enriched.drop_duplicates(subset=["player_uid"], keep="first")

    positions = POSITION_GROUPS.get(position_group, POSITION_GROUPS["All outfield"])
    mask = enriched["position"].isin(positions) & (enriched["minutes"] >= min_minutes)
    if "age" in enriched.columns:
        mask = mask & (enriched["age"].fillna(0) <= max_age)

    return enriched.loc[mask].copy().reset_index(drop=True)


def _compute_marker_sizes(values: pd.Series, min_size: float, max_size: float) -> pd.Series:
    """Scale non-negative weights smoothly to marker diameters using square-root area scaling."""
    clean = values.astype(float).fillna(0.0).clip(lower=0.0)
    lo = float(clean.min())
    hi = float(clean.max())
    if hi <= lo:
        return pd.Series([(min_size + max_size) / 2.0] * len(clean), index=clean.index)
    norm = ((clean - lo) / (hi - lo)).pow(0.5)
    return (min_size + norm * (max_size - min_size)).round(1)


def _select_outlier_indices(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    *,
    size_col: str | None = None,
    max_labels: int = 12,
) -> set[int]:
    """Pick standout extreme players to label cleanly so dense scatters stay legible."""
    if len(df) <= 28:
        return set(df.index.tolist())

    indices: set[int] = set()
    x_norm = (df[x_col] - df[x_col].mean()) / (df[x_col].std() or 1.0)
    y_norm = (df[y_col] - df[y_col].mean()) / (df[y_col].std() or 1.0)
    combined = x_norm + y_norm

    candidates: list[tuple[pd.Series, int]] = [(df[x_col], 4), (df[y_col], 4), (combined, 5)]
    if size_col and size_col in df.columns:
        size_series = df[size_col].fillna(0.0)
        size_norm = (size_series - size_series.mean()) / (size_series.std() or 1.0)
        combined = combined + 0.75 * size_norm
        candidates.append((size_series, 4))

    for s, k in candidates:
        indices.update(s.nlargest(k).index.tolist())

    if len(indices) > max_labels:
        ranked = combined.loc[list(indices)].nlargest(max_labels).index.tolist()
        return set(ranked)
    return indices


def build_player_style_scatter_figure(
    players_df: pd.DataFrame,
    x_key: str,
    y_key: str,
    *,
    size_key: str | None = None,
    show_diagonal: bool = False,
    highlight_club: str | None = None,
    highlight_player: str | None = None,
    compact: bool = False,
) -> tuple[go.Figure | None, str]:
    """Build a Plotly league-wide player style scatter figure plus accessible alt text."""
    x_meta = PLAYER_METRICS[x_key]
    y_meta = PLAYER_METRICS[y_key]
    size_meta = PLAYER_METRICS.get(size_key) if size_key else None
    use_size = bool(size_meta is not None and size_meta.column in players_df.columns)

    if players_df.empty or x_meta.column not in players_df.columns or y_meta.column not in players_df.columns:
        return None, f"No league player data available for {x_meta.label} versus {y_meta.label}"

    needed = ["player_uid", "player_name", "club_short_name", "position", "age", "minutes", "average_rating"]
    for col in (x_meta.column, y_meta.column):
        if col not in needed:
            needed.append(col)
    if use_size and size_meta is not None and size_meta.column not in needed:
        needed.append(size_meta.column)

    plot_df = players_df[needed].dropna(subset=[x_meta.column, y_meta.column]).copy().reset_index(drop=True)
    if plot_df.empty:
        return None, f"No qualifying players found for {x_meta.label} versus {y_meta.label}"

    plot_df["x_val"] = plot_df[x_meta.column].round(x_meta.decimals)
    plot_df["y_val"] = plot_df[y_meta.column].round(y_meta.decimals)
    plot_df["x_display"] = plot_df[x_meta.column].apply(x_meta.format_value)
    plot_df["y_display"] = plot_df[y_meta.column].apply(y_meta.format_value)
    plot_df["rating_display"] = plot_df["average_rating"].apply(lambda v: f"{v:.2f}" if pd.notna(v) else "-")
    plot_df["pos_bucket"] = plot_df["position"].map(POSITION_BUCKET_MAP).fillna("CM")

    if use_size and size_meta is not None:
        plot_df["size_display"] = plot_df[size_meta.column].apply(size_meta.format_value)
        plot_df["marker_size"] = _compute_marker_sizes(
            plot_df[size_meta.column],
            min_size=6.0 if compact else 7.0,
            max_size=21.0 if compact else 28.0,
        )

    def _assign_group(row: pd.Series) -> str:
        if highlight_player and row["player_name"] == highlight_player:
            return "Player"
        if highlight_club and row["club_short_name"] == highlight_club:
            return "Club"
        return "League"

    plot_df["group"] = plot_df.apply(_assign_group, axis=1)

    outlier_idx = _select_outlier_indices(
        plot_df,
        x_meta.column,
        y_meta.column,
        size_col=size_meta.column if (use_size and size_meta is not None) else None,
        max_labels=8 if compact else 14,
    )
    plot_df["label_text"] = [
        str(name) if (idx in outlier_idx or grp != "League") else ""
        for idx, name, grp in zip(plot_df.index, plot_df["player_name"], plot_df["group"], strict=True)
    ]

    x_avg = round(float(plot_df[x_meta.column].mean()), x_meta.decimals)
    y_avg = round(float(plot_df[y_meta.column].mean()), y_meta.decimals)

    custom_cols = [
        "player_name",
        "club_short_name",
        "position",
        "age",
        "minutes",
        "rating_display",
        "x_display",
        "y_display",
    ]
    size_hover = ""
    if use_size and size_meta is not None:
        custom_cols.append("size_display")
        size_hover = f"<br>{size_meta.label}: <b>%{{customdata[8]}}</b>"

    hover_template = (
        "<b>%{customdata[0]}</b> (%{customdata[1]} · %{customdata[2]})<br>"
        "Age %{customdata[3]} · %{customdata[4]} min · Rating %{customdata[5]}<br>"
        f"{x_meta.label}: <b>%{{customdata[6]}}</b><br>"
        f"{y_meta.label}: <b>%{{customdata[7]}}</b>"
        f"{size_hover}<extra></extra>"
    )

    has_club = bool(highlight_club and (plot_df["group"] == "Club").any())
    has_player = bool(highlight_player and (plot_df["group"] == "Player").any())

    fig = go.Figure()

    league_df = plot_df[plot_df["group"] == "League"]
    for bucket in POSITION_COLOR_ORDER:
        bucket_df = league_df[league_df["pos_bucket"] == bucket]
        if bucket_df.empty:
            continue
        bucket_marker_size: Any = bucket_df["marker_size"] if use_size else (8 if compact else 9)
        fig.add_trace(
            go.Scatter(
                x=bucket_df["x_val"],
                y=bucket_df["y_val"],
                mode="markers+text",
                name=bucket,
                text=bucket_df["label_text"],
                textposition="top center",
                textfont=dict(size=9 if compact else 10, color=TEXT_PRIMARY),
                customdata=bucket_df[custom_cols].to_numpy(),
                hovertemplate=hover_template,
                marker=dict(
                    size=bucket_marker_size,
                    sizemode="diameter",
                    color=POSITION_COLORS[bucket],
                    opacity=0.35 if (has_club or has_player) else 0.84,
                    line=dict(width=1.0 if use_size else 0.7, color=WHITE),
                ),
            )
        )

    if has_club:
        club_df = plot_df[plot_df["group"] == "Club"]
        club_marker_size: Any = (
            club_df["marker_size"].clip(lower=10.0 if compact else 11.0) if use_size else (12 if compact else 13)
        )
        fig.add_trace(
            go.Scatter(
                x=club_df["x_val"],
                y=club_df["y_val"],
                mode="markers+text",
                name=str(highlight_club),
                text=club_df["player_name"],
                textposition="top center",
                textfont=dict(size=10 if compact else 11, color=TEXT_PRIMARY),
                customdata=club_df[custom_cols].to_numpy(),
                hovertemplate=hover_template,
                marker=dict(
                    symbol="diamond",
                    size=club_marker_size,
                    sizemode="diameter",
                    color=[POSITION_COLORS[b] for b in club_df["pos_bucket"]],
                    line=dict(width=2, color=TEXT_PRIMARY),
                ),
            )
        )

    if has_player:
        player_df = plot_df[plot_df["group"] == "Player"]
        player_marker_size: Any = player_df["marker_size"].clip(lower=15.0) if use_size else 17
        fig.add_trace(
            go.Scatter(
                x=player_df["x_val"],
                y=player_df["y_val"],
                mode="markers+text",
                name=str(highlight_player),
                text=player_df["player_name"],
                textposition="top center",
                textfont=dict(size=12, color=TEXT_PRIMARY),
                customdata=player_df[custom_cols].to_numpy(),
                hovertemplate=hover_template,
                marker=dict(
                    symbol="star",
                    size=player_marker_size,
                    sizemode="diameter",
                    color=CRIMSON,
                    line=dict(width=1.8, color=WHITE),
                ),
            )
        )

    fig.add_vline(
        x=x_avg,
        line_dash="dash",
        line_width=1,
        line_color=REF_LINE,
        annotation_text=f"Avg {x_meta.format_value(x_avg)}",
        annotation_position="top right",
        annotation_font_size=10,
        annotation_font_color=TEXT_MUTED,
    )
    fig.add_hline(
        y=y_avg,
        line_dash="dash",
        line_width=1,
        line_color=REF_LINE,
        annotation_text=f"Avg {y_meta.format_value(y_avg)}",
        annotation_position="bottom right",
        annotation_font_size=10,
        annotation_font_color=TEXT_MUTED,
    )

    if show_diagonal:
        lo = float(min(plot_df["x_val"].min(), plot_df["y_val"].min()))
        hi = float(max(plot_df["x_val"].max(), plot_df["y_val"].max()))
        fig.add_shape(
            type="line",
            x0=lo,
            y0=lo,
            x1=hi,
            y1=hi,
            line=dict(color=REF_LINE, width=1.5, dash="dot"),
            layer="below",
        )
        fig.add_annotation(
            x=hi,
            y=hi,
            text="Goals = npxG",
            showarrow=False,
            xanchor="right",
            yanchor="bottom",
            font=dict(size=10, color=TEXT_MUTED),
        )

    legend_cfg = (
        dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(size=10, color=TEXT_PRIMARY))
        if compact
        else dict(orientation="v", yanchor="top", y=1.0, xanchor="left", x=1.02, font=dict(size=11, color=TEXT_PRIMARY))
    )
    fig.update_layout(
        height=370 if compact else 470,
        margin=dict(l=52, r=20 if compact else 92, t=44 if compact else 24, b=46),
        showlegend=True,
        legend=legend_cfg,
        xaxis=dict(title=x_meta.label, zeroline=False, gridcolor=GRID_LINE),
        yaxis=dict(title=y_meta.label, zeroline=False, gridcolor=GRID_LINE),
        hovermode="closest",
    )

    leader_x = plot_df.loc[plot_df[x_meta.column].idxmax(), "player_name"]
    leader_y = plot_df.loc[plot_df[y_meta.column].idxmax(), "player_name"]
    size_note = f"; bubble size reflects {size_meta.label}" if (use_size and size_meta is not None) else ""
    alt = (
        f"League player style scatter of {x_meta.label} versus {y_meta.label} across {len(plot_df)} players; "
        f"{leader_x} leads {x_meta.label} and {leader_y} leads {y_meta.label}{size_note}"
    )
    return fig, alt


def build_player_leaders_bar_spec(
    players_df: pd.DataFrame,
    metric_key: str,
    *,
    top_n: int = 12,
    highlight_club: str | None = None,
    highlight_player: str | None = None,
) -> tuple[dict[str, Any], str]:
    """Build a horizontal top-N leaderboard ECharts bar spec for a chosen player stat."""
    meta = PLAYER_METRICS[metric_key]
    if players_df.empty or meta.column not in players_df.columns:
        return {}, f"No league player data available for {meta.label}"

    valid = players_df[["player_name", "club_short_name", "position", "minutes", meta.column]].dropna(
        subset=[meta.column]
    )
    if valid.empty:
        return {}, f"No qualifying players found for {meta.label}"

    top_df = valid.sort_values(meta.column, ascending=meta.lower_is_better).head(top_n).copy().reset_index(drop=True)
    top_df["label"] = top_df.apply(lambda r: f"{r['player_name']} ({r['club_short_name']})", axis=1)
    top_df["val"] = top_df[meta.column].round(meta.decimals)
    top_df["val_display"] = top_df[meta.column].apply(meta.format_value)
    top_df["is_focus"] = ((top_df["player_name"] == highlight_player) if highlight_player else False) | (
        (top_df["club_short_name"] == highlight_club) if highlight_club else False
    )
    top_df["focus_flag"] = top_df["is_focus"].astype(int)

    focus_dim_idx = int(top_df.columns.get_loc("focus_flag"))
    league_avg = round(float(valid[meta.column].mean()), meta.decimals)

    spec: dict[str, Any] = {
        "dataset": {"source": top_df},
        "tooltip": {
            "trigger": "item",
            "formatter": (
                "<b>{@player_name}</b> ({@club_short_name} · {@position})<br/>"
                "Minutes: {@minutes}<br/>"
                f"{meta.label}: <b>{{@val_display}}</b>"
            ),
        },
        "grid": {"left": 165, "right": 56, "top": 18, "bottom": 36},
        "xAxis": {
            "type": "value",
            "name": meta.label,
            "nameLocation": "middle",
            "nameGap": 22,
        },
        "yAxis": {
            "type": "category",
            "inverse": True,
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "axisLabel": {"fontSize": 11, "width": 152, "overflow": "truncate"},
        },
        "visualMap": {
            "type": "piecewise",
            "show": False,
            "dimension": focus_dim_idx,
            "pieces": [
                {"value": 1, "color": LEADER_HIGHLIGHT},
                {"value": 0, "color": LEADER_DEFAULT},
            ],
        },
        "series": [
            {
                "type": "bar",
                "name": meta.label,
                "encode": {"x": "val", "y": "label"},
                "barMaxWidth": 20,
                "label": {
                    "show": True,
                    "position": "right",
                    "formatter": "{@val_display}",
                    "color": TEXT_PRIMARY,
                    "fontSize": 11,
                    "fontWeight": "bold",
                },
                "markLine": {
                    "silent": True,
                    "symbol": ["none", "none"],
                    "lineStyle": {"color": REF_LINE, "type": "dashed", "width": 1},
                    "label": {"color": TEXT_MUTED},
                    "data": [
                        {
                            "xAxis": league_avg,
                            "label": {"formatter": f"Avg {meta.format_value(league_avg)}", "position": "insideEndTop"},
                        }
                    ],
                },
            }
        ],
    }

    leader = top_df.iloc[0]
    alt = (
        f"Top {len(top_df)} league players in {meta.label}; "
        f"{leader['player_name']} ({leader['club_short_name']}) leads with {leader['val_display']}"
    )
    return spec, alt
