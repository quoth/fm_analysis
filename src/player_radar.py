from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from theme_palette import (
    BORDER_SUBTLE,
    GRID_LINE,
    PRIMARY,
    RADAR_CATEGORY_STYLES,
    REF_LINE,
    TEXT_MUTED,
    TEXT_PRIMARY,
    WHITE,
)


@dataclass(frozen=True)
class RadarMetric:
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
            return f"{formatted}{self.unit}"
        return formatted


@dataclass(frozen=True)
class RadarTemplate:
    name: str
    peer_label: str
    positions: tuple[str, ...]
    metrics: tuple[RadarMetric, ...]


CATEGORY_STYLES: dict[str, dict[str, str]] = RADAR_CATEGORY_STYLES

M_NPXG = RadarMetric("non_penalty_expected_goals_per_90", "npxG", "Goal Scoring", decimals=2)
M_GOALS = RadarMetric("goals_per_90", "Goals", "Goal Scoring", decimals=2)
M_SHOTS = RadarMetric("shots_per_90", "Shots", "Goal Scoring", decimals=2)
M_SOT_PCT = RadarMetric("shots_on_target_percent", "SoT%", "Goal Scoring", unit="%", decimals=0)
M_XG_PER_SHOT = RadarMetric("expected_goals_per_shot", "xG/Shot", "Goal Scoring", decimals=2)

M_XA = RadarMetric("expected_assists_per_90", "xA", "Creation", decimals=2)
M_OP_KP = RadarMetric("open_play_key_passes_per_90", "OP KeyP", "Creation", decimals=2)
M_BIG_CH = RadarMetric("clear_cut_chances_created_per_90", "Big Ch. Cr", "Creation", decimals=2)
M_OP_CRS = RadarMetric("open_play_crosses_completed_per_90", "OP Crosses", "Creation", decimals=2)
M_OP_CRS_PCT = RadarMetric("open_play_cross_completion_percent", "OP Cross%", "Creation", unit="%", decimals=0)

M_PASS_ATT = RadarMetric("passes_attempted_per_90", "Pass Att", "Passing", decimals=1)
M_PASS_PCT = RadarMetric("pass_completion_percent", "Pass%", "Passing", unit="%", decimals=0)
M_PROG_PASS = RadarMetric("progressive_passes_per_90", "Prog Pass", "Passing", decimals=2)

M_DRIBBLES = RadarMetric("dribbles_per_90", "Dribbles", "Ball Carrying", decimals=2)
M_FOULS_DRAWN = RadarMetric("fouls_against_per_90", "Fouls Drawn", "Ball Carrying", decimals=2)
M_HI_SPRINTS = RadarMetric("high_intensity_sprints_per_90", "HI Sprints", "Ball Carrying", decimals=1)
M_DISTANCE = RadarMetric("distance_km_per_90", "Distance", "Ball Carrying", unit="km", decimals=1)

M_AERIAL_ATT = RadarMetric("aerial_challenges_attempted_per_90", "Aerial Att", "Aerial & OOP", decimals=2)
M_HEADERS_WON = RadarMetric("headers_won_per_90", "Headers Won", "Aerial & OOP", decimals=2)
M_AERIAL_PCT = RadarMetric("headers_won_percent", "Aerial%", "Aerial & OOP", unit="%", decimals=0)
M_TACKLES = RadarMetric("tackles_completed_per_90", "Tackles", "Aerial & OOP", decimals=2)
M_TACKLE_PCT = RadarMetric("tackle_completion_percent", "Tackle%", "Aerial & OOP", unit="%", decimals=0)
M_INTS = RadarMetric("interceptions_per_90", "Ints", "Aerial & OOP", decimals=2)
M_PRESSURES = RadarMetric("pressures_completed_per_90", "Pressures", "Aerial & OOP", decimals=2)
M_POSS_WON = RadarMetric("possession_won_per_90", "Poss Won", "Aerial & OOP", decimals=2)
M_BLOCKS = RadarMetric("blocks_per_90", "Blocks", "Aerial & OOP", decimals=2)
M_CLEARANCES = RadarMetric("clearances_per_90", "Clearances", "Aerial & OOP", decimals=2)

# Goalkeeper metrics
M_GK_XG_PREV = RadarMetric("expected_goals_prevented_per_90", "xG Prev", "Shot Stopping", decimals=2)
M_GK_SAVE_PCT = RadarMetric("save_percent", "Save%", "Shot Stopping", unit="%", decimals=0)
M_GK_GA = RadarMetric("goals_allowed_per_90", "GA/90", "Shot Stopping", decimals=2, lower_is_better=True)
M_GK_CS_PCT = RadarMetric("clean_sheet_pct", "Clean Sh%", "Shot Stopping", unit="%", decimals=0)
M_GK_SAVES_HELD = RadarMetric("saves_held_per_90", "Saves Held", "Shot Stopping", decimals=2)
M_GK_PASS_PCT = RadarMetric("pass_completion_percent", "Pass%", "Distribution", unit="%", decimals=0)
M_GK_PASS_CMP = RadarMetric("passes_completed_per_90", "Pass Cmp", "Distribution", decimals=1)
M_GK_PROG_PASS = RadarMetric("progressive_passes_per_90", "Prog Pass", "Distribution", decimals=2)
M_GK_POSS_WON = RadarMetric("possession_won_per_90", "Poss Won", "Sweeping & Composure", decimals=2)
M_GK_MISTAKES = RadarMetric("mistakes_per_90", "Mistakes", "Sweeping & Composure", decimals=2, lower_is_better=True)

RADAR_TEMPLATES: dict[str, RadarTemplate] = {
    "ST Template": RadarTemplate(
        name="ST Template",
        peer_label="strikers",
        positions=("STC",),
        metrics=(
            M_NPXG,
            M_GOALS,
            M_SHOTS,
            M_SOT_PCT,
            M_XG_PER_SHOT,
            M_XA,
            M_OP_KP,
            M_BIG_CH,
            M_PASS_ATT,
            M_PASS_PCT,
            M_PROG_PASS,
            M_DRIBBLES,
            M_FOULS_DRAWN,
            M_AERIAL_ATT,
            M_AERIAL_PCT,
            M_PRESSURES,
        ),
    ),
    "Winger / AM Template": RadarTemplate(
        name="Winger / AM Template",
        peer_label="wingers & attacking mids",
        positions=("AML", "AMR", "AMC", "ML", "MR"),
        metrics=(
            M_NPXG,
            M_GOALS,
            M_SHOTS,
            M_SOT_PCT,
            M_XA,
            M_OP_KP,
            M_BIG_CH,
            M_OP_CRS,
            M_PASS_ATT,
            M_PASS_PCT,
            M_PROG_PASS,
            M_DRIBBLES,
            M_FOULS_DRAWN,
            M_HI_SPRINTS,
            M_PRESSURES,
            M_POSS_WON,
        ),
    ),
    "Midfielder Template": RadarTemplate(
        name="Midfielder Template",
        peer_label="central & defensive mids",
        positions=("MC", "DM"),
        metrics=(
            M_NPXG,
            M_SHOTS,
            M_XA,
            M_OP_KP,
            M_BIG_CH,
            M_PASS_ATT,
            M_PASS_PCT,
            M_PROG_PASS,
            M_DRIBBLES,
            M_FOULS_DRAWN,
            M_DISTANCE,
            M_TACKLES,
            M_TACKLE_PCT,
            M_INTS,
            M_PRESSURES,
            M_POSS_WON,
        ),
    ),
    "Fullback / WB Template": RadarTemplate(
        name="Fullback / WB Template",
        peer_label="fullbacks & wingbacks",
        positions=("DL", "DR", "WBL", "WBR"),
        metrics=(
            M_XA,
            M_OP_KP,
            M_OP_CRS,
            M_OP_CRS_PCT,
            M_PASS_ATT,
            M_PASS_PCT,
            M_PROG_PASS,
            M_DRIBBLES,
            M_HI_SPRINTS,
            M_DISTANCE,
            M_TACKLES,
            M_TACKLE_PCT,
            M_INTS,
            M_POSS_WON,
            M_AERIAL_PCT,
        ),
    ),
    "Center Back Template": RadarTemplate(
        name="Center Back Template",
        peer_label="center backs",
        positions=("DC",),
        metrics=(
            M_PASS_ATT,
            M_PASS_PCT,
            M_PROG_PASS,
            M_DRIBBLES,
            M_DISTANCE,
            M_AERIAL_ATT,
            M_HEADERS_WON,
            M_AERIAL_PCT,
            M_TACKLES,
            M_TACKLE_PCT,
            M_INTS,
            M_BLOCKS,
            M_CLEARANCES,
            M_POSS_WON,
        ),
    ),
    "GK Template": RadarTemplate(
        name="GK Template",
        peer_label="goalkeepers",
        positions=("GK",),
        metrics=(
            M_GK_XG_PREV,
            M_GK_SAVE_PCT,
            M_GK_GA,
            M_GK_CS_PCT,
            M_GK_SAVES_HELD,
            M_GK_PASS_PCT,
            M_GK_PASS_CMP,
            M_GK_PROG_PASS,
            M_GK_POSS_WON,
            M_GK_MISTAKES,
        ),
    ),
}


def default_template_for_position(position: str) -> str:
    """Return the default radar template name matching a player's primary position."""
    for name, template in RADAR_TEMPLATES.items():
        if position in template.positions:
            return name
    return "Midfielder Template"


def _add_derived_player_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Add per-90 and rate metrics needed by radar templates."""
    enriched = df.copy()
    nineties = (enriched["minutes"].astype(float) / 90.0).replace(0, np.nan)
    appearances = (enriched["starts"].fillna(0) + enriched["substitute_appearances"].fillna(0)).replace(0, np.nan)

    if "fouls_against" in enriched.columns:
        enriched["fouls_against_per_90"] = enriched["fouls_against"] / nineties
    if "clean_sheets" in enriched.columns:
        enriched["clean_sheet_pct"] = (enriched["clean_sheets"] / appearances) * 100.0
    if "saves_held" in enriched.columns:
        enriched["saves_held_per_90"] = enriched["saves_held"] / nineties
    if "mistakes_leading_to_goal" in enriched.columns:
        enriched["mistakes_per_90"] = enriched["mistakes_leading_to_goal"] / nineties
    return enriched


def _percentile_tier(percentile: int) -> str:
    if percentile >= 90:
        return "Elite (90+)"
    if percentile >= 70:
        return "Above avg (70-89)"
    if percentile >= 40:
        return "Average (40-69)"
    if percentile >= 20:
        return "Below avg (20-39)"
    return "Low (<20)"


def compute_player_radar_data(
    league_squad_players: pd.DataFrame,
    player_uid: int,
    template_name: str,
    min_minutes: int = 300,
) -> tuple[pd.DataFrame, int]:
    """Compute per-metric league percentiles for one player against position peers.

    Returns ``(radar_df, peer_count)``.
    """
    if league_squad_players.empty or template_name not in RADAR_TEMPLATES:
        return pd.DataFrame(), 0

    template = RADAR_TEMPLATES[template_name]
    enriched = _add_derived_player_metrics(league_squad_players)

    player_matches = enriched[enriched["player_uid"] == player_uid]
    if player_matches.empty:
        return pd.DataFrame(), 0
    player_row = player_matches.iloc[0]

    peers = enriched[enriched["position"].isin(template.positions) & (enriched["minutes"] >= min_minutes)].copy()
    # Always include the selected player in the cohort even if they played fewer minutes or another role
    if player_uid not in set(peers["player_uid"]):
        peers = pd.concat([peers, player_matches.iloc[[0]]], ignore_index=True)

    peer_count = len(peers)
    rows: list[dict[str, Any]] = []
    for metric in template.metrics:
        if metric.column not in peers.columns:
            continue
        series = peers.set_index("player_uid")[metric.column].astype(float)
        valid = series.dropna()

        raw_val = float(player_row[metric.column]) if pd.notna(player_row[metric.column]) else np.nan
        if pd.isna(raw_val):
            # Treat missing rate/volume value gracefully so all slices remain balanced
            percentile = 1
            peer_avg = float(valid.mean()) if not valid.empty else np.nan
        elif len(valid) < 2:
            percentile = 50
            peer_avg = raw_val
        else:
            ranks = valid.rank(ascending=not metric.lower_is_better, method="average")
            raw_pct = (float(ranks.loc[player_uid]) - 1.0) / max(len(valid) - 1, 1)
            percentile = int(round(1 + 98 * raw_pct))
            peer_avg = float(valid.mean())

        raw_display = metric.format_value(raw_val)
        rows.append(
            {
                "rim_label": f"{{name|{metric.label}}}\n{{val|{raw_display}}}",
                "metric": metric.label,
                "category": metric.category,
                "percentile": percentile,
                "raw_display": raw_display,
                "peer_avg": metric.format_value(peer_avg),
                "tier": _percentile_tier(percentile),
            }
        )

    return pd.DataFrame(rows), peer_count


def build_player_radar_spec(
    radar_df: pd.DataFrame,
    player_name: str,
    template_name: str,
) -> tuple[dict[str, Any], str]:
    """Build a Mossman-style ECharts polar bar (pizza) radar spec plus accessible alt text."""
    if radar_df.empty:
        return {}, f"No radar metrics available for {player_name}"

    df = radar_df.reset_index(drop=True).copy()
    categories = list(dict.fromkeys(df["category"].tolist()))

    # Pivot category columns onto the single dataset DataFrame so every series shares dataset.source
    for cat in categories:
        df[cat] = np.where(df["category"] == cat, df["percentile"], np.nan)

    series: list[dict[str, Any]] = []
    for cat in categories:
        style = CATEGORY_STYLES.get(cat, {"color": PRIMARY, "label_color": WHITE})
        series.append(
            {
                "type": "bar",
                "name": cat,
                "coordinateSystem": "polar",
                "stack": "pizza",
                "roundCap": False,
                "barCategoryGap": "0%",
                "encode": {"angle": "rim_label", "radius": cat},
                "itemStyle": {
                    "color": style["color"],
                    "borderColor": WHITE,
                    "borderWidth": 1.5,
                },
                "label": {
                    "show": True,
                    "position": "middle",
                    "formatter": "{@percentile}",
                    "color": style["label_color"],
                    "fontWeight": "bold",
                    "fontSize": 11,
                },
                "emphasis": {
                    "focus": "series",
                },
            }
        )

    spec: dict[str, Any] = {
        "dataset": {"source": df},
        "tooltip": {
            "trigger": "item",
            "formatter": (
                "<b>{@metric}</b> ({@category})<br/>"
                "Percentile: <b>{@percentile}</b> — {@tier}<br/>"
                "Player: <b>{@raw_display}</b><br/>"
                "Peer avg: {@peer_avg}"
            ),
        },
        "legend": {
            "bottom": 0,
            "left": "center",
            "icon": "roundRect",
            "itemWidth": 14,
            "itemHeight": 14,
            "itemGap": 14,
            "textStyle": {"fontSize": 12},
        },
        "polar": {
            "radius": ["15%", "71%"],
            "center": ["50%", "47%"],
        },
        "angleAxis": {
            "type": "category",
            "startAngle": round(90 - 180 / len(df), 2),
            "clockwise": True,
            "axisLine": {
                "show": True,
                "lineStyle": {"color": REF_LINE, "width": 1.2},
            },
            "axisTick": {"show": False},
            "splitLine": {
                "show": True,
                "lineStyle": {"color": BORDER_SUBTLE, "width": 1},
            },
            "axisLabel": {
                "interval": 0,
                "margin": 12,
                "lineHeight": 15,
                "rich": {
                    "name": {"fontSize": 11, "fontWeight": "bold", "color": TEXT_PRIMARY},
                    "val": {"fontSize": 10, "color": TEXT_MUTED},
                },
            },
        },
        "radiusAxis": {
            "type": "value",
            "min": 0,
            "max": 100,
            "interval": 25,
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "axisLabel": {"show": False},
            "splitLine": {
                "show": True,
                "lineStyle": {"color": GRID_LINE, "width": 1},
            },
        },
        "series": series,
    }

    best = df.loc[df["percentile"].idxmax()]
    lowest = df.loc[df["percentile"].idxmin()]
    alt = (
        f"{template_name} percentile radar for {player_name}; "
        f"strongest in {best['metric']} ({best['percentile']}th) "
        f"and lowest in {lowest['metric']} ({lowest['percentile']}th)"
    )
    return spec, alt
