from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go

from player_comparison import POSITION_BUCKET_MAP, POSITION_COLOR_ORDER
from save_context import POSITION_ORDER
from theme_palette import (
    AMBER,
    CRIMSON,
    GRID_LINE,
    POSITION_COLORS,
    PRIMARY,
    REF_LINE,
    SLATE,
    TEAL,
    TEXT_MUTED,
    TEXT_PRIMARY,
    WHITE,
)

SQUAD_STATUS_TIERS: dict[str, str] = {
    "star_player": "Core (Star / Important)",
    "important_player": "Core (Star / Important)",
    "regular_starter": "Regular Starter",
    "first_choice_goalkeeper": "Core (Star / Important)",
    "squad_player": "Rotation / Impact",
    "impact_sub": "Rotation / Impact",
    "fringe_player": "Rotation / Impact",
    "emergency_backup": "Backup / Youth",
    "cup_goalkeeper": "Backup / Youth",
    "breakthrough_prospect": "Backup / Youth",
    "future_prospect": "Backup / Youth",
    "youngster": "Backup / Youth",
    "surplus_to_requirements": "Backup / Youth",
}

TIER_ORDER: tuple[str, ...] = (
    "Core (Star / Important)",
    "Regular Starter",
    "Rotation / Impact",
    "Backup / Youth",
)

TIER_COLORS: dict[str, str] = {
    "Core (Star / Important)": PRIMARY,
    "Regular Starter": TEAL,
    "Rotation / Impact": AMBER,
    "Backup / Youth": SLATE,
}


def format_currency(value: float | int | None) -> str:
    """Format monetary values cleanly with K/M suffixes."""
    if value is None or pd.isna(value):
        return "-"
    num = float(value)
    sign = "-" if num < 0 else ""
    abs_val = abs(num)
    if abs_val >= 1_000_000:
        return f"{sign}£{abs_val / 1_000_000:.2f}M"
    if abs_val >= 1_000:
        return f"{sign}£{abs_val / 1_000:.1f}K"
    return f"{sign}£{abs_val:.0f}"


def _extract_primary_position(natural_positions: Any) -> str:
    if isinstance(natural_positions, (list, tuple)) and len(natural_positions) > 0:
        return str(natural_positions[0])
    if isinstance(natural_positions, str) and natural_positions:
        return natural_positions
    return "MC"


def _extract_available_positions(natural: Any, accomplished: Any) -> list[str]:
    nat = list(natural) if isinstance(natural, (list, tuple)) else []
    acc = list(accomplished) if isinstance(accomplished, (list, tuple)) else []
    return list(dict.fromkeys([str(p) for p in nat + acc if p]))


def prepare_managed_squad(players_df: pd.DataFrame, season_stats_df: pd.DataFrame) -> pd.DataFrame:
    """Enrich managed club players with spoiler-free in-game squad, contract, and season performance stats."""
    if players_df.empty:
        return pd.DataFrame()

    # Strip hidden CA/PA fields so they are never exposed in tables, charts, or drawers
    hidden_cols = [c for c in players_df.columns if c.startswith("ability_")]
    df = players_df.drop(columns=hidden_cols).copy()

    df["position"] = df["natural_positions"].apply(_extract_primary_position)
    df["available_positions"] = [
        _extract_available_positions(n, a)
        for n, a in zip(df["natural_positions"], df["accomplished_positions"], strict=True)
    ]
    df["pos_bucket"] = df["position"].map(POSITION_BUCKET_MAP).fillna("MF")
    df["pos_order"] = df["position"].map(POSITION_ORDER).fillna(99)

    for col in ("contract_wage", "transfer_value", "age", "height_cm"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    if "team_slot" in df.columns:
        df["team_group"] = df["team_slot"].apply(
            lambda v: "First team" if pd.notna(v) and int(v) == 0 else "Reserves / Youth"
        )
    else:
        df["team_group"] = "First team"

    if "contract_squad_status" in df.columns:
        df["status_tier"] = (
            df["contract_squad_status"].astype(str).str.lower().map(SQUAD_STATUS_TIERS).fillna("Backup / Youth")
        )
    else:
        df["status_tier"] = "Backup / Youth"

    if "contract_end" in df.columns:
        parsed_dates = pd.to_datetime(df["contract_end"], errors="coerce")
        df["contract_end_year"] = parsed_dates.dt.year
    else:
        df["contract_end_year"] = pd.NA

    if not season_stats_df.empty and "player_uid" in season_stats_df.columns:
        stat_cols = [
            c
            for c in [
                "player_uid",
                "starts",
                "substitute_appearances",
                "minutes",
                "goals",
                "assists",
                "average_rating",
                "expected_goals",
                "expected_assists",
                "yellow_cards",
                "red_cards",
            ]
            if c in season_stats_df.columns
        ]
        stats_clean = season_stats_df[stat_cols].drop_duplicates(subset=["player_uid"], keep="first")
        df = df.merge(stats_clean, left_on="uid", right_on="player_uid", how="left")
    else:
        for col in (
            "starts",
            "substitute_appearances",
            "minutes",
            "goals",
            "assists",
            "average_rating",
            "expected_goals",
            "expected_assists",
        ):
            df[col] = pd.NA

    for col in (
        "starts",
        "substitute_appearances",
        "minutes",
        "goals",
        "assists",
        "average_rating",
        "expected_goals",
        "expected_assists",
    ):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df["player_uid"] = df["uid"]
    df["player_name"] = df["name"]
    return df.sort_values(
        ["pos_order", "minutes", "average_rating"], ascending=[True, False, False], na_position="last"
    ).reset_index(drop=True)


def build_age_minutes_scatter_figure(squad_df: pd.DataFrame) -> tuple[go.Figure | None, str]:
    """Build a Plotly Age vs Minutes Played squad-usage profile colored by position bucket."""
    if squad_df.empty or "age" not in squad_df.columns:
        return None, "No squad age and usage data available"

    plot_df = squad_df.dropna(subset=["age"]).copy()
    plot_df["minutes_filled"] = plot_df["minutes"].fillna(0.0) if "minutes" in plot_df.columns else 0.0
    if plot_df.empty:
        return None, "No players with valid age data"

    plot_df["wage_disp"] = plot_df.get("contract_wage", pd.Series(index=plot_df.index, dtype=float)).apply(
        format_currency
    )
    plot_df["rating_disp"] = plot_df.get("average_rating", pd.Series(index=plot_df.index, dtype=float)).apply(
        lambda v: f"{v:.2f}" if pd.notna(v) else "-"
    )
    plot_df["ga_disp"] = [
        f"{int(g) if pd.notna(g) else 0}G / {int(a) if pd.notna(a) else 0}A"
        for g, a in zip(
            plot_df.get("goals", pd.Series(index=plot_df.index, dtype=float)),
            plot_df.get("assists", pd.Series(index=plot_df.index, dtype=float)),
            strict=True,
        )
    ]
    plot_df["end_disp"] = (
        plot_df.get("contract_end", pd.Series(index=plot_df.index, dtype=object)).fillna("-").astype(str)
    )

    wages = plot_df.get("contract_wage", pd.Series(0.0, index=plot_df.index)).fillna(0.0).clip(lower=0.0)
    w_min, w_max = float(wages.min()), float(wages.max())
    if w_max > w_min:
        plot_df["marker_size"] = (8.0 + ((wages - w_min) / (w_max - w_min)).pow(0.5) * 16.0).round(1)
    else:
        plot_df["marker_size"] = 11.0

    hover_template = (
        "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
        "Age: <b>%{x}</b> · Minutes: <b>%{y:,.0f}</b> · Rating: <b>%{customdata[2]}</b><br>"
        "Output: %{customdata[3]} · Wage: %{customdata[4]}/wk · Contract: %{customdata[5]}<extra></extra>"
    )

    fig = go.Figure()
    fig.add_vrect(
        x0=24,
        x1=29,
        fillcolor="rgba(29, 78, 216, 0.07)",
        line_width=0,
        annotation_text="Peak age (24-29)",
        annotation_position="top left",
        annotation_font=dict(size=10, color=TEXT_MUTED),
    )

    for bucket in POSITION_COLOR_ORDER:
        sub = plot_df[plot_df["pos_bucket"] == bucket]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub["age"],
                y=sub["minutes_filled"],
                mode="markers+text",
                name=bucket,
                text=sub["name"] if len(plot_df) <= 32 else "",
                textposition="top center",
                textfont=dict(size=9, color=TEXT_PRIMARY),
                customdata=sub[["name", "position", "rating_disp", "ga_disp", "wage_disp", "end_disp"]].to_numpy(),
                hovertemplate=hover_template,
                marker=dict(
                    size=sub["marker_size"],
                    sizemode="diameter",
                    color=POSITION_COLORS[bucket],
                    opacity=0.86,
                    line=dict(width=1, color=WHITE),
                ),
            )
        )

    avg_min = float(plot_df["minutes_filled"].mean())
    fig.add_hline(
        y=avg_min,
        line_dash="dash",
        line_width=1,
        line_color=REF_LINE,
        annotation_text=f"Avg {avg_min:,.0f} min",
        annotation_position="bottom right",
        annotation_font=dict(size=10, color=TEXT_MUTED),
    )

    fig.update_layout(
        height=420,
        margin=dict(l=58, r=80, t=24, b=46),
        showlegend=True,
        legend=dict(
            orientation="v", yanchor="top", y=1.0, xanchor="left", x=1.02, font=dict(size=11, color=TEXT_PRIMARY)
        ),
        xaxis=dict(title="Age", zeroline=False, gridcolor=GRID_LINE, dtick=2),
        yaxis=dict(title="Minutes played", zeroline=False, gridcolor=GRID_LINE),
        hovermode="closest",
    )

    most_used = plot_df.loc[plot_df["minutes_filled"].idxmax()]
    alt = (
        f"Squad age versus minutes played across {len(plot_df)} players; "
        f"most used is {most_used['name']} ({int(most_used['minutes_filled']):,} min)"
    )
    return fig, alt


def build_position_depth_bar_figure(squad_df: pd.DataFrame) -> tuple[go.Figure | None, str]:
    """Build a Plotly horizontal stacked bar of squad depth per position by squad status tier."""
    if squad_df.empty or "position" not in squad_df.columns:
        return None, "No position data available for squad depth chart"

    counts = pd.crosstab(squad_df["position"], squad_df["status_tier"])
    ordered_positions = sorted(counts.index.tolist(), key=lambda p: POSITION_ORDER.get(p, 99))
    counts = counts.reindex(ordered_positions)

    fig = go.Figure()
    for tier in TIER_ORDER:
        if tier not in counts.columns or int(counts[tier].sum()) == 0:
            continue
        fig.add_trace(
            go.Bar(
                y=counts.index.tolist(),
                x=counts[tier].tolist(),
                name=tier,
                orientation="h",
                marker=dict(color=TIER_COLORS[tier], line=dict(color=WHITE, width=0.5)),
                hovertemplate=f"<b>%{{y}}</b> — {tier}: <b>%{{x}}</b><extra></extra>",
            )
        )

    fig.update_layout(
        barmode="stack",
        height=420,
        margin=dict(l=52, r=24, t=42, b=42),
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(size=10, color=TEXT_PRIMARY)
        ),
        xaxis=dict(title="Players", dtick=1, zeroline=False, gridcolor=GRID_LINE),
        yaxis=dict(autorange="reversed", zeroline=False),
    )

    totals = counts.sum(axis=1)
    deepest = str(totals.idxmax())
    thinnest = str(totals.idxmin())
    alt = (
        f"Squad depth across {len(ordered_positions)} positions; "
        f"deepest at {deepest} ({int(totals[deepest])}) and thinnest at {thinnest} ({int(totals[thinnest])})"
    )
    return fig, alt


def build_squad_performance_bar_figure(
    squad_df: pd.DataFrame,
    *,
    mode: str = "Average rating",
    top_n: int = 15,
) -> tuple[go.Figure | None, str]:
    """Build a spoiler-free Plotly horizontal bar chart of squad season performance leaders."""
    if squad_df.empty:
        return None, f"No squad performance data available for {mode}"

    df = squad_df.copy()
    fig = go.Figure()

    if mode == "Goals + Assists":
        if "goals" not in df.columns or "assists" not in df.columns:
            return None, "No goals and assists data available"
        df["g_val"] = df["goals"].fillna(0)
        df["a_val"] = df["assists"].fillna(0)
        df["total"] = df["g_val"] + df["a_val"]
        top = df[df["total"] > 0].sort_values(["total", "g_val"], ascending=[False, False]).head(top_n)
        if top.empty:
            return None, "No players with goals or assists yet"
        top = top.iloc[::-1].reset_index(drop=True)
        labels = [f"{r.name} ({r.position})" for r in top.itertuples(index=False)]
        fig.add_trace(
            go.Bar(
                y=labels,
                x=top["g_val"].tolist(),
                name="Goals",
                orientation="h",
                marker=dict(color=PRIMARY),
                hovertemplate="<b>%{y}</b><br>Goals: <b>%{x:.0f}</b><extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                y=labels,
                x=top["a_val"].tolist(),
                name="Assists",
                orientation="h",
                marker=dict(color=TEAL),
                hovertemplate="<b>%{y}</b><br>Assists: <b>%{x:.0f}</b><extra></extra>",
            )
        )
        fig.update_layout(
            barmode="stack", xaxis=dict(title="Goals + Assists", dtick=2, zeroline=False, gridcolor=GRID_LINE)
        )
        leader = top.iloc[-1]
        alt = (
            f"Top {len(top)} squad players by goals and assists; "
            f"{leader['name']} leads with {int(leader['g_val'])} goals and {int(leader['a_val'])} assists"
        )
    elif mode == "xG + xA":
        if "expected_goals" not in df.columns or "expected_assists" not in df.columns:
            return None, "No expected goals and expected assists data available"
        df["xg_val"] = df["expected_goals"].fillna(0.0).round(2)
        df["xa_val"] = df["expected_assists"].fillna(0.0).round(2)
        df["total"] = df["xg_val"] + df["xa_val"]
        top = df[df["total"] > 0].sort_values("total", ascending=False).head(top_n)
        if top.empty:
            return None, "No players with xG or xA yet"
        top = top.iloc[::-1].reset_index(drop=True)
        labels = [f"{r.name} ({r.position})" for r in top.itertuples(index=False)]
        fig.add_trace(
            go.Bar(
                y=labels,
                x=top["xg_val"].tolist(),
                name="xG",
                orientation="h",
                marker=dict(color=PRIMARY),
                hovertemplate="<b>%{y}</b><br>xG: <b>%{x:.2f}</b><extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                y=labels,
                x=top["xa_val"].tolist(),
                name="xA",
                orientation="h",
                marker=dict(color=TEAL),
                hovertemplate="<b>%{y}</b><br>xA: <b>%{x:.2f}</b><extra></extra>",
            )
        )
        fig.update_layout(barmode="stack", xaxis=dict(title="xG + xA", zeroline=False, gridcolor=GRID_LINE))
        leader = top.iloc[-1]
        alt = (
            f"Top {len(top)} squad players by xG plus xA; "
            f"{leader['name']} leads with {leader['xg_val']:.2f} xG and {leader['xa_val']:.2f} xA"
        )
    elif mode == "Minutes played":
        if "minutes" not in df.columns:
            return None, "No minutes played data available"
        top = df[df["minutes"].fillna(0) > 0].sort_values("minutes", ascending=False).head(top_n)
        if top.empty:
            return None, "No players with recorded minutes yet"
        top = top.iloc[::-1].reset_index(drop=True)
        labels = [f"{r.name} ({r.position})" for r in top.itertuples(index=False)]
        vals = top["minutes"].astype(int).tolist()
        fig.add_trace(
            go.Bar(
                y=labels,
                x=vals,
                name="Minutes",
                orientation="h",
                marker=dict(color=PRIMARY),
                text=[f"{v:,}" for v in vals],
                textposition="outside",
                textfont=dict(size=11, color=TEXT_PRIMARY),
                hovertemplate="<b>%{y}</b><br>Minutes: <b>%{x:,}</b><extra></extra>",
            )
        )
        fig.update_layout(showlegend=False, xaxis=dict(title="Minutes played", zeroline=False, gridcolor=GRID_LINE))
        leader = top.iloc[-1]
        alt = f"Top {len(top)} squad players by minutes played; {leader['name']} leads with {int(leader['minutes']):,} minutes"
    else:
        if "average_rating" not in df.columns:
            return None, "No average rating data available"
        valid = df.dropna(subset=["average_rating"]).copy()
        if "minutes" in valid.columns and (valid["minutes"].fillna(0) >= 90).any():
            valid = valid[valid["minutes"].fillna(0) >= 90]
        top = valid.sort_values("average_rating", ascending=False).head(top_n)
        if top.empty:
            return None, "No players with average rating data yet"
        top = top.iloc[::-1].reset_index(drop=True)
        labels = [f"{r.name} ({r.position})" for r in top.itertuples(index=False)]
        vals = top["average_rating"].round(2).tolist()
        min_x = max(5.5, round(min(vals) - 0.3, 1))
        max_x = min(10.0, round(max(vals) + 0.3, 1))
        fig.add_trace(
            go.Bar(
                y=labels,
                x=vals,
                name="Average rating",
                orientation="h",
                marker=dict(color=PRIMARY),
                text=[f"{v:.2f}" for v in vals],
                textposition="outside",
                textfont=dict(size=11, color=TEXT_PRIMARY),
                hovertemplate="<b>%{y}</b><br>Avg Rating: <b>%{x:.2f}</b><extra></extra>",
            )
        )
        fig.update_layout(
            showlegend=False,
            xaxis=dict(title="Average rating", range=[min_x, max_x], zeroline=False, gridcolor=GRID_LINE),
        )
        leader = top.iloc[-1]
        alt = (
            f"Top {len(top)} squad players by average rating; {leader['name']} leads at {leader['average_rating']:.2f}"
        )

    fig.update_layout(
        height=max(320, 72 + 26 * len(top)),
        margin=dict(l=185, r=48, t=38, b=42),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(size=11, color=TEXT_PRIMARY)
        ),
        yaxis=dict(zeroline=False),
    )
    return fig, alt


def build_contract_expiry_bar_figure(squad_df: pd.DataFrame) -> tuple[go.Figure | None, str]:
    """Build a Plotly bar chart of squad contracts expiring by calendar year."""
    if squad_df.empty or "contract_end_year" not in squad_df.columns:
        return None, "No contract expiry dates available"

    valid = squad_df.dropna(subset=["contract_end_year"]).copy()
    if valid.empty:
        return None, "No contract expiry dates available"

    counts = valid["contract_end_year"].astype(int).value_counts().sort_index()
    years = [str(y) for y in counts.index.tolist()]
    vals = counts.tolist()
    min_year = int(counts.index.min())
    colors = [CRIMSON if int(y) <= min_year else (AMBER if int(y) == min_year + 1 else PRIMARY) for y in years]

    fig = go.Figure(
        go.Bar(
            x=years,
            y=vals,
            marker=dict(color=colors),
            text=vals,
            textposition="outside",
            textfont=dict(size=11, color=TEXT_PRIMARY),
            hovertemplate="Expires in <b>%{x}</b>: <b>%{y}</b> players<extra></extra>",
        )
    )
    fig.update_layout(
        height=360,
        margin=dict(l=48, r=20, t=24, b=42),
        showlegend=False,
        xaxis=dict(title="Contract expiry year", type="category"),
        yaxis=dict(title="Players", zeroline=False, gridcolor=GRID_LINE, dtick=2),
    )

    peak_year = str(counts.idxmax())
    alt = (
        f"Squad contracts by expiry year across {len(valid)} players; "
        f"most contracts expire in {peak_year} ({int(counts.max())} players)"
    )
    return fig, alt


def build_wage_minutes_scatter_figure(squad_df: pd.DataFrame) -> tuple[go.Figure | None, str]:
    """Build a Plotly Minutes Played vs Weekly Wage scatter chart colored by squad status tier."""
    if squad_df.empty or "contract_wage" not in squad_df.columns:
        return None, "No weekly wage data available"

    plot_df = squad_df.dropna(subset=["contract_wage"]).copy()
    plot_df = plot_df[plot_df["contract_wage"] > 0]
    if plot_df.empty:
        return None, "No players with positive weekly wages"

    plot_df["minutes_filled"] = plot_df["minutes"].fillna(0.0) if "minutes" in plot_df.columns else 0.0
    plot_df["wage_disp"] = plot_df["contract_wage"].apply(format_currency)
    plot_df["rating_disp"] = plot_df.get("average_rating", pd.Series(index=plot_df.index, dtype=float)).apply(
        lambda v: f"{v:.2f}" if pd.notna(v) else "-"
    )
    avg_min = float(plot_df["minutes_filled"].mean())
    avg_wage = float(plot_df["contract_wage"].mean())

    fig = go.Figure()
    for tier in TIER_ORDER:
        sub = plot_df[plot_df["status_tier"] == tier]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub["minutes_filled"],
                y=sub["contract_wage"],
                mode="markers+text",
                name=tier,
                text=sub["name"] if len(plot_df) <= 30 else "",
                textposition="top center",
                textfont=dict(size=9, color=TEXT_PRIMARY),
                customdata=sub[["name", "position", "age", "wage_disp", "rating_disp"]].to_numpy(),
                hovertemplate=(
                    "<b>%{customdata[0]}</b> (%{customdata[1]}, Age %{customdata[2]})<br>"
                    "Minutes: <b>%{x:,.0f}</b> · Weekly wage: <b>%{customdata[3]}</b><br>"
                    "Avg Rating: %{customdata[4]}<extra></extra>"
                ),
                marker=dict(size=11, color=TIER_COLORS[tier], opacity=0.88, line=dict(width=1, color=WHITE)),
            )
        )

    fig.add_vline(
        x=avg_min,
        line_dash="dash",
        line_width=1,
        line_color=REF_LINE,
        annotation_text=f"Avg {avg_min:,.0f} min",
        annotation_position="top right",
        annotation_font=dict(size=10, color=TEXT_MUTED),
    )
    fig.add_hline(
        y=avg_wage,
        line_dash="dash",
        line_width=1,
        line_color=REF_LINE,
        annotation_text=f"Avg {format_currency(avg_wage)}/wk",
        annotation_position="bottom right",
        annotation_font=dict(size=10, color=TEXT_MUTED),
    )

    fig.update_layout(
        height=360,
        margin=dict(l=64, r=20, t=42, b=46),
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(size=10, color=TEXT_PRIMARY)
        ),
        xaxis=dict(title="Minutes played", zeroline=False, gridcolor=GRID_LINE),
        yaxis=dict(title="Weekly wage (£)", zeroline=False, gridcolor=GRID_LINE),
        hovermode="closest",
    )

    top_earner = plot_df.loc[plot_df["contract_wage"].idxmax()]
    alt = (
        f"Weekly wage versus minutes played across {len(plot_df)} squad players; "
        f"highest earner is {top_earner['name']} ({format_currency(top_earner['contract_wage'])}/wk)"
    )
    return fig, alt


def build_finance_trend_figure(finances_df: pd.DataFrame) -> tuple[go.Figure | None, str]:
    """Build a Plotly monthly balance and net cashflow chart."""
    if finances_df.empty or "month" not in finances_df.columns or "balance" not in finances_df.columns:
        return None, "No monthly financial data available"

    df = finances_df.sort_values("month").copy()
    months = df["month"].astype(str).tolist()
    balances = pd.to_numeric(df["balance"], errors="coerce")
    net_flow = pd.to_numeric(df["net"], errors="coerce") if "net" in df.columns else None

    fig = go.Figure()
    if net_flow is not None and net_flow.notna().any():
        bar_colors = [TEAL if (pd.notna(v) and v >= 0) else CRIMSON for v in net_flow]
        fig.add_trace(
            go.Bar(
                x=months,
                y=net_flow,
                name="Monthly net cashflow",
                marker=dict(color=bar_colors, opacity=0.45),
                hovertemplate="<b>%{x}</b><br>Net cashflow: <b>£%{y:,.0f}</b><extra></extra>",
            )
        )

    fig.add_trace(
        go.Scatter(
            x=months,
            y=balances,
            mode="lines+markers",
            name="Club balance",
            line=dict(color=PRIMARY, width=2.5),
            marker=dict(size=7, color=PRIMARY, line=dict(width=1.5, color=WHITE)),
            hovertemplate="<b>%{x}</b><br>Balance: <b>£%{y:,.0f}</b><extra></extra>",
        )
    )

    fig.add_hline(y=0, line_dash="dash", line_width=1, line_color=REF_LINE)
    fig.update_layout(
        height=360,
        margin=dict(l=64, r=24, t=42, b=46),
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, font=dict(size=11, color=TEXT_PRIMARY)
        ),
        xaxis=dict(title="Month", type="category"),
        yaxis=dict(title="Amount (£)", zeroline=False, gridcolor=GRID_LINE),
        hovermode="x unified",
    )

    latest_bal = format_currency(balances.dropna().iloc[-1]) if balances.notna().any() else "-"
    alt = f"Monthly club balance and net cashflow over {len(df)} months; latest balance is {latest_bal}"
    return fig, alt


def build_injury_breakdown_figure(injuries_df: pd.DataFrame) -> tuple[go.Figure | None, str]:
    """Build a Plotly horizontal bar chart of most common injury types (or cause/severity fallback)."""
    if injuries_df.empty:
        return None, "No injury records available"

    if "type_name" in injuries_df.columns and injuries_df["type_name"].notna().any():
        labels = injuries_df["type_name"].dropna().astype(str)
    elif "cause" in injuries_df.columns and injuries_df["cause"].notna().any():
        cause_clean = injuries_df["cause"].fillna("unknown").astype(str).str.replace("_", " ").str.title()
        if "severity" in injuries_df.columns and injuries_df["severity"].notna().any():
            sev_clean = injuries_df["severity"].fillna("").astype(str).str.replace("_", " ").str.title()
            labels = (cause_clean + " (" + sev_clean + ")").str.replace(" ()", "", regex=False)
        else:
            labels = cause_clean
    else:
        return None, "No injury breakdown fields available"

    counts = labels.value_counts().head(10)
    if counts.empty:
        return None, "No injury records available"

    vals_rev = counts.tolist()[::-1]
    fig = go.Figure(
        go.Bar(
            x=vals_rev,
            y=counts.index.tolist()[::-1],
            orientation="h",
            marker=dict(color=CRIMSON),
            text=vals_rev,
            textposition="outside",
            textfont=dict(size=11, color=TEXT_PRIMARY),
            hovertemplate="<b>%{y}</b>: <b>%{x}</b> cases<extra></extra>",
        )
    )
    fig.update_layout(
        height=max(260, 64 + 28 * len(counts)),
        margin=dict(l=185, r=36, t=20, b=40),
        showlegend=False,
        xaxis=dict(title="Cases", dtick=1, zeroline=False, gridcolor=GRID_LINE),
        yaxis=dict(zeroline=False),
    )

    top_inj = str(counts.index[0])
    alt = f"Most frequent club injuries ({len(injuries_df)} total records); most common is {top_inj} ({int(counts.iloc[0])})"
    return fig, alt
