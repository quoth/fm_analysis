import fmsave
import pandas as pd
import streamlit as st

from club_stats import (
    CLUB_METRICS,
    SCATTER_PRESETS,
    build_club_stats,
    build_multi_club_trend_spec,
    build_rolling_xg_spec,
    build_savant_percentile_spec,
    build_scatter_spec,
    build_table_match_history,
    build_xg_match_history,
    compute_club_percentiles,
)
from components.simple_savant_percentile import savant_bar
from managed_club_stats import (
    build_injury_summary_table,
    build_injury_swimlane_figure,
)
from player_comparison import (
    OVERVIEW_PRESET_KEYS,
    PLAYER_METRICS,
    POSITION_GROUPS,
    STYLE_PRESETS,
    build_player_leaders_bar_spec,
    build_player_style_scatter_figure,
    prepare_league_players,
)
from player_radar import (
    RADAR_TEMPLATES,
    build_player_radar_spec,
    compute_player_radar_data,
    default_template_for_position,
)
from save_context import (
    BASE_DIR,
    BASE_SQUAD_COLUMNS,
    POSITION_ORDER,
    RAW_TABLE_NESTED_COLUMNS,
    get_locale_map,
    load_all_injuries_df,
    open_career_save,
    translate_dataframe_columns,
)


@st.cache_data(max_entries=16)
def load_mst_competitions() -> pd.DataFrame:
    file_path = BASE_DIR.joinpath("data", "competitions.tsv")
    return pd.read_csv(file_path, sep="\t")


def load_nations() -> dict[int, str]:
    competitions = load_mst_competitions()
    nations = competitions[["nation_id", "nation"]].drop_duplicates()
    return dict(zip(nations["nation_id"], nations["nation"], strict=True))


def load_nation_tiers(nation_id: int) -> dict[int, str]:
    tiers = load_mst_competitions().query(f"nation_id == {nation_id}")
    tiers = tiers[["tier", "tier_name"]].drop_duplicates()
    return dict(zip(tiers["tier"], tiers["tier_name"], strict=True))


def load_competitions(nation_id: int, tier: int) -> dict[int, str]:
    comps = load_mst_competitions().query(f"nation_id == {nation_id} & tier == {tier}")
    comps = comps[["competition_database_id", "competition_name"]].drop_duplicates()
    return dict(zip(comps["competition_database_id"], comps["competition_name"], strict=True))


# cf. https://rhiever.github.io/fmsave/reference/records.html#fmsave.LeagueTableRow
def search_league_table(career_save, competition_id: int) -> pd.DataFrame:
    league_tables = career_save.league_tables().where(competition_id=competition_id)
    if len(league_tables) == 0:
        return pd.DataFrame()
    return pd.DataFrame(league_tables[0].rows)


# cf. https://rhiever.github.io/fmsave/reference/records.html#fmsave.TeamMatchStats
def search_league_match_stats(career_save, competition_id: int) -> pd.DataFrame:
    matches = career_save.team_match_stats().where(competition_id=competition_id)
    return matches.to_pandas()


def search_league_players(career_save, club_uid_list: list[int]) -> pd.DataFrame:
    seasons = []
    squads = []
    for club_uid in club_uid_list:
        seasons.append(
            career_save.player_season_stats()
            .where(club_uid=club_uid, kind=fmsave.SeasonStatsKind.LEAGUE)
            .filter(lambda row: row.minutes >= 60)
            .to_pandas()
        )
        squads.append(career_save.players().where(club_uid=club_uid).to_pandas())

    if not seasons or not squads:
        return pd.DataFrame()

    league_player_season_stats = pd.concat(seasons, ignore_index=True)
    league_players = pd.concat(squads, ignore_index=True)
    attributes = [col for col in league_players.columns.tolist() if col.startswith("attributes_")]
    # Remove hidden attributes on Game UI
    attributes = list(
        set(attributes)
        - set(
            [
                "attributes_dirtiness",
                "attributes_important_matches",
                "attributes_versatility",
                "attributes_injury_proneness",
                "attributes_consistency",
            ]
        )
    )
    selected_columns = [
        "uid",
        "name",
        "age",
        "height_cm",
        "natural_positions",
        "accomplished_positions",
        "on_loan",
        "contract_squad_status",
    ] + attributes
    league_players_view = league_players[selected_columns].copy()
    league_players_view[attributes] = (
        league_players_view[attributes].rank(pct=True, method="max").apply(lambda x: round(x * 100 - 1))
    )
    # league_players_view.columns = league_players_view.columns.str.replace("attributes_", "", regex=False)
    league_players_view["position"] = league_players_view["natural_positions"].apply(lambda r: r[0])
    league_players_view["available_positions"] = (
        league_players_view["natural_positions"] + league_players_view["accomplished_positions"]
    )

    league_squad_players = league_player_season_stats.merge(league_players_view, left_on="player_uid", right_on="uid")
    return league_squad_players.round(3)


@st.cache_data(max_entries=32, show_spinner="Loading league stats...")
def load_league_bundle(
    save_path: str,
    competition_database_id: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    career_save = open_career_save(save_path)
    competitions = career_save.competitions().where(database_id=competition_database_id)
    if len(competitions) == 0:
        empty = pd.DataFrame()
        return empty, empty, empty, empty, empty

    competition = competitions[0]

    league_table = search_league_table(career_save=career_save, competition_id=competition.id)
    league_match_stats = search_league_match_stats(career_save=career_save, competition_id=competition.id)
    # Exclude only playoff matches data
    if len(league_match_stats) < len(league_table) * 2:
        league_match_stats = pd.DataFrame()

    if len(league_match_stats) > 0:
        team_names = dict(zip(league_table["team_id"], league_table["club_short_name"], strict=True))
        league_match_stats.insert(
            league_match_stats.columns.get_loc("kick_off_time") + 1,
            "opponent_team",
            league_match_stats.apply(
                lambda row: team_names.get(
                    row["away_team_id"] if row["home_team_id"] == row["team_id"] else row["home_team_id"], "-"
                ),
                axis=1,
            ),
        )
        league_match_stats = league_match_stats.drop(columns=["detailed_report", "players"])

    table_history = build_table_match_history(league_table)
    xg_history = build_xg_match_history(league_table, league_match_stats)

    flat_table = league_table.drop(columns=[c for c in RAW_TABLE_NESTED_COLUMNS if c in league_table.columns])
    club_stats = build_club_stats(flat_table, league_match_stats)

    club_uid_list = club_stats["club_uid"].tolist() if not club_stats.empty else []
    league_squad_players = search_league_players(career_save=career_save, club_uid_list=club_uid_list)

    return club_stats, league_match_stats, league_squad_players, table_history, xg_history


def open_clicked_player(league_squad_players: pd.DataFrame, table: pd.DataFrame, key: str) -> None:
    """Open the player drawer when a view button in ``table`` was clicked."""
    click = st.session_state.get(key)
    if click is not None:
        player_uid = table["player_uid"].iloc[click.row]
        player_drawer(league_squad_players, int(player_uid))


@st.dialog("Player details", position="right", width="large", icon=":material/sports_soccer:")
def player_drawer(league_squad_players: pd.DataFrame, player_uid: int) -> None:
    player = league_squad_players[league_squad_players["player_uid"] == player_uid]
    if player.empty:
        st.info("Player statistics are not available.")
        return

    row = player.iloc[0]
    player_name = str(row["player_name"])
    team_name = str(row.get("club_short_name") or row.get("club_name") or "-")
    position = str(row["position"])
    minutes = int(row["minutes"])
    age_label = str(int(row["age"])) if pd.notna(row.get("age")) else "-"
    rating_label = f"{float(row['average_rating']):.2f}" if pd.notna(row.get("average_rating")) else "-"

    st.markdown(f"# {player_name} ({team_name})")
    st.caption("Player profile")
    p1, p2, p3, p4, p5 = st.columns(5)
    p1.metric("Position", position, border=True, height="stretch")
    p2.metric("Minutes", f"{minutes:,}", border=True, height="stretch")
    p3.metric("Avg rating", rating_label, border=True, height="stretch")
    p4.metric("Age", age_label, border=True, height="stretch")
    p5.metric("Height", str(row.get("height_cm") or "-") + " cm", border=True, height="stretch")

    st.markdown(
        "**Available positions**: " + " / ".join(row["available_positions"]) if row.get("available_positions") else "-"
    )

    template_names = list(RADAR_TEMPLATES.keys())
    default_template = default_template_for_position(position)
    default_min_minutes = 300 if minutes >= 300 else 60

    c1, c2 = st.columns([1.25, 1], vertical_alignment="bottom")
    with c1:
        template_name = st.selectbox(
            "Radar template",
            options=template_names,
            index=template_names.index(default_template),
            key=f"player_radar_template_{player_uid}",
        )
    with c2:
        min_minutes = (
            st.segmented_control(
                "Min peer minutes",
                options=[60, 300, 600, 900],
                default=default_min_minutes,
                key=f"player_radar_min_min_{player_uid}",
            )
            or default_min_minutes
        )

    radar_df, peer_count = compute_player_radar_data(
        league_squad_players=league_squad_players,
        player_uid=player_uid,
        template_name=template_name,
        min_minutes=int(min_minutes),
    )
    template = RADAR_TEMPLATES[template_name]
    st.caption(
        f"RADAR · {template.name.upper()} — percentiles vs. {peer_count} league {template.peer_label} "
        f"with {int(min_minutes)}+ minutes"
    )

    if not radar_df.empty:
        spec, alt = build_player_radar_spec(
            radar_df=radar_df,
            player_name=player_name,
            template_name=template_name,
        )
        st.echarts_chart(spec, height=560, key=f"player_radar_chart_{player_uid}", alt=alt)
        st.caption("Bar length / number = league percentile (1-99) · Rim values = raw per-90 or % rate.")
    else:
        st.info("Not enough league data to build a radar chart for this player.")

    ability_column1, ability_column2, ability_column3 = st.columns(3)
    # Hide the savant bar chart mode bar (zoom, pan, etc.) to keep the UI clean and simple
    savant_config = {"displayModeBar": False}

    technical_abilities = {
        t.get("attributes.crossing", "Crossing"): "attributes_crossing",
        t.get("attributes.dribbling", "Dribbling"): "attributes_dribbling",
        t.get("attributes.finishing", "Finishing"): "attributes_finishing",
        t.get("attributes.first_touch", "First Touch"): "attributes_first_touch",
        t.get("attributes.heading", "Heading"): "attributes_heading",
        t.get("attributes.long_shots", "Long Shots"): "attributes_long_shots",
        t.get("attributes.marking", "Marking"): "attributes_marking",
        t.get("attributes.passing", "Passing"): "attributes_passing",
        t.get("attributes.tackling", "Tackling"): "attributes_tackling",
        t.get("attributes.technique", "Technique"): "attributes_technique",
    }

    goalkeeping_abilities = {
        t.get("attributes.aerial_reach", "Aerial Reach"): "attributes_aerial_reach",
        t.get("attributes.command_of_area", "Command of Area"): "attributes_command_of_area",
        t.get("attributes.communication", "Communication"): "attributes_communication",
        t.get("attributes.eccentricity", "Eccentricity"): "attributes_eccentricity",
        t.get("attributes.first_touch", "First Touch"): "attributes_first_touch",
        t.get("attributes.handling", "Handling"): "attributes_handling",
        t.get("attributes.kicking", "Kicking"): "attributes_kicking",
        t.get("attributes.one_on_ones", "One on Ones"): "attributes_one_on_ones",
        t.get("attributes.passing", "Passes"): "attributes_passing",
        t.get("attributes.punching", "Punches"): "attributes_punching",
        t.get("attributes.reflexes", "Reflexes"): "attributes_reflexes",
        t.get("attributes.rushing_out", "Rushing Out"): "attributes_rushing_out",
        t.get("attributes.throwing", "Throwing"): "attributes_throwing",
    }

    set_piece_abilities = {
        t.get("attributes.corners", "Corners"): "attributes_corners",
        t.get("attributes.free_kick_taking", "Free Kicks"): "attributes_free_kick_taking",
        t.get("attributes.long_throws", "Long Throws"): "attributes_long_throws",
        t.get("attributes.penalty_taking", "Penalty Taking"): "attributes_penalty_taking",
    }

    mental_abilities = {
        t.get("attributes.aggression", "Aggression"): "attributes_aggression",
        t.get("attributes.anticipation", "Anticipation"): "attributes_anticipation",
        t.get("attributes.bravery", "Bravery"): "attributes_bravery",
        t.get("attributes.composure", "Composure"): "attributes_composure",
        t.get("attributes.concentration", "Concentration"): "attributes_concentration",
        t.get("attributes.decisions", "Decisions"): "attributes_decisions",
        t.get("attributes.determination", "Determination"): "attributes_determination",
        t.get("attributes.flair", "Flair"): "attributes_flair",
        t.get("attributes.leadership", "Leadership"): "attributes_leadership",
        t.get("attributes.off_the_ball", "Off The Ball"): "attributes_off_the_ball",
        t.get("attributes.positioning", "Positioning"): "attributes_positioning",
        t.get("attributes.teamwork", "Teamwork"): "attributes_teamwork",
        t.get("attributes.vision", "Vision"): "attributes_vision",
        t.get("attributes.work_rate", "Work Rate"): "attributes_work_rate",
    }

    physical_abilities = {
        t.get("attributes.acceleration", "Acceleration"): "attributes_acceleration",
        t.get("attributes.agility", "Agility"): "attributes_agility",
        t.get("attributes.balance", "Balance"): "attributes_balance",
        t.get("attributes.jumping_reach", "Jumping Reach"): "attributes_jumping_reach",
        t.get("attributes.natural_fitness", "Natural Fitness"): "attributes_natural_fitness",
        t.get("attributes.pace", "Pace"): "attributes_pace",
        t.get("attributes.stamina", "Stamina"): "attributes_stamina",
        t.get("attributes.strength", "Strength"): "attributes_strength",
    }

    goalkeeper_technical_abilities = {
        t.get("attributes.free_kick_taking", "Free Kick Taking"): "attributes_free_kick_taking",
        t.get("attributes.penalty_taking", "Penalty Taking"): "attributes_penalty_taking",
        t.get("attributes.technique", "Technique"): "attributes_technique",
    }

    with ability_column1:
        if position == "GK":
            grid = st.grid(2, gap=None, wrap=False, vertical_alignment="center", key="goalkeeping_attrs")
            with grid.cell(column_span="all"):
                st.markdown(f"**{t.get('attributes_group.goalkeeping', 'Goalkeeping')}**")
                st.divider(gap="xxsmall")
            for ability_name, attr_key in goalkeeping_abilities.items():
                grid.text(ability_name, text_alignment="right")
                grid.plotly_chart(
                    savant_bar(int(row[attr_key])), key=f"{ability_name}_{player_uid}", config=savant_config
                )
        else:
            grid = st.grid(2, gap=None, wrap=False, vertical_alignment="center", key="technical_attrs")
            with grid.cell(column_span="all"):
                st.markdown(f"**{t.get('attributes_group.technical', 'Technical')}**")
            for ability_name, attr_key in technical_abilities.items():
                grid.text(ability_name, text_alignment="right")
                grid.plotly_chart(
                    savant_bar(int(row[attr_key])), key=f"{ability_name}_{player_uid}", config=savant_config
                )
            with grid.cell(column_span="all"):
                st.divider(gap="xxsmall")
                st.markdown(f"**{t.get('attributes_group.set_pieces', 'Set Pieces')}**")
            for ability_name, attr_key in set_piece_abilities.items():
                grid.text(ability_name, text_alignment="right")
                grid.plotly_chart(
                    savant_bar(int(row[attr_key])), key=f"{ability_name}_{player_uid}", config=savant_config
                )

    with ability_column2:
        grid = st.grid(2, gap=None, wrap=False, vertical_alignment="center", key="mental_attrs")
        with grid.cell(column_span="all"):
            st.markdown(f"**{t.get('attributes_group.mental', 'Mental')}**")
        for ability_name, attr_key in mental_abilities.items():
            grid.text(ability_name, text_alignment="right")
            grid.plotly_chart(savant_bar(int(row[attr_key])), key=f"{ability_name}_{player_uid}", config=savant_config)

    with ability_column3:
        grid = st.grid(2, gap=None, wrap=False, vertical_alignment="center", key="physical_attrs")
        with grid.cell(column_span="all"):
            st.markdown(f"**{t.get('attributes_group.physical', 'Physical')}**")
        for ability_name, attr_key in physical_abilities.items():
            grid.text(ability_name, text_alignment="right")
            grid.plotly_chart(savant_bar(int(row[attr_key])), key=f"{ability_name}_{player_uid}", config=savant_config)
        if position == "GK":
            with grid.cell(column_span="all"):
                st.divider(gap="xxsmall")
                st.markdown(f"**{t.get('attributes_group.technical', 'Technical')}**")
            for ability_name, attr_key in goalkeeper_technical_abilities.items():
                grid.text(ability_name, text_alignment="right")
                grid.plotly_chart(
                    savant_bar(int(row[attr_key])), key=f"{ability_name}_{player_uid}", config=savant_config
                )
    st.caption(
        t.get(
            "captions.attributes_percentile_savant",
            "Percentiles vs. league peers with 60+ minutes (1-99) · Rim values = raw per-90 or % rate.",
        )
    )

    with st.expander("Raw season stats and attributes", expanded=False):
        st.dataframe(
            translate_dataframe_columns(player, t),
            hide_index=True,
            alt=f"Season statistics and attributes for {player_name}",
        )


@st.fragment
def league_scatter_panel(club_stats: pd.DataFrame, competition_id: int) -> None:
    st.markdown("#### League comparison scatter")

    preset_names = list(SCATTER_PRESETS.keys())
    selected_preset = (
        st.segmented_control(
            "Scatter preset",
            options=preset_names,
            default="Attack vs defense",
            key=f"scatter_preset_{competition_id}",
        )
        or "Attack vs defense"
    )
    preset_cfg = SCATTER_PRESETS[selected_preset]

    club_options = ["None (all clubs)"] + club_stats["club_short_name"].tolist()
    if selected_preset == "Custom":
        metric_keys = list(CLUB_METRICS.keys())
        c1, c2, c3 = st.columns([1, 1, 0.85], vertical_alignment="bottom")
        with c1:
            x_key = st.selectbox(
                "X-axis metric",
                options=metric_keys,
                index=metric_keys.index("xg_per_match"),
                format_func=lambda k: CLUB_METRICS[k].label,
                key=f"scatter_x_{competition_id}",
            )
        with c2:
            y_key = st.selectbox(
                "Y-axis metric",
                options=metric_keys,
                index=metric_keys.index("points_per_match"),
                format_func=lambda k: CLUB_METRICS[k].label,
                key=f"scatter_y_{competition_id}",
            )
        with c3:
            invert_y = st.toggle(
                "Invert Y-axis",
                value=CLUB_METRICS[y_key].lower_is_better,
                key=f"scatter_inv_{competition_id}",
            )
        show_diagonal = False
    else:
        x_key = preset_cfg["x"]
        y_key = preset_cfg["y"]
        invert_y = preset_cfg["invert_y"]
        show_diagonal = preset_cfg["diagonal"]

    highlight_choice = st.selectbox(
        "Highlight club",
        options=club_options,
        index=0,
        key=f"scatter_highlight_{competition_id}",
    )
    highlight_club = None if highlight_choice == "None (all clubs)" else highlight_choice

    st.caption(preset_cfg["description"])
    spec, alt = build_scatter_spec(
        club_stats,
        x_key=x_key,
        y_key=y_key,
        invert_y=invert_y,
        show_diagonal=show_diagonal,
        highlight_club=highlight_club,
    )
    if spec:
        st.echarts_chart(spec, height=430, key=f"scatter_chart_{competition_id}", alt=alt)
    else:
        st.info("Match stats are not available for the selected metrics in this competition.")


@st.fragment
def club_percentile_panel(club_stats: pd.DataFrame, competition_id: int) -> None:
    st.markdown("#### Club percentile rankings")

    team_options = club_stats["team_id"].tolist()
    team_labels = dict(
        zip(
            club_stats["team_id"],
            club_stats.apply(lambda r: f"#{int(r['position'])} {r['club_short_name']}", axis=1),
            strict=True,
        )
    )

    ctrl1, ctrl2 = st.columns([1.05, 1.35], vertical_alignment="bottom")
    with ctrl1:
        selected_team_id = st.selectbox(
            "Club",
            options=team_options,
            index=0,
            format_func=lambda tid: team_labels[tid],
            key=f"savant_club_{competition_id}",
        )
    with ctrl2:
        category = (
            st.segmented_control(
                "Metric group",
                options=["All", "Attack", "Possession", "Defense"],
                default="All",
                key=f"savant_cat_{competition_id}",
            )
            or "All"
        )

    club_row = club_stats[club_stats["team_id"] == selected_team_id].iloc[0]
    club_name = str(club_row["club_short_name"])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Position", f"#{int(club_row['position'])}", border=True, height="stretch")
    m2.metric("Points", f"{int(club_row['points'])}", border=True, height="stretch")
    gd_val = int(club_row["goal_difference"])
    m3.metric("Goal diff", f"{gd_val:+d}", border=True, height="stretch")
    xg_diff = club_row.get("xg_diff_per_match")
    xg_diff_label = f"{xg_diff:+.2f}" if pd.notna(xg_diff) else "-"
    m4.metric("xG diff / m", xg_diff_label, border=True, height="stretch")

    percentile_df = compute_club_percentiles(club_stats, int(selected_team_id), category=category)
    if percentile_df.empty:
        st.info("Not enough league data to compute club percentiles.")
        return

    spec, alt = build_savant_percentile_spec(percentile_df, club_name=club_name)
    chart_height = max(240, 64 + 28 * len(percentile_df))
    st.echarts_chart(spec, height=chart_height, key=f"savant_chart_{competition_id}", alt=alt)
    st.caption(
        "1-99 league percentile (higher is always better; defensive conceded metrics are inverted). "
        "Right column shows the club's raw per-match or percentage value."
    )


@st.fragment
def season_trends_panel(
    club_stats: pd.DataFrame,
    table_history: pd.DataFrame,
    xg_history: pd.DataFrame,
    competition_id: int,
) -> None:
    st.markdown("#### Match-by-match season trends")

    if len(xg_history) == 0:
        st.info("Match stats are not available for the selected metrics in this competition.")
        return

    trend_mode = (
        st.segmented_control(
            "Trend metric",
            options=["Rolling xG vs xGA", "Cumulative points", "Cumulative goal diff", "Rolling xG diff"],
            default="Rolling xG vs xGA",
            key=f"trend_mode_{competition_id}",
        )
        or "Rolling xG vs xGA"
    )

    club_names = club_stats["club_short_name"].tolist()
    default_top_clubs = club_names[: min(4, len(club_names))]

    if trend_mode == "Rolling xG vs xGA":
        c1, c2 = st.columns([1.4, 1], vertical_alignment="bottom")
        with c1:
            selected_club = st.selectbox(
                "Club to track",
                options=club_names,
                index=0,
                key=f"trend_single_club_{competition_id}",
            )
        with c2:
            window = (
                st.segmented_control(
                    "Rolling window (matches)",
                    options=[3, 5, 8, 10],
                    default=5,
                    key=f"trend_window_single_{competition_id}",
                )
                or 5
            )

        spec, alt = build_rolling_xg_spec(xg_history, club_name=selected_club, window=int(window))
        if spec:
            st.echarts_chart(spec, height=360, key=f"trend_chart_{competition_id}", alt=alt)
            club_xg_count = int((xg_history["club_short_name"] == selected_club).sum())
            played_count = int(club_stats.loc[club_stats["club_short_name"] == selected_club, "played"].iloc[0])
            if club_xg_count < played_count:
                st.caption(
                    f"Showing {club_xg_count} matches with detailed match stats out of {played_count} league matches played."
                )
        else:
            st.info("Match-level xG stats are not available for this club.")
    else:
        needs_window = trend_mode == "Rolling xG diff"
        if needs_window:
            c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
            with c1:
                selected_clubs = st.multiselect(
                    "Clubs to compare",
                    options=club_names,
                    default=default_top_clubs,
                    max_selections=8,
                    key=f"trend_clubs_{competition_id}",
                )
            with c2:
                window = (
                    st.segmented_control(
                        "Rolling window (matches)",
                        options=[3, 5, 8, 10],
                        default=5,
                        key=f"trend_window_multi_{competition_id}",
                    )
                    or 5
                )
        else:
            selected_clubs = st.multiselect(
                "Clubs to compare",
                options=club_names,
                default=default_top_clubs,
                max_selections=8,
                key=f"trend_clubs_{competition_id}",
            )
            window = None

        if not selected_clubs:
            st.info("Select at least one club to view season trends.")
            return

        if trend_mode == "Cumulative points":
            spec, alt = build_multi_club_trend_spec(
                table_history,
                selected_clubs,
                x_col="matchday",
                value_col="cumulative_points",
                y_label="Cumulative points",
                x_label="Matchday",
            )
        elif trend_mode == "Cumulative goal diff":
            spec, alt = build_multi_club_trend_spec(
                table_history,
                selected_clubs,
                x_col="matchday",
                value_col="cumulative_goal_diff",
                y_label="Cumulative goal difference",
                x_label="Matchday",
                zero_line=True,
            )
        else:
            spec, alt = build_multi_club_trend_spec(
                xg_history,
                selected_clubs,
                x_col="match_num",
                value_col="xg_diff",
                y_label=f"{window}-match rolling xG diff",
                x_label="Match #",
                rolling_window=int(window) if window is not None else 5,
                zero_line=True,
            )

        if spec:
            st.echarts_chart(spec, height=360, key=f"trend_chart_{competition_id}", alt=alt)
        else:
            st.info("Match history data is not available for this selection.")


@st.fragment
def player_comparison_panel(league_squad_players: pd.DataFrame, competition_id: int) -> None:
    if league_squad_players.empty:
        st.info("No player statistics are available for this competition.")
        return

    with st.container(border=True):
        f1, f2, f3 = st.columns([1.3, 1.2, 0.9], vertical_alignment="bottom")
        with f1:
            position_group = st.selectbox(
                "Position group",
                options=list(POSITION_GROUPS.keys()),
                index=0,
                key=f"pcomp_pos_{competition_id}",
            )
        with f2:
            min_minutes = (
                st.segmented_control(
                    "Min minutes",
                    options=[60, 300, 600, 900, 1500],
                    default=600,
                    key=f"pcomp_min_{competition_id}",
                )
                or 600
            )
        with f3:
            max_age = st.slider(
                "Max age",
                min_value=17,
                max_value=42,
                value=42,
                key=f"pcomp_age_{competition_id}",
            )

        filtered = prepare_league_players(
            league_squad_players,
            position_group=position_group,
            min_minutes=int(min_minutes),
            max_age=int(max_age),
        )

        club_options = ["None (all clubs)"] + sorted(
            league_squad_players["club_short_name"].dropna().astype(str).unique().tolist()
        )
        player_options = ["None"] + (
            sorted(filtered["player_name"].dropna().astype(str).unique().tolist()) if not filtered.empty else []
        )

        h1, h2, h3 = st.columns([1, 1, 1.1], vertical_alignment="bottom")
        with h1:
            highlight_club_choice = st.selectbox(
                "Highlight club",
                options=club_options,
                index=0,
                key=f"pcomp_hl_club_{competition_id}",
            )
        with h2:
            highlight_player_choice = st.selectbox(
                "Highlight player",
                options=player_options,
                index=0,
                key=f"pcomp_hl_player_{competition_id}",
            )
        with h3:
            layout_mode = (
                st.segmented_control(
                    "View mode",
                    options=["Focused explorer", "All styles (2x2)"],
                    default="Focused explorer",
                    key=f"pcomp_layout_{competition_id}",
                )
                or "Focused explorer"
            )

        highlight_club = None if highlight_club_choice == "None (all clubs)" else highlight_club_choice
        highlight_player = None if highlight_player_choice == "None" else highlight_player_choice
        st.caption(
            f"Showing {len(filtered)} league players ({position_group}, {int(min_minutes)}+ min, age <= {int(max_age)})."
        )

    if filtered.empty:
        st.info("No players match the current position, minutes, and age filters. Try lowering Min minutes.")
        return

    sort_metric_col = "average_rating"

    if layout_mode == "All styles (2x2)":
        for row_start in range(0, len(OVERVIEW_PRESET_KEYS), 2):
            row_keys = OVERVIEW_PRESET_KEYS[row_start : row_start + 2]
            cols = st.columns(2, gap="medium")
            for col, preset_name in zip(cols, row_keys, strict=True):
                preset_cfg = STYLE_PRESETS[preset_name]
                with col.container(border=True, height="stretch"):
                    st.markdown(f"#### {preset_name}")
                    st.caption(preset_cfg["description"])
                    fig, alt = build_player_style_scatter_figure(
                        filtered,
                        x_key=preset_cfg["x"],
                        y_key=preset_cfg["y"],
                        size_key=preset_cfg.get("size"),
                        show_diagonal=preset_cfg["diagonal"],
                        highlight_club=highlight_club,
                        highlight_player=highlight_player,
                        compact=True,
                    )
                    if fig is not None:
                        st.plotly_chart(
                            fig,
                            width="stretch",
                            height=370,
                            theme="streamlit",
                            config={"displaylogo": False, "scrollZoom": False},
                            key=f"pcomp_grid_{preset_name}_{competition_id}",
                            alt=alt,
                        )
                    else:
                        st.info(f"Not enough player stats for {preset_name}.")
    else:
        preset_names = list(STYLE_PRESETS.keys())
        default_preset = "Goalkeeping" if position_group == "GK (Goalkeepers)" else "Attacking style"
        style_preset = (
            st.segmented_control(
                "Playing style category",
                options=preset_names,
                default=default_preset,
                key=f"pcomp_style_{competition_id}",
            )
            or default_preset
        )
        preset_cfg = STYLE_PRESETS[style_preset]

        # If user selects Goalkeeping while on an outfield group, automatically inspect league GKs
        chart_players = filtered
        if preset_cfg["gk_only"] and position_group != "GK (Goalkeepers)":
            chart_players = prepare_league_players(
                league_squad_players,
                position_group="GK (Goalkeepers)",
                min_minutes=int(min_minutes),
                max_age=int(max_age),
            )
            st.caption(
                f"Showing {len(chart_players)} GK (Goalkeepers) with {int(min_minutes)}+ min for goalkeeping metrics."
            )

        if style_preset == "Custom":
            metric_keys = list(PLAYER_METRICS.keys())
            size_options = ["None"] + metric_keys
            cx1, cx2, cx3 = st.columns(3)
            with cx1:
                x_key = st.selectbox(
                    "X-axis stat",
                    options=metric_keys,
                    index=metric_keys.index("passes_attempted_per_90"),
                    format_func=lambda k: PLAYER_METRICS[k].label,
                    key=f"pcomp_custom_x_{competition_id}",
                )
            with cx2:
                y_key = st.selectbox(
                    "Y-axis stat",
                    options=metric_keys,
                    index=metric_keys.index("expected_assists_per_90"),
                    format_func=lambda k: PLAYER_METRICS[k].label,
                    key=f"pcomp_custom_y_{competition_id}",
                )
            with cx3:
                size_choice = st.selectbox(
                    "Bubble weight (optional)",
                    options=size_options,
                    index=0,
                    format_func=lambda k: "None" if k == "None" else PLAYER_METRICS[k].label,
                    key=f"pcomp_custom_size_{competition_id}",
                )
            size_key = None if size_choice == "None" else size_choice
            show_diagonal = False
            extra_leaders = [k for k in (x_key, y_key, size_key) if k is not None]
            leader_options = list(dict.fromkeys(extra_leaders + preset_cfg["leaders"]))
        else:
            x_key = preset_cfg["x"]
            y_key = preset_cfg["y"]
            size_key = preset_cfg.get("size")
            show_diagonal = preset_cfg["diagonal"]
            leader_options = preset_cfg["leaders"]

        scatter_col, leaders_col = st.columns([1.45, 1], gap="medium")
        with scatter_col.container(border=True, height="stretch"):
            st.markdown(f"#### {style_preset}")
            st.caption(preset_cfg["description"])
            fig, alt = build_player_style_scatter_figure(
                chart_players,
                x_key=x_key,
                y_key=y_key,
                size_key=size_key,
                show_diagonal=show_diagonal,
                highlight_club=highlight_club,
                highlight_player=highlight_player,
            )
            if fig is not None:
                st.plotly_chart(
                    fig,
                    width="stretch",
                    height=470,
                    theme="streamlit",
                    config={"displaylogo": False, "scrollZoom": False},
                    key=f"pcomp_scatter_{competition_id}",
                    alt=alt,
                )
            else:
                st.info("Not enough player data for the selected metrics.")

        with leaders_col.container(border=True, height="stretch"):
            st.markdown("#### Top league performers")
            leader_key = st.selectbox(
                "Rank by stat",
                options=leader_options,
                index=0,
                format_func=lambda k: PLAYER_METRICS[k].label,
                key=f"pcomp_leader_metric_{competition_id}_{style_preset}",
            )
            bar_spec, bar_alt = build_player_leaders_bar_spec(
                chart_players,
                metric_key=leader_key,
                top_n=12,
                highlight_club=highlight_club,
                highlight_player=highlight_player,
            )
            if bar_spec:
                st.echarts_chart(bar_spec, height=430, key=f"pcomp_leaders_{competition_id}", alt=bar_alt)
            else:
                st.info("Not enough player data to rank performers.")
            sort_metric_col = PLAYER_METRICS[leader_key].column

        filtered = chart_players

    st.markdown("#### League players leaderboard")
    table_cols = [
        "player_uid",
        "player_name",
        "club_short_name",
        "available_positions",
        "age",
        "minutes",
        "average_rating",
        "goals_per_90",
        "non_penalty_expected_goals_per_90",
        "shots_per_90",
        "expected_assists_per_90",
        "open_play_key_passes_per_90",
        "dribbles_per_90",
        "passes_attempted_per_90",
        "pass_completion_percent",
        "progressive_passes_per_90",
        "tackles_completed_per_90",
        "interceptions_per_90",
        "pressures_completed_per_90",
        "possession_won_per_90",
        "headers_won_percent",
        "distance_km_per_90",
    ]
    if position_group == "GK (Goalkeepers)" or (
        layout_mode == "Focused explorer" and STYLE_PRESETS.get(style_preset, {}).get("gk_only")
    ):
        table_cols = [
            "player_uid",
            "player_name",
            "club_short_name",
            "position",
            "age",
            "minutes",
            "average_rating",
            "expected_goals_prevented_per_90",
            "save_percent",
            "goals_allowed_per_90",
            "clean_sheet_pct",
            "pass_completion_percent",
            "passes_completed_per_90",
            "progressive_passes_per_90",
        ]

    available_cols = [c for c in table_cols if c in filtered.columns]
    table_df = filtered[available_cols].copy()
    if sort_metric_col in table_df.columns:
        ascending = any(m.column == sort_metric_col and m.lower_is_better for m in PLAYER_METRICS.values())
        table_df = table_df.sort_values(sort_metric_col, ascending=ascending, na_position="last").reset_index(drop=True)
    table_df = table_df.round(2)
    table_df["view"] = ":material/side_navigation: View"

    pcomp_click_key = f"pcomp_player_view_{competition_id}"
    st.dataframe(
        translate_dataframe_columns(table_df, t),
        column_config={
            "view": st.column_config.ButtonColumn("", type="tertiary", pinned=True, key=pcomp_click_key),
        },
        hide_index=True,
        alt=f"League players style statistics for {position_group}",
    )
    open_clicked_player(league_squad_players=league_squad_players, table=table_df, key=pcomp_click_key)


def filter_league_injuries(save_path: str, club_stats: pd.DataFrame) -> pd.DataFrame:
    """Filter cached save injuries to clubs in the active league and attach short club names."""
    all_injuries = load_all_injuries_df(save_path)
    if all_injuries.empty or club_stats.empty or "club_uid" not in all_injuries.columns:
        return pd.DataFrame()

    club_uid_set = set(club_stats["club_uid"].dropna().astype(int).tolist())
    league_inj = all_injuries[all_injuries["club_uid"].isin(club_uid_set)].copy()
    if league_inj.empty:
        return pd.DataFrame()

    short_name_map = dict(zip(club_stats["club_uid"].astype(int), club_stats["club_short_name"], strict=True))
    league_inj["club_short_name"] = league_inj["club_uid"].astype(int).map(short_name_map)
    if "team_slot" in league_inj.columns:
        league_inj["team_group"] = league_inj["team_slot"].apply(
            lambda v: "First team" if pd.notna(v) and int(v) == 0 else "Reserves / Youth"
        )
    else:
        league_inj["team_group"] = "First team"
    return league_inj.reset_index(drop=True)


def _render_injury_timeline_and_tables(
    scoped_injuries: pd.DataFrame,
    *,
    subject_label: str,
    max_players: int | None,
    include_club: bool,
    chart_key: str,
) -> None:
    """Render the Swimlane Event Timeline, counted summary table, and event log (no finances)."""
    swim_fig, swim_alt = build_injury_swimlane_figure(
        scoped_injuries,
        max_players=max_players,
        include_club=include_club,
    )
    if swim_fig is not None:
        st.plotly_chart(
            swim_fig,
            width="stretch",
            theme="streamlit",
            config={"displaylogo": False, "scrollZoom": False},
            key=chart_key,
            alt=swim_alt,
        )
        st.caption(
            "Circle = Training · Diamond = Match · Color & marker size = severity (Slight -> Major). "
            "Save injury history spans a rolling ~2-year window."
        )
    else:
        st.info("No timestamped injury records match the selected filters.")

    sum_col, log_col = st.columns([1, 1.5], gap="medium")
    with sum_col:
        st.markdown("##### Counted summary")
        summary_df = build_injury_summary_table(scoped_injuries)
        if not summary_df.empty:
            st.dataframe(
                translate_dataframe_columns(summary_df, t),
                hide_index=True,
                alt=f"{subject_label} injury counts grouped by cause and severity",
            )
        else:
            st.info("No summary counts available.")

    with log_col:
        st.markdown("##### Injury event log")
        candidate_cols = (
            ["date", "club_short_name", "player_name", "type_name", "cause", "severity"]
            if include_club
            else ["date", "player_name", "type_name", "cause", "severity"]
        )
        inj_cols = [c for c in candidate_cols if c in scoped_injuries.columns and scoped_injuries[c].notna().any()]
        if inj_cols:
            inj_table = (
                scoped_injuries[inj_cols].sort_values("date", ascending=False)
                if "date" in inj_cols
                else scoped_injuries[inj_cols]
            )
            st.dataframe(
                translate_dataframe_columns(inj_table, t),
                hide_index=True,
                alt=f"{subject_label} player injury records",
            )
        else:
            st.info("No injury events match the selected filters.")


@st.fragment
def league_injuries_panel(
    club_stats: pd.DataFrame,
    save_path: str,
    competition_name: str,
    competition_id: int,
) -> None:
    st.subheader(":material/personal_injury: League injury timeline & summary")
    league_injuries = filter_league_injuries(save_path=save_path, club_stats=club_stats)
    if league_injuries.empty:
        st.info("No injury records found for clubs in this competition.")
        return

    with st.container(border=True):
        c1, c2, c3 = st.columns([1.2, 1.25, 0.95], vertical_alignment="bottom")
        club_options = ["All clubs"] + club_stats["club_short_name"].tolist()
        with c1:
            selected_club = st.selectbox(
                "Club",
                options=club_options,
                index=0,
                key=f"lg_inj_club_{competition_id}",
            )
        with c2:
            team_scope = (
                st.segmented_control(
                    "Squad group",
                    options=["First team", "Reserves / Youth", "All teams"],
                    default="First team",
                    key=f"lg_inj_scope_{competition_id}",
                )
                or "First team"
            )
        with c3:
            top_players_choice = (
                st.segmented_control(
                    "Players shown",
                    options=["Top 15", "Top 25", "All"],
                    default="Top 15",
                    key=f"lg_inj_top_{competition_id}",
                )
                or "Top 15"
            )

        scoped = league_injuries
        if selected_club != "All clubs":
            scoped = scoped[scoped["club_short_name"] == selected_club]
        if team_scope != "All teams" and "team_group" in scoped.columns:
            scoped = scoped[scoped["team_group"] == team_scope]

        max_players = {"Top 15": 15, "Top 25": 25, "All": None}[top_players_choice]
        include_club = selected_club == "All clubs"
        subject = competition_name if include_club else selected_club
        _render_injury_timeline_and_tables(
            scoped,
            subject_label=subject,
            max_players=max_players,
            include_club=include_club,
            chart_key=f"lg_inj_swimlane_{competition_id}",
        )


@st.fragment
def team_view(
    team_id: int,
    club_uid: int,
    club_name: str,
    save_path: str,
    league_matches: pd.DataFrame,
    league_squad_players: pd.DataFrame,
    competition_id: int,
):
    team_squad = league_squad_players.query(f"team_id == {team_id}")
    team_squad = team_squad.sort_values("position", key=lambda col: col.map(POSITION_ORDER))

    st.header("Squad")
    st.subheader("Goalkeepers")
    team_goalkeepers = team_squad.query("position == 'GK'")[
        BASE_SQUAD_COLUMNS
        + [
            "mistakes_leading_to_goal",
            "clean_sheets",
            "goals_allowed",
            "saves_held",
            "saves_parried",
            "saves_tipped",
            "shots_on_target_faced",
            "expected_goals_prevented",
        ]
    ].copy()
    team_goalkeepers["view"] = ":material/side_navigation: View"
    gk_key = f"goal_keeper_view_{competition_id}"
    st.dataframe(
        translate_dataframe_columns(team_goalkeepers, t),
        column_config={
            "view": st.column_config.ButtonColumn("", type="tertiary", pinned=True, key=gk_key),
        },
        hide_index=True,
        alt="Goalkeeper season statistics for the selected club",
    )
    open_clicked_player(league_squad_players=league_squad_players, table=team_goalkeepers, key=gk_key)

    st.subheader("Field players")
    team_field_players = team_squad.query("position != 'GK'")[
        BASE_SQUAD_COLUMNS
        + [
            "goals_per_90",
            "expected_goals_per_90",
            "non_penalty_expected_goals_per_90",
            "shots_per_90",
            "shots_on_target_per_90",
            "expected_assists_per_90",
            "passes_attempted_per_90",
            "pass_completion_percent",
            "progressive_passes_per_90",
            "open_play_key_passes_per_90",
            "open_play_crosses_attempted_per_90",
            "open_play_crosses_completed_per_90",
            "dribbles_per_90",
            "distance_km_per_90",
            "headers_won_per_90",
            "tackles_completed_per_90",
            "key_tackles_per_90",
            "interceptions_per_90",
            "possession_lost_per_90",
            "possession_won_per_90",
            "blocks_per_90",
            "shots_blocked_per_90",
            "clearances_per_90",
        ]
    ].copy()
    team_field_players["view"] = ":material/side_navigation: View"
    fp_key = f"field_player_view_{competition_id}"
    st.dataframe(
        translate_dataframe_columns(team_field_players, t),
        column_config={
            "view": st.column_config.ButtonColumn("", type="tertiary", pinned=True, key=fp_key),
        },
        hide_index=True,
        alt="Outfield player season statistics for the selected club",
    )
    open_clicked_player(league_squad_players=league_squad_players, table=team_field_players, key=fp_key)

    st.subheader("Matches")
    if len(league_matches) > 0:
        club_match_data = league_matches.query(f"team_id == {team_id}")
        pos = club_match_data.columns.get_loc("date")
        st.dataframe(
            translate_dataframe_columns(club_match_data.iloc[:, pos:], t),
            hide_index=True,
            alt="Match-by-match stats log for the selected club",
        )
    else:
        st.info("Match stats are not available for the selected metrics in this competition.")

    st.subheader("Injuries")
    all_injuries = load_all_injuries_df(save_path)
    club_injuries = (
        all_injuries[all_injuries["club_uid"] == club_uid].copy()
        if not all_injuries.empty and "club_uid" in all_injuries.columns
        else pd.DataFrame()
    )
    with st.container(border=True):
        if club_injuries.empty:
            st.info(f"No injury records found for {club_name}.")
        else:
            if "team_slot" in club_injuries.columns:
                club_injuries["team_group"] = club_injuries["team_slot"].apply(
                    lambda v: "First team" if pd.notna(v) and int(v) == 0 else "Reserves / Youth"
                )
            else:
                club_injuries["team_group"] = "First team"

            ic1, ic2 = st.columns([1.2, 1], vertical_alignment="bottom")
            with ic1:
                td_scope = (
                    st.segmented_control(
                        "Squad group",
                        options=["First team", "Reserves / Youth", "All teams"],
                        default="First team",
                        key=f"td_inj_scope_{competition_id}_{club_uid}",
                    )
                    or "First team"
                )
            with ic2:
                td_top = (
                    st.segmented_control(
                        "Players shown",
                        options=["Top 15", "Top 25", "All"],
                        default="Top 15",
                        key=f"td_inj_top_{competition_id}_{club_uid}",
                    )
                    or "Top 15"
                )

            scoped_club_inj = (
                club_injuries[club_injuries["team_group"] == td_scope] if td_scope != "All teams" else club_injuries
            )
            max_players = {"Top 15": 15, "Top 25": 25, "All": None}[td_top]
            _render_injury_timeline_and_tables(
                scoped_club_inj,
                subject_label=club_name,
                max_players=max_players,
                include_club=False,
                chart_key=f"td_inj_swimlane_{competition_id}_{club_uid}",
            )


def reset_competition() -> None:
    st.session_state["tier"] = None
    st.session_state.pop("competition_id", None)
    st.session_state.pop("detail_view_type", None)


fm_save_path = str(st.session_state["fm_save_path"])
nations = load_nations()
t = get_locale_map()

grid = st.grid(2)

with grid.cell():
    nation_id = st.selectbox(
        "Select nation",
        options=list(nations.keys()),
        format_func=lambda x: nations[x],
        key="nation_id",
        on_change=reset_competition,
    )

with grid.cell():
    nation_id = st.session_state.get("nation_id")
    nation_tiers = load_nation_tiers(nation_id=int(nation_id))
    tier = st.selectbox(
        "Select competition",
        options=list(nation_tiers.keys()),
        index=None,
        placeholder="Choose a competition",
        format_func=lambda x: nation_tiers[x],
        key="tier",
    )

with grid.cell(column_span="all"):
    tier = st.session_state.get("tier")
    if tier is None:
        st.info("Select a competition to view standings, club stats, and player comparisons.")
    else:
        competitions = load_competitions(nation_id=int(nation_id), tier=int(tier))
        comp_items = list(competitions.items())
        tabs = st.tabs([name for _, name in comp_items], on_change="rerun")
        for (competition_data_id, competition_name), tab in zip(comp_items, tabs, strict=True):
            if tab.open:
                with tab:
                    club_stats, league_matches, league_squad_players, table_history, xg_history = load_league_bundle(
                        save_path=fm_save_path,
                        competition_database_id=int(competition_data_id),
                    )
                    if club_stats.empty:
                        st.info(f"No league table data found for {competition_name}.")
                        continue

                    st.session_state.competition_id = competition_data_id

                    league_view = club_stats[
                        [
                            "position",
                            "club_short_name",
                            "played",
                            "won",
                            "drawn",
                            "lost",
                            "points",
                            "goals_for",
                            "goals_against",
                            "expected_goals",
                            "non_penalty_expected_goals",
                            "expected_goals_against",
                            "distance_km",
                        ]
                    ].round(2)
                    league_view.insert(
                        league_view.columns.get_loc("goals_against") + 1,
                        "goal_difference",
                        league_view["goals_for"] - league_view["goals_against"],
                    )
                    league_view = league_view.rename(
                        columns={
                            "position": t.get("league_view.position", "Position"),
                            "club_short_name": t.get("league_view.club_short_name", "Club"),
                            "played": t.get("league_view.played", "Played"),
                            "won": t.get("league_view.won", "Won"),
                            "drawn": t.get("league_view.drawn", "Drawn"),
                            "lost": t.get("league_view.lost", "Lost"),
                            "points": t.get("league_view.points", "Points"),
                            "goals_for": t.get("league_view.goals_for", "GF"),
                            "expected_goals": t.get("league_view.expected_goals", "xG"),
                            "goals_against": t.get("league_view.goals_against", "GA"),
                            "goal_difference": t.get("league_view.goal_difference", "GD"),
                            "non_penalty_expected_goals": t.get("league_view.non_penalty_expected_goals", "npxG"),
                            "expected_goals_against": t.get("league_view.expected_goals_against", "xGA"),
                            "distance_km": t.get("league_view.distance_km", "Distance(km)"),
                        }
                    )
                    league_view["view"] = ":material/description: View"
                    click_key = f"club_click_{competition_data_id}"

                    def switch_detail_view(tab):
                        st.session_state.detail_view_type = tab

                    st.dataframe(
                        league_view,
                        column_config={
                            "view": st.column_config.ButtonColumn(
                                "",
                                on_click=switch_detail_view,
                                args=(t.get("navigation.team_details", "Team Details"),),
                                type="tertiary",
                                pinned=True,
                                key=click_key,
                            ),
                        },
                        hide_index=True,
                        alt=f"{competition_name} standings and expected goals summary",
                    )

                    def on_tab_change():
                        # st.toast(f"{st.session_state.detail_view_type}に移動します")
                        return

                    club_comparison, player_comparison, team_detail, injuries_tab = st.tabs(
                        [
                            t.get("navigation.club_stats", "Club Stats"),
                            t.get("navigation.player_stats", "Player Stats"),
                            t.get("navigation.team_details", "Team Details"),
                            t.get("navigation.injuries", "Injuries"),
                        ],
                        on_change=on_tab_change,
                        key="detail_view_type",
                    )

                    if club_comparison.open:
                        with club_comparison:
                            st.subheader(":material/analytics: Club stats plots")
                            scatter_col, savant_col = st.columns([1.15, 1], gap="medium")
                            with scatter_col.container(border=True, height="stretch"):
                                league_scatter_panel(club_stats, int(competition_data_id))
                            with savant_col.container(border=True, height="stretch"):
                                club_percentile_panel(club_stats, int(competition_data_id))

                            with st.container(border=True):
                                season_trends_panel(
                                    club_stats=club_stats,
                                    table_history=table_history,
                                    xg_history=xg_history,
                                    competition_id=int(competition_data_id),
                                )

                    if player_comparison.open:
                        with player_comparison:
                            st.subheader(":material/analytics: League player style stats")
                            player_comparison_panel(
                                league_squad_players=league_squad_players,
                                competition_id=int(competition_data_id),
                            )

                    if team_detail.open:
                        with team_detail:
                            click = st.session_state.get(click_key)
                            if click is not None:
                                selected_row = club_stats.iloc[click.row]
                                team_view(
                                    team_id=int(selected_row["team_id"]),
                                    club_uid=int(selected_row["club_uid"]),
                                    club_name=str(selected_row["club_short_name"]),
                                    save_path=fm_save_path,
                                    league_matches=league_matches,
                                    league_squad_players=league_squad_players,
                                    competition_id=int(competition_data_id),
                                )
                            else:
                                st.info("Click the 'View' button in the league table to see team details.")

                    if injuries_tab.open:
                        with injuries_tab:
                            league_injuries_panel(
                                club_stats=club_stats,
                                save_path=fm_save_path,
                                competition_name=competition_name,
                                competition_id=int(competition_data_id),
                            )
