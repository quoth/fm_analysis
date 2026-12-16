from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from theme_palette import (
    BORDER_SUBTLE,
    CLUB_DEFAULT,
    CLUB_HIGHLIGHT,
    CLUB_MUTED,
    REF_LINE,
    SAVANT_PIECES,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TRACK_BG,
    WHITE,
    XG_AGAINST_COLOR,
    XG_FOR_COLOR,
)

MATCH_KEY_COLUMNS = ["competition_id", "home_team_id", "away_team_id", "date", "kick_off_time"]


@dataclass(frozen=True)
class MetricDef:
    column: str
    label: str
    category: str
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


CLUB_METRICS: dict[str, MetricDef] = {
    "points_per_match": MetricDef("points_per_match", "Points / match", "Results", decimals=2),
    "goals_for_per_match": MetricDef("goals_for_per_match", "Goals / match", "Attack", decimals=2),
    "xg_per_match": MetricDef("xg_per_match", "xG / match", "Attack", decimals=2),
    "npxg_per_match": MetricDef("npxg_per_match", "npxG / match", "Attack", decimals=2),
    "shots_per_match": MetricDef("shots_per_match", "Shots / match", "Attack", decimals=1),
    "shots_on_target_per_match": MetricDef(
        "shots_on_target_per_match", "Shots on target / match", "Attack", decimals=1
    ),
    "xg_per_shot": MetricDef("xg_per_shot", "xG / shot", "Attack", decimals=3),
    "clear_cut_chances_per_match": MetricDef(
        "clear_cut_chances_per_match", "Big chances / match", "Attack", decimals=2
    ),
    "goals_vs_xg_per_match": MetricDef("goals_vs_xg_per_match", "Goals - xG / match", "Attack", decimals=2),
    "possession_pct": MetricDef("possession_pct", "Possession %", "Possession", unit="%", decimals=1),
    "pass_completion_pct": MetricDef("pass_completion_pct", "Pass accuracy %", "Possession", unit="%", decimals=1),
    "passes_per_match": MetricDef("passes_per_match", "Passes completed / match", "Possession", decimals=0),
    "final_third_passes_per_match": MetricDef(
        "final_third_passes_per_match", "Final-3rd passes / match", "Possession", decimals=1
    ),
    "cross_completion_pct": MetricDef("cross_completion_pct", "Cross accuracy %", "Possession", unit="%", decimals=1),
    "goals_against_per_match": MetricDef(
        "goals_against_per_match", "Goals conceded / match", "Defense", decimals=2, lower_is_better=True
    ),
    "xga_per_match": MetricDef("xga_per_match", "xGA / match", "Defense", decimals=2, lower_is_better=True),
    "npxga_per_match": MetricDef("npxga_per_match", "npxGA / match", "Defense", decimals=2, lower_is_better=True),
    "shots_against_per_match": MetricDef(
        "shots_against_per_match", "Shots conceded / match", "Defense", decimals=1, lower_is_better=True
    ),
    "clear_cut_chances_against_per_match": MetricDef(
        "clear_cut_chances_against_per_match",
        "Big chances conceded / match",
        "Defense",
        decimals=2,
        lower_is_better=True,
    ),
    "xg_diff_per_match": MetricDef("xg_diff_per_match", "xG diff / match", "Results", decimals=2),
    "tackle_completion_pct": MetricDef("tackle_completion_pct", "Tackle win %", "Defense", unit="%", decimals=1),
    "headers_won_pct": MetricDef("headers_won_pct", "Aerial duel win %", "Defense", unit="%", decimals=1),
    "distance_km": MetricDef("distance_km", "Distance / match", "Defense", unit="km", decimals=1),
}

PERCENTILE_METRIC_KEYS: list[str] = [
    "goals_for_per_match",
    "xg_per_match",
    "npxg_per_match",
    "shots_per_match",
    "xg_per_shot",
    "clear_cut_chances_per_match",
    "possession_pct",
    "pass_completion_pct",
    "final_third_passes_per_match",
    "goals_against_per_match",
    "xga_per_match",
    "shots_against_per_match",
    "headers_won_pct",
    "distance_km",
]

SCATTER_PRESETS: dict[str, dict[str, Any]] = {
    "Attack vs defense": {
        "x": "xg_per_match",
        "y": "xga_per_match",
        "invert_y": True,
        "diagonal": False,
        "description": "Top-right clubs create high xG while conceding low xGA.",
    },
    "Finishing efficiency": {
        "x": "xg_per_match",
        "y": "goals_for_per_match",
        "invert_y": False,
        "diagonal": True,
        "description": "Clubs above the diagonal score more goals per match than their xG predicts.",
    },
    "Control & shots": {
        "x": "possession_pct",
        "y": "shots_per_match",
        "invert_y": False,
        "diagonal": False,
        "description": "Compares ball share against shot volume per match.",
    },
    "Passing & territory": {
        "x": "pass_completion_pct",
        "y": "final_third_passes_per_match",
        "invert_y": False,
        "diagonal": False,
        "description": "Compares passing accuracy against final-third passing volume.",
    },
    "Custom": {
        "x": "xg_per_match",
        "y": "points_per_match",
        "invert_y": False,
        "diagonal": False,
        "description": "Choose any two club metrics to compare across the league.",
    },
}


def _safe_ratio(numerator: pd.Series, denominator: pd.Series, scale: float = 1.0) -> pd.Series:
    denom = denominator.replace(0, np.nan)
    return (numerator / denom) * scale


def pair_match_stats_with_opponents(league_match_stats: pd.DataFrame) -> pd.DataFrame:
    """Attach opponent stats from the matching fixture row for each club match."""
    if league_match_stats.empty:
        return pd.DataFrame()

    opp_cols = [
        "team_id",
        "expected_goals",
        "non_penalty_expected_goals",
        "shots",
        "shots_on_target",
        "clear_cut_chances",
        "passes_completed",
        "final_third_passes",
    ]
    opp_frame = league_match_stats[MATCH_KEY_COLUMNS + opp_cols].rename(
        columns={
            "team_id": "opponent_team_id",
            "expected_goals": "expected_goals_against",
            "non_penalty_expected_goals": "non_penalty_expected_goals_against",
            "shots": "shots_against",
            "shots_on_target": "shots_on_target_against",
            "clear_cut_chances": "clear_cut_chances_against",
            "passes_completed": "passes_against",
            "final_third_passes": "final_third_passes_against",
        }
    )

    paired = league_match_stats.merge(opp_frame, on=MATCH_KEY_COLUMNS, how="left")
    paired = paired[paired["team_id"] != paired["opponent_team_id"]].copy()
    return paired


def build_club_stats(league_table: pd.DataFrame, league_match_stats: pd.DataFrame) -> pd.DataFrame:
    """Build league-wide per-club summary statistics combining table and match stats."""
    if league_table.empty:
        return pd.DataFrame()

    paired = pair_match_stats_with_opponents(league_match_stats)

    if not paired.empty:
        agg = paired.groupby("team_id", as_index=False).agg(
            stats_matches=("expected_goals", "size"),
            expected_goals=("expected_goals", "sum"),
            non_penalty_expected_goals=("non_penalty_expected_goals", "sum"),
            expected_goals_against=("expected_goals_against", "sum"),
            non_penalty_expected_goals_against=("non_penalty_expected_goals_against", "sum"),
            xg_per_match=("expected_goals", "mean"),
            npxg_per_match=("non_penalty_expected_goals", "mean"),
            xga_per_match=("expected_goals_against", "mean"),
            npxga_per_match=("non_penalty_expected_goals_against", "mean"),
            shots_total=("shots", "sum"),
            shots_per_match=("shots", "mean"),
            shots_on_target_per_match=("shots_on_target", "mean"),
            clear_cut_chances_per_match=("clear_cut_chances", "mean"),
            shots_against_per_match=("shots_against", "mean"),
            clear_cut_chances_against_per_match=("clear_cut_chances_against", "mean"),
            possession_pct=("possession_percent", "mean"),
            passes_attempted_total=("passes_attempted", "sum"),
            passes_completed_total=("passes_completed", "sum"),
            passes_per_match=("passes_completed", "mean"),
            final_third_passes_per_match=("final_third_passes", "mean"),
            crosses_attempted_total=("crosses_attempted", "sum"),
            crosses_completed_total=("crosses_completed", "sum"),
            tackles_attempted_total=("tackles_attempted", "sum"),
            tackles_completed_total=("tackles_completed", "sum"),
            aerial_attempted_total=("aerial_challenges_attempted", "sum"),
            headers_won_total=("headers_won", "sum"),
            distance_km=("distance_km", "mean"),
        )
        agg["xg_per_shot"] = _safe_ratio(agg["expected_goals"], agg["shots_total"])
        agg["pass_completion_pct"] = _safe_ratio(agg["passes_completed_total"], agg["passes_attempted_total"], 100.0)
        agg["cross_completion_pct"] = _safe_ratio(agg["crosses_completed_total"], agg["crosses_attempted_total"], 100.0)
        agg["tackle_completion_pct"] = _safe_ratio(
            agg["tackles_completed_total"], agg["tackles_attempted_total"], 100.0
        )
        agg["headers_won_pct"] = _safe_ratio(agg["headers_won_total"], agg["aerial_attempted_total"], 100.0)
        agg["xg_diff_per_match"] = agg["xg_per_match"] - agg["xga_per_match"]
        club_stats = league_table.merge(agg, on="team_id", how="left")
    else:
        club_stats = league_table.copy()
        for col in [
            "stats_matches",
            "expected_goals",
            "non_penalty_expected_goals",
            "expected_goals_against",
            "non_penalty_expected_goals_against",
            "xg_per_match",
            "npxg_per_match",
            "xga_per_match",
            "npxga_per_match",
            "shots_per_match",
            "shots_on_target_per_match",
            "clear_cut_chances_per_match",
            "shots_against_per_match",
            "clear_cut_chances_against_per_match",
            "possession_pct",
            "passes_per_match",
            "final_third_passes_per_match",
            "xg_per_shot",
            "pass_completion_pct",
            "cross_completion_pct",
            "tackle_completion_pct",
            "headers_won_pct",
            "xg_diff_per_match",
            "distance_km",
        ]:
            club_stats[col] = np.nan

    club_stats["goal_difference"] = club_stats["goals_for"] - club_stats["goals_against"]
    club_stats["points_per_match"] = _safe_ratio(club_stats["points"], club_stats["played"])
    club_stats["goals_for_per_match"] = _safe_ratio(club_stats["goals_for"], club_stats["played"])
    club_stats["goals_against_per_match"] = _safe_ratio(club_stats["goals_against"], club_stats["played"])
    club_stats["goals_vs_xg_per_match"] = club_stats["goals_for_per_match"] - club_stats["xg_per_match"]
    return club_stats.sort_values("position").reset_index(drop=True)


def build_table_match_history(league_table: pd.DataFrame) -> pd.DataFrame:
    """Explode league table match logs into matchday-by-matchday cumulative series."""
    if league_table.empty or "matches" not in league_table.columns:
        return pd.DataFrame()

    rows: list[dict[str, Any]] = []
    for club in league_table.itertuples(index=False):
        matches = getattr(club, "matches", None)
        if not matches:
            continue
        for match in matches:
            slot = match.get("slot")
            raw_gf = match.get("goals_for")
            raw_ga = match.get("goals_against")
            raw_pts = match.get("points")
            if slot is None or raw_gf is None or raw_ga is None or raw_pts is None:
                continue
            gf = int(raw_gf)
            ga = int(raw_ga)
            pts = int(raw_pts)
            rows.append(
                {
                    "team_id": int(club.team_id),
                    "club_short_name": str(club.club_short_name),
                    "position": int(club.position),
                    "matchday": int(slot) + 1,
                    "opponent": str(match.get("opponent_club_short_name") or ""),
                    "goals_for": gf,
                    "goals_against": ga,
                    "goal_diff": gf - ga,
                    "points": pts,
                }
            )

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows).sort_values(["team_id", "matchday"]).reset_index(drop=True)
    df["cumulative_points"] = df.groupby("team_id")["points"].cumsum()
    df["cumulative_goal_diff"] = df.groupby("team_id")["goal_diff"].cumsum()
    return df


def build_xg_match_history(league_table: pd.DataFrame, league_match_stats: pd.DataFrame) -> pd.DataFrame:
    """Build chronological per-club match stats history with opponent xGA."""
    if league_table.empty or league_match_stats.empty:
        return pd.DataFrame()

    paired = pair_match_stats_with_opponents(league_match_stats)
    if paired.empty:
        return pd.DataFrame()

    team_names = league_table.set_index("team_id")["club_short_name"].to_dict()
    paired = paired[paired["team_id"].isin(team_names)].copy()
    if paired.empty:
        return pd.DataFrame()

    paired["club_short_name"] = paired["team_id"].map(team_names)
    paired["opponent"] = paired["opponent_team_id"].map(team_names).fillna("Opponent")
    paired["sort_date"] = paired["date"].astype(str) + " " + paired["kick_off_time"].astype(str)
    paired = paired.sort_values(["team_id", "sort_date"]).reset_index(drop=True)
    paired["match_num"] = paired.groupby("team_id").cumcount() + 1
    paired["xg_diff"] = paired["expected_goals"] - paired["expected_goals_against"]
    paired["cumulative_xg_diff"] = paired.groupby("team_id")["xg_diff"].cumsum()
    return paired[
        [
            "team_id",
            "club_short_name",
            "match_num",
            "date",
            "opponent",
            "is_home",
            "expected_goals",
            "expected_goals_against",
            "non_penalty_expected_goals",
            "non_penalty_expected_goals_against",
            "xg_diff",
            "cumulative_xg_diff",
            "possession_percent",
            "shots",
            "shots_against",
        ]
    ]


def _percentile_tier(p: int) -> str:
    if p >= 90:
        return "Elite (90+)"
    if p >= 70:
        return "Above avg (70-89)"
    if p >= 40:
        return "Average (40-69)"
    if p >= 20:
        return "Below avg (20-39)"
    return "Low (<20)"


def compute_club_percentiles(
    club_stats: pd.DataFrame,
    team_id: int,
    category: str = "All",
) -> pd.DataFrame:
    """Compute Savant-style 1-99 league percentile rankings for one club."""
    if club_stats.empty or team_id not in set(club_stats["team_id"]):
        return pd.DataFrame()

    rows: list[dict[str, Any]] = []
    for key in PERCENTILE_METRIC_KEYS:
        m = CLUB_METRICS[key]
        if category != "All" and m.category != category:
            continue
        series = club_stats.set_index("team_id")[m.column].dropna()
        if team_id not in series.index or len(series) < 2:
            continue

        # Higher rank = better performance
        ranks = series.rank(ascending=not m.lower_is_better, method="average")
        n = len(series)
        raw_pct = (ranks.loc[team_id] - 1.0) / max(n - 1, 1)
        percentile = int(round(1 + 98 * raw_pct))
        club_val = float(series.loc[team_id])
        league_avg = float(series.mean())

        rows.append(
            {
                "metric": m.label,
                "category": m.category,
                "track": 100,
                "percentile": percentile,
                "raw_value": round(club_val, m.decimals),
                "raw_display": m.format_value(club_val),
                "league_avg": m.format_value(league_avg),
                "tier": _percentile_tier(percentile),
            }
        )

    return pd.DataFrame(rows)


def build_scatter_spec(
    club_stats: pd.DataFrame,
    x_key: str,
    y_key: str,
    *,
    invert_y: bool = False,
    show_diagonal: bool = False,
    highlight_club: str | None = None,
) -> tuple[dict[str, Any], str]:
    """Build an ECharts scatter spec comparing all clubs on two metrics plus accessible alt text."""
    x_meta = CLUB_METRICS[x_key]
    y_meta = CLUB_METRICS[y_key]

    plot_df = (
        club_stats[["club_short_name", "position", "points", x_meta.column, y_meta.column]]
        .dropna(subset=[x_meta.column, y_meta.column])
        .copy()
    )

    if plot_df.empty:
        return {}, f"No club data available for {x_meta.label} versus {y_meta.label}"

    plot_df["x_val"] = plot_df[x_meta.column].round(x_meta.decimals)
    plot_df["y_val"] = plot_df[y_meta.column].round(y_meta.decimals)
    plot_df["x_display"] = plot_df[x_meta.column].apply(x_meta.format_value)
    plot_df["y_display"] = plot_df[y_meta.column].apply(y_meta.format_value)
    plot_df["group"] = np.where(plot_df["club_short_name"] == highlight_club, "Selected", "League")

    x_avg = round(float(plot_df[x_meta.column].mean()), x_meta.decimals)
    y_avg = round(float(plot_df[y_meta.column].mean()), y_meta.decimals)

    mark_lines: list[Any] = [
        {"xAxis": x_avg, "name": f"Avg {x_meta.label}", "label": {"formatter": f"Avg {x_meta.format_value(x_avg)}"}},
        {"yAxis": y_avg, "name": f"Avg {y_meta.label}", "label": {"formatter": f"Avg {y_meta.format_value(y_avg)}"}},
    ]
    if show_diagonal:
        lo = float(min(plot_df["x_val"].min(), plot_df["y_val"].min()))
        hi = float(max(plot_df["x_val"].max(), plot_df["y_val"].max()))
        mark_lines.append(
            [
                {"coord": [lo, lo], "symbol": "none", "lineStyle": {"type": "dotted", "width": 1.5}},
                {
                    "coord": [hi, hi],
                    "symbol": "none",
                    "name": "y = x",
                    "label": {"show": True, "formatter": "Goals = xG", "position": "end"},
                },
            ]
        )

    datasets: list[dict[str, Any]] = [
        {
            "source": plot_df[
                ["club_short_name", "position", "points", "x_val", "y_val", "x_display", "y_display", "group"]
            ]
        },
    ]
    series: list[dict[str, Any]] = []

    if highlight_club and (plot_df["group"] == "Selected").any():
        datasets.append({"transform": {"type": "filter", "config": {"dimension": "group", "=": "League"}}})
        datasets.append({"transform": {"type": "filter", "config": {"dimension": "group", "=": "Selected"}}})
        series.append(
            {
                "type": "scatter",
                "name": "Other clubs",
                "datasetIndex": 1,
                "symbolSize": 11,
                "itemStyle": {"color": CLUB_MUTED, "opacity": 0.72, "borderColor": WHITE, "borderWidth": 1},
                "encode": {
                    "x": "x_val",
                    "y": "y_val",
                    "tooltip": ["club_short_name", "position", "points", "x_val", "y_val"],
                },
                "label": {
                    "show": True,
                    "formatter": "{@club_short_name}",
                    "position": "top",
                    "color": TEXT_MUTED,
                    "fontSize": 10,
                },
                "labelLayout": {"hideOverlap": True},
                "markLine": {
                    "silent": True,
                    "symbol": ["none", "none"],
                    "lineStyle": {"color": REF_LINE, "type": "dashed", "width": 1},
                    "label": {"color": TEXT_MUTED},
                    "data": mark_lines,
                },
            }
        )
        series.append(
            {
                "type": "scatter",
                "name": highlight_club,
                "datasetIndex": 2,
                "symbolSize": 18,
                "itemStyle": {"color": CLUB_HIGHLIGHT, "borderColor": WHITE, "borderWidth": 2},
                "encode": {
                    "x": "x_val",
                    "y": "y_val",
                    "tooltip": ["club_short_name", "position", "points", "x_val", "y_val"],
                },
                "label": {
                    "show": True,
                    "formatter": "{@club_short_name}",
                    "position": "top",
                    "color": TEXT_PRIMARY,
                    "fontWeight": "bold",
                    "fontSize": 12,
                },
                "z": 10,
            }
        )
    else:
        series.append(
            {
                "type": "scatter",
                "name": "Clubs",
                "datasetIndex": 0,
                "symbolSize": 12,
                "itemStyle": {"color": CLUB_DEFAULT, "opacity": 0.88, "borderColor": WHITE, "borderWidth": 1.5},
                "encode": {
                    "x": "x_val",
                    "y": "y_val",
                    "tooltip": ["club_short_name", "position", "points", "x_val", "y_val"],
                },
                "label": {
                    "show": True,
                    "formatter": "{@club_short_name}",
                    "position": "top",
                    "color": TEXT_PRIMARY,
                    "fontSize": 10,
                },
                "labelLayout": {"hideOverlap": True},
                "markLine": {
                    "silent": True,
                    "symbol": ["none", "none"],
                    "lineStyle": {"color": REF_LINE, "type": "dashed", "width": 1},
                    "label": {"color": TEXT_MUTED},
                    "data": mark_lines,
                },
            }
        )

    tooltip_fmt = (
        "<b>{@club_short_name}</b> (Pos {@position}, {@points} pts)<br/>"
        f"{x_meta.label}: <b>{{@x_display}}</b><br/>"
        f"{y_meta.label}: <b>{{@y_display}}</b>"
    )

    spec: dict[str, Any] = {
        "dataset": datasets,
        "tooltip": {"trigger": "item", "formatter": tooltip_fmt},
        "grid": {"left": 56, "right": 28, "top": 28, "bottom": 48},
        "xAxis": {
            "type": "value",
            "name": x_meta.label,
            "nameLocation": "middle",
            "nameGap": 30,
            "scale": True,
        },
        "yAxis": {
            "type": "value",
            "name": f"{y_meta.label} (lower is better)" if invert_y else y_meta.label,
            "nameLocation": "middle",
            "nameGap": 42,
            "scale": True,
            "inverse": invert_y,
        },
        "series": series,
    }

    leader_x = plot_df.loc[plot_df[x_meta.column].idxmax(), "club_short_name"]
    leader_y_idx = plot_df[y_meta.column].idxmin() if invert_y else plot_df[y_meta.column].idxmax()
    leader_y = plot_df.loc[leader_y_idx, "club_short_name"]
    alt = (
        f"League club comparison of {x_meta.label} versus {y_meta.label}; "
        f"{leader_x} leads {x_meta.label} and {leader_y} leads {y_meta.label}"
    )
    return spec, alt


def build_savant_percentile_spec(
    percentile_df: pd.DataFrame,
    club_name: str,
) -> tuple[dict[str, Any], str]:
    """Build a Baseball Savant-style percentile ranking ECharts spec."""
    if percentile_df.empty:
        return {}, f"No percentile metrics available for {club_name}"

    df = percentile_df.reset_index(drop=True)
    percentile_dim_idx = int(df.columns.get_loc("percentile"))

    spec: dict[str, Any] = {
        "dataset": {"source": df},
        "tooltip": {
            "trigger": "item",
            "formatter": (
                "<b>{@metric}</b> ({@category})<br/>"
                "Percentile: <b>{@percentile}</b> — {@tier}<br/>"
                "Club value: <b>{@raw_display}</b><br/>"
                "League avg: {@league_avg}"
            ),
        },
        "grid": {"left": 175, "right": 84, "top": 24, "bottom": 28},
        "xAxis": {
            "type": "value",
            "min": -4,
            "max": 104,
            "show": False,
        },
        "yAxis": {
            "type": "category",
            "inverse": True,
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "axisLabel": {"fontSize": 12},
        },
        "visualMap": {
            "type": "piecewise",
            "show": False,
            "dimension": percentile_dim_idx,
            "seriesIndex": [1, 2],
            "pieces": SAVANT_PIECES,
        },
        "series": [
            {
                "type": "bar",
                "name": "Track",
                "encode": {"x": "track", "y": "metric"},
                "barWidth": 12,
                "barGap": "-100%",
                "silent": True,
                "tooltip": {"show": False},
                "itemStyle": {"color": TRACK_BG, "borderRadius": 6},
                "label": {
                    "show": True,
                    "position": "right",
                    "distance": 14,
                    "formatter": "{@raw_display}",
                    "color": TEXT_PRIMARY,
                    "fontWeight": "bold",
                    "fontSize": 12,
                },
                "z": 1,
            },
            {
                "type": "bar",
                "name": "Percentile",
                "encode": {"x": "percentile", "y": "metric"},
                "barWidth": 12,
                "itemStyle": {"borderRadius": 6},
                "z": 2,
            },
            {
                "type": "scatter",
                "name": "Percentile badge",
                "encode": {"x": "percentile", "y": "metric"},
                "symbolSize": 28,
                "itemStyle": {"borderColor": WHITE, "borderWidth": 2},
                "label": {
                    "show": True,
                    "formatter": "{@percentile}",
                    "position": "inside",
                    "color": WHITE,
                    "fontWeight": "bold",
                    "fontSize": 11,
                },
                "markLine": {
                    "silent": True,
                    "symbol": ["none", "none"],
                    "label": {"show": True, "position": "start", "color": TEXT_MUTED, "fontSize": 10},
                    "data": [
                        {
                            "xAxis": 10,
                            "label": {"formatter": "10th"},
                            "lineStyle": {"color": BORDER_SUBTLE, "type": "dotted", "width": 1},
                        },
                        {
                            "xAxis": 50,
                            "label": {"formatter": "50th"},
                            "lineStyle": {"color": REF_LINE, "type": "dashed", "width": 1},
                        },
                        {
                            "xAxis": 90,
                            "label": {"formatter": "90th"},
                            "lineStyle": {"color": BORDER_SUBTLE, "type": "dotted", "width": 1},
                        },
                    ],
                },
                "z": 3,
            },
        ],
    }

    best_row = df.loc[df["percentile"].idxmax()]
    worst_row = df.loc[df["percentile"].idxmin()]
    alt = (
        f"League percentile rankings for {club_name}; "
        f"strongest in {best_row['metric']} ({best_row['percentile']}th) "
        f"and lowest in {worst_row['metric']} ({worst_row['percentile']}th)"
    )
    return spec, alt


def build_rolling_xg_spec(
    xg_history: pd.DataFrame,
    club_name: str,
    window: int = 5,
) -> tuple[dict[str, Any], str]:
    """Build a rolling xG vs xGA ECharts line spec for a single club across the season."""
    club_df = xg_history[xg_history["club_short_name"] == club_name].sort_values("match_num").copy()
    if club_df.empty:
        return {}, f"No match xG history available for {club_name}"

    league_avg_xg = round(float(xg_history["expected_goals"].mean()), 2)
    club_df["Match"] = club_df["match_num"].astype(str)
    club_df["Rolling xG"] = club_df["expected_goals"].rolling(window=window, min_periods=1).mean().round(2)
    club_df["Rolling xGA"] = club_df["expected_goals_against"].rolling(window=window, min_periods=1).mean().round(2)
    source = club_df[["Match", "Rolling xG", "Rolling xGA", "opponent", "date"]].reset_index(drop=True)

    spec: dict[str, Any] = {
        "dataset": {"source": source},
        "legend": {"top": 0},
        "tooltip": {"trigger": "axis"},
        "grid": {"left": 52, "right": 24, "top": 40, "bottom": 68},
        "dataZoom": [{"type": "inside"}, {"type": "slider", "height": 18, "bottom": 10}],
        "xAxis": {"type": "category", "name": "Match #", "nameLocation": "middle", "nameGap": 26},
        "yAxis": {"type": "value", "name": f"{window}-match rolling xG"},
        "series": [
            {
                "type": "line",
                "name": f"Rolling xG ({window}m)",
                "smooth": True,
                "symbolSize": 5,
                "lineStyle": {"width": 2.5},
                "itemStyle": {"color": XG_FOR_COLOR},
                "encode": {"x": "Match", "y": "Rolling xG"},
                "markLine": {
                    "silent": True,
                    "symbol": ["none", "none"],
                    "lineStyle": {"color": REF_LINE, "type": "dashed", "width": 1},
                    "label": {"color": TEXT_MUTED},
                    "data": [
                        {
                            "yAxis": league_avg_xg,
                            "label": {"formatter": f"League avg {league_avg_xg:.2f}"},
                        }
                    ],
                },
            },
            {
                "type": "line",
                "name": f"Rolling xGA ({window}m)",
                "smooth": True,
                "symbolSize": 5,
                "lineStyle": {"width": 2.5, "type": "dashed"},
                "itemStyle": {"color": XG_AGAINST_COLOR},
                "encode": {"x": "Match", "y": "Rolling xGA"},
            },
        ],
    }

    last_xg = float(source["Rolling xG"].iloc[-1])
    last_xga = float(source["Rolling xGA"].iloc[-1])
    alt = (
        f"{window}-match rolling xG and xGA trend for {club_name} over {len(source)} matches; "
        f"ending at {last_xg:.2f} xG and {last_xga:.2f} xGA"
    )
    return spec, alt


def build_multi_club_trend_spec(
    history_df: pd.DataFrame,
    clubs: list[str],
    *,
    x_col: str,
    value_col: str,
    y_label: str,
    x_label: str,
    rolling_window: int | None = None,
    zero_line: bool = False,
) -> tuple[dict[str, Any], str]:
    """Build a multi-club season trajectory ECharts line spec."""
    if history_df.empty or not clubs:
        return {}, f"No season trend data available for {y_label}"

    filtered = history_df[history_df["club_short_name"].isin(clubs)].sort_values(["club_short_name", x_col]).copy()
    if filtered.empty:
        return {}, f"No matching club records for {y_label}"

    plot_col = value_col
    if rolling_window is not None:
        plot_col = "_rolling_val"
        filtered[plot_col] = (
            filtered.groupby("club_short_name")[value_col]
            .transform(lambda s: s.rolling(window=rolling_window, min_periods=1).mean())
            .round(2)
        )
    else:
        filtered[plot_col] = filtered[plot_col].round(2)

    wide = (
        filtered.pivot_table(index=x_col, columns="club_short_name", values=plot_col, aggfunc="last")
        .sort_index()
        .reset_index()
    )
    wide[x_col] = wide[x_col].astype(str)
    ordered_clubs = [c for c in clubs if c in wide.columns]
    wide = wide[[x_col] + ordered_clubs]

    series: list[dict[str, Any]] = []
    for idx, club in enumerate(ordered_clubs):
        s: dict[str, Any] = {
            "type": "line",
            "name": club,
            "smooth": rolling_window is not None,
            "showSymbol": False,
            "lineStyle": {"width": 2.5},
            "encode": {"x": x_col, "y": club},
        }
        if zero_line and idx == 0:
            s["markLine"] = {
                "silent": True,
                "symbol": ["none", "none"],
                "lineStyle": {"color": REF_LINE, "type": "dashed", "width": 1},
                "label": {"color": TEXT_MUTED},
                "data": [{"yAxis": 0, "label": {"formatter": "0"}}],
            }
        series.append(s)

    spec: dict[str, Any] = {
        "dataset": {"source": wide},
        "legend": {"top": 0, "type": "scroll"},
        "tooltip": {"trigger": "axis"},
        "grid": {"left": 56, "right": 24, "top": 40, "bottom": 68},
        "dataZoom": [{"type": "inside"}, {"type": "slider", "height": 18, "bottom": 10}],
        "xAxis": {"type": "category", "name": x_label, "nameLocation": "middle", "nameGap": 26},
        "yAxis": {"type": "value", "name": y_label},
        "series": series,
    }

    club_summary = ", ".join(ordered_clubs[:4]) + (" and others" if len(ordered_clubs) > 4 else "")
    alt = f"{y_label} across the season for {club_summary}"
    return spec, alt
