import fmsave
import pandas as pd
import streamlit as st

from managed_club_stats import (
    build_age_minutes_scatter_figure,
    build_contract_expiry_bar_figure,
    build_finance_trend_figure,
    build_injury_summary_table,
    build_injury_swimlane_figure,
    build_position_depth_bar_figure,
    build_squad_performance_bar_figure,
    build_wage_minutes_scatter_figure,
    format_currency,
    prepare_managed_squad,
)
from player_comparison import POSITION_COLOR_ORDER
from save_context import get_locale_map, load_all_injuries_df, open_career_save, translate_dataframe_columns


@st.cache_data(max_entries=8, show_spinner="Loading managed clubs...")
def load_managed_clubs_df(save_path: str) -> pd.DataFrame:
    career_save = open_career_save(save_path)
    managed = career_save.managed_clubs()
    if len(managed) == 0:
        return pd.DataFrame()
    return managed.to_pandas()


@st.cache_data(max_entries=8, show_spinner="Loading clubs...")
def load_preview_clubs_df(save_path: str) -> pd.DataFrame:
    career_save = open_career_save(save_path)
    # Filter to men's clubs only for preview, as the managed club dashboard is designed for men's football.
    # Note: Career saves clubs() does not work with where() for gender filtering, so we use pandas query instead.
    clubs = career_save.clubs().to_pandas().query("gender == 'men'")
    if clubs.empty:
        return pd.DataFrame()
    cols = [c for c in ["uid", "name", "short_name", "reputation", "last_league_position"] if c in clubs.columns]
    df = clubs[cols].dropna(subset=["uid", "name"]).copy()
    if "reputation" in df.columns:
        df = df.sort_values("reputation", ascending=False)
    return df.head(200).reset_index(drop=True)


@st.cache_data(max_entries=16, show_spinner="Loading club squad and finances...")
def load_club_workspace(
    save_path: str,
    club_uid: int,
    stats_kind: str,
) -> tuple[dict[str, object], pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    career_save = open_career_save(save_path)

    club_rows = career_save.clubs().where(uid=club_uid).to_pandas()
    club_info: dict[str, object] = {}
    if not club_rows.empty:
        c0 = club_rows.iloc[0]
        club_info = {
            "uid": int(c0["uid"]),
            "name": str(c0.get("name") or "-"),
            "short_name": str(c0.get("short_name") or c0.get("name") or "-"),
            "reputation": int(c0["reputation"]) if pd.notna(c0.get("reputation")) else None,
            "last_league_position": (
                int(c0["last_league_position"]) if pd.notna(c0.get("last_league_position")) else None
            ),
        }

    players_df = career_save.players().where(club_uid=club_uid).to_pandas()
    kind_enum = fmsave.SeasonStatsKind.LEAGUE if stats_kind == "League" else fmsave.SeasonStatsKind.OVERALL
    season_stats_df = career_save.player_season_stats().where(club_uid=club_uid, kind=kind_enum).to_pandas()
    squad_df = prepare_managed_squad(players_df, season_stats_df)

    finances_df = career_save.finances().where(club_uid=club_uid).to_pandas()
    all_injuries_df = load_all_injuries_df(save_path)
    if not all_injuries_df.empty and "club_uid" in all_injuries_df.columns:
        injuries_df = all_injuries_df[all_injuries_df["club_uid"] == club_uid].reset_index(drop=True)
    else:
        injuries_df = pd.DataFrame()

    return club_info, squad_df, finances_df, injuries_df, season_stats_df


fm_save_path = str(st.session_state["fm_save_path"])
t = get_locale_map()

managed_df = load_managed_clubs_df(fm_save_path)
selected_managed_row = None
selected_club_uid: int | None = None

if not managed_df.empty:
    if len(managed_df) == 1:
        selected_managed_row = managed_df.iloc[0]
        selected_club_uid = int(selected_managed_row["club_uid"])
    else:
        club_uids = managed_df["club_uid"].astype(int).tolist()
        club_labels = {
            int(r["club_uid"]): f"{r['club_name']} ({r.get('manager_name', 'Manager')})"
            for _, r in managed_df.iterrows()
        }
        selected_club_uid = st.selectbox(
            "Managed club",
            options=club_uids,
            format_func=lambda uid: club_labels[uid],
            key="mc_selected_managed_club",
        )
        selected_managed_row = managed_df[managed_df["club_uid"] == selected_club_uid].iloc[0]
else:
    st.info(
        "No active managed club was found in this save (unemployed / between jobs). "
        "Select any club below to preview the Managed Club dashboard."
    )
    preview_clubs = load_preview_clubs_df(fm_save_path)
    if preview_clubs.empty:
        st.warning("No clubs were found in this save file.")
        st.stop()

    club_uids = preview_clubs["uid"].astype(int).tolist()
    club_labels = {
        int(r["uid"]): f"{r['name']} (Rep {int(r['reputation'])})" if pd.notna(r.get("reputation")) else str(r["name"])
        for _, r in preview_clubs.iterrows()
    }
    selected_club_uid = st.selectbox(
        "Preview club",
        options=club_uids,
        index=0,
        format_func=lambda uid: club_labels[uid],
        key="mc_preview_club",
    )

if selected_club_uid is None:
    st.stop()

stats_scope = (
    st.segmented_control(
        "Season stats scope",
        options=["Overall", "League"],
        default="Overall",
        key="mc_stats_scope",
    )
    or "Overall"
)

club_info, squad_df, finances_df, injuries_df, season_stats_df = load_club_workspace(
    save_path=fm_save_path,
    club_uid=int(selected_club_uid),
    stats_kind=stats_scope,
)

club_title = str(
    club_info.get("name") or (selected_managed_row["club_name"] if selected_managed_row is not None else "Club")
)
if selected_managed_row is not None:
    st.subheader(f":material/shield: {club_title}")
    st.caption(f"Manager: {selected_managed_row.get('manager_name', '-')}")
else:
    st.subheader(f":material/shield: {club_title} (Preview)")
    rep = club_info.get("reputation")
    st.caption(f"Club reputation: {rep}" if rep is not None else "Previewing club squad from save file")

first_team_df = squad_df[squad_df["team_group"] == "First team"] if not squad_df.empty else pd.DataFrame()
avg_age = float(first_team_df["age"].mean()) if not first_team_df.empty and first_team_df["age"].notna().any() else None
avg_rating = (
    float(first_team_df["average_rating"].dropna().mean())
    if not first_team_df.empty
    and "average_rating" in first_team_df.columns
    and first_team_df["average_rating"].notna().any()
    else None
)
weekly_payroll = (
    float(squad_df["contract_wage"].fillna(0).sum())
    if not squad_df.empty and "contract_wage" in squad_df.columns
    else None
)
balance_val = None
if selected_managed_row is not None and pd.notna(selected_managed_row.get("balance")):
    balance_val = float(selected_managed_row["balance"])
elif not finances_df.empty and "balance" in finances_df.columns:
    valid_bal = pd.to_numeric(finances_df.sort_values("month")["balance"], errors="coerce").dropna()
    if not valid_bal.empty:
        balance_val = float(valid_bal.iloc[-1])

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("First team / Total", f"{len(first_team_df)} / {len(squad_df)}", border=True, height="stretch")
k2.metric("First-team avg age", f"{avg_age:.1f}" if avg_age is not None else "-", border=True, height="stretch")
k3.metric(
    "First-team avg rating", f"{avg_rating:.2f}" if avg_rating is not None else "-", border=True, height="stretch"
)
k4.metric("Weekly payroll", format_currency(weekly_payroll), border=True, height="stretch")
k5.metric("Club balance", format_currency(balance_val), border=True, height="stretch")

if squad_df.empty:
    st.info("No squad player records found for this club.")
    st.stop()

with st.container(border=True):
    f1, f2 = st.columns([1, 1.4], vertical_alignment="bottom")
    with f1:
        team_scope = (
            st.segmented_control(
                "Squad group",
                options=["First team", "Reserves / Youth", "All teams"],
                default="First team",
                key="mc_team_scope",
            )
            or "First team"
        )
    with f2:
        selected_buckets = st.pills(
            "Filter positions",
            options=list(POSITION_COLOR_ORDER),
            selection_mode="multi",
            key="mc_pos_buckets",
        )

filtered_squad = squad_df.copy()
if team_scope != "All teams":
    filtered_squad = filtered_squad[filtered_squad["team_group"] == team_scope]
if selected_buckets:
    filtered_squad = filtered_squad[filtered_squad["pos_bucket"].isin(selected_buckets)]
filtered_squad = filtered_squad.reset_index(drop=True)

tab_squad, tab_contracts, tab_fin_inj, tab_report = st.tabs(
    ["Squad & Performance", "Contracts & Wages", "Finances & Injuries", "Season Squad Report"],
    on_change="rerun",
)

if tab_squad.open:
    with tab_squad:
        if filtered_squad.empty:
            st.info("No squad players match the selected squad group and position filters.")
        else:
            roster_cols = [
                c
                for c in [
                    "uid",
                    "name",
                    "position",
                    "team_group",
                    "age",
                    "height_cm",
                    "contract_squad_status",
                    "contract_wage",
                    "contract_end",
                    "transfer_value",
                    "morale",
                    "on_loan",
                    "starts",
                    "substitute_appearances",
                    "minutes",
                    "goals",
                    "assists",
                    "expected_goals",
                    "expected_assists",
                    "average_rating",
                ]
                if c in filtered_squad.columns
            ]
            roster_df = filtered_squad[roster_cols].copy().round(2)
            st.dataframe(
                translate_dataframe_columns(roster_df, t),
                hide_index=True,
                alt=f"{club_title} squad roster with contract and season performance stats",
            )

            c_left, c_right = st.columns([1.2, 1], gap="medium")
            with c_left.container(border=True, height="stretch"):
                st.markdown("#### Age vs. minutes played")
                st.caption(
                    "Squad usage profile colored by position; bubble size scales with weekly wage. Shaded band marks peak age (24-29)."
                )
                age_fig, age_alt = build_age_minutes_scatter_figure(filtered_squad)
                if age_fig is not None:
                    st.plotly_chart(
                        age_fig,
                        width="stretch",
                        height=420,
                        theme="streamlit",
                        config={"displaylogo": False, "scrollZoom": False},
                        key=f"mc_age_min_{selected_club_uid}",
                        alt=age_alt,
                    )
                else:
                    st.info("Not enough age and minutes data to plot.")

            with c_right.container(border=True, height="stretch"):
                st.markdown("#### Squad depth by position")
                st.caption("Stacked by contract squad status tier to highlight thin or overcrowded roles.")
                depth_fig, depth_alt = build_position_depth_bar_figure(filtered_squad)
                if depth_fig is not None:
                    st.plotly_chart(
                        depth_fig,
                        width="stretch",
                        height=420,
                        theme="streamlit",
                        config={"displaylogo": False, "scrollZoom": False},
                        key=f"mc_depth_{selected_club_uid}",
                        alt=depth_alt,
                    )
                else:
                    st.info("Not enough position data to plot squad depth.")

            with st.container(border=True):
                st.markdown("#### Season performance leaders")
                perf_mode = (
                    st.segmented_control(
                        "Performance metric",
                        options=["Average rating", "Goals + Assists", "xG + xA", "Minutes played"],
                        default="Average rating",
                        key=f"mc_perf_mode_{selected_club_uid}",
                    )
                    or "Average rating"
                )
                perf_fig, perf_alt = build_squad_performance_bar_figure(filtered_squad, mode=perf_mode, top_n=15)
                if perf_fig is not None:
                    st.plotly_chart(
                        perf_fig,
                        width="stretch",
                        theme="streamlit",
                        config={"displaylogo": False, "scrollZoom": False},
                        key=f"mc_perf_leaders_{selected_club_uid}",
                        alt=perf_alt,
                    )
                else:
                    st.info("No qualifying players available for this performance ranking.")

if tab_contracts.open:
    with tab_contracts:
        if filtered_squad.empty:
            st.info("No squad players match the current filters.")
        else:
            cc1, cc2 = st.columns([1, 1.3], gap="medium")
            with cc1.container(border=True, height="stretch"):
                st.markdown("#### Contracts by expiry year")
                exp_fig, exp_alt = build_contract_expiry_bar_figure(filtered_squad)
                if exp_fig is not None:
                    st.plotly_chart(
                        exp_fig,
                        width="stretch",
                        height=360,
                        theme="streamlit",
                        config={"displaylogo": False, "scrollZoom": False},
                        key=f"mc_expiry_{selected_club_uid}",
                        alt=exp_alt,
                    )
                else:
                    st.info("No contract expiry dates available.")

            with cc2.container(border=True, height="stretch"):
                st.markdown("#### Weekly wage vs. minutes played")
                wage_fig, wage_alt = build_wage_minutes_scatter_figure(filtered_squad)
                if wage_fig is not None:
                    st.plotly_chart(
                        wage_fig,
                        width="stretch",
                        height=360,
                        theme="streamlit",
                        config={"displaylogo": False, "scrollZoom": False},
                        key=f"mc_wage_min_{selected_club_uid}",
                        alt=wage_alt,
                    )
                else:
                    st.info("No weekly wage data available.")

            st.markdown("#### Upcoming contract expiries")
            exp_cols = [
                c
                for c in [
                    "name",
                    "position",
                    "team_group",
                    "age",
                    "minutes",
                    "average_rating",
                    "contract_squad_status",
                    "contract_wage",
                    "contract_end",
                    "transfer_value",
                ]
                if c in filtered_squad.columns
            ]
            exp_df = filtered_squad[exp_cols].sort_values("contract_end", na_position="last").reset_index(drop=True)
            st.dataframe(
                translate_dataframe_columns(exp_df, t),
                hide_index=True,
                alt=f"{club_title} squad contracts ordered by expiry date",
            )

if tab_fin_inj.open:
    with tab_fin_inj:
        with st.container(border=True):
            st.markdown("#### Monthly balance and cashflow")
            fin_fig, fin_alt = build_finance_trend_figure(finances_df)
            if fin_fig is not None:
                st.plotly_chart(
                    fin_fig,
                    width="stretch",
                    height=360,
                    theme="streamlit",
                    config={"displaylogo": False, "scrollZoom": False},
                    key=f"mc_finance_{selected_club_uid}",
                    alt=fin_alt,
                )
                fin_cols = [
                    c
                    for c in [
                        "month",
                        "balance",
                        "transfer_budget_allocated",
                        "transfer_budget_remaining",
                        "wage_budget_weekly",
                        "wage_payroll_weekly",
                        "wage_bill",
                        "total_income",
                        "total_expenditure",
                        "net",
                    ]
                    if c in finances_df.columns
                ]
                st.dataframe(
                    translate_dataframe_columns(finances_df[fin_cols].sort_values("month", ascending=False), t),
                    hide_index=True,
                    alt=f"{club_title} monthly financial summary",
                )
            else:
                st.info("No monthly financial history available for this club.")

        with st.container(border=True):
            st.markdown("#### Club injury timeline & summary")
            if injuries_df.empty:
                st.info("No injury records found for this club.")
            else:
                ic1, ic2 = st.columns([1.2, 1], vertical_alignment="bottom")
                with ic1:
                    inj_scope = (
                        st.segmented_control(
                            "Injury scope",
                            options=["Current squad filter", "All club records"],
                            default="Current squad filter",
                            key=f"mc_inj_scope_{selected_club_uid}",
                        )
                        or "Current squad filter"
                    )
                with ic2:
                    top_players_choice = (
                        st.segmented_control(
                            "Players shown",
                            options=["Top 15", "Top 25", "All"],
                            default="Top 15",
                            key=f"mc_inj_top_{selected_club_uid}",
                        )
                        or "Top 15"
                    )

                scoped_injuries = injuries_df
                if (
                    inj_scope == "Current squad filter"
                    and not filtered_squad.empty
                    and "player_uid" in injuries_df.columns
                ):
                    scoped_injuries = injuries_df[injuries_df["player_uid"].isin(set(filtered_squad["uid"]))]

                max_players = {"Top 15": 15, "Top 25": 25, "All": None}[top_players_choice]
                swim_fig, swim_alt = build_injury_swimlane_figure(scoped_injuries, max_players=max_players)
                if swim_fig is not None:
                    st.plotly_chart(
                        swim_fig,
                        width="stretch",
                        theme="streamlit",
                        config={"displaylogo": False, "scrollZoom": False},
                        key=f"mc_inj_swimlane_{selected_club_uid}",
                        alt=swim_alt,
                    )
                    st.caption(
                        "Circle = Training · Diamond = Match · Color & marker size = severity (Slight -> Major). "
                        "Save injury history spans a rolling ~2-year window."
                    )
                else:
                    st.info("No timestamped injury records match the selected scope.")

                sum_col, log_col = st.columns([1, 1.5], gap="medium")
                with sum_col:
                    st.markdown("##### Counted summary")
                    summary_df = build_injury_summary_table(scoped_injuries)
                    if not summary_df.empty:
                        st.dataframe(
                            translate_dataframe_columns(summary_df, t),
                            hide_index=True,
                            alt=f"{club_title} injury counts grouped by cause and severity",
                        )
                    else:
                        st.info("No summary counts available.")

                with log_col:
                    st.markdown("##### Injury event log")
                    inj_cols = [
                        c
                        for c in ["date", "player_name", "type_name", "cause", "severity"]
                        if c in scoped_injuries.columns and scoped_injuries[c].notna().any()
                    ]
                    inj_table = (
                        scoped_injuries[inj_cols].sort_values("date", ascending=False)
                        if "date" in inj_cols
                        else scoped_injuries[inj_cols]
                    )
                    st.dataframe(
                        translate_dataframe_columns(inj_table, t),
                        hide_index=True,
                        alt=f"{club_title} player injury records",
                    )

if tab_report.open:
    with tab_report:
        st.caption(
            t.get(
                "captions.season_report_caption",
                (
                    "The season report summarizes the abilities and performance statistics of your managed club."
                    " It can also be used as data to pass to AI, etc."
                ),
            )
        )
        report_cols = [
            c
            for c in [
                "uid",
                "name",
                "position",
                "team_group",
                "age",
                "height_cm",
                "contract_squad_status",
                "contract_wage",
                "contract_end",
                "transfer_value",
                "morale",
                "on_loan",
                "starts",
                "substitute_appearances",
                "minutes",
                "goals",
                "assists",
                "expected_goals",
                "expected_assists",
                "average_rating",
            ]
            if c in filtered_squad.columns
        ]
        # Include attribute columns only when the squad is from your managed club
        if len(managed_df) == 1:
            attributes = [col for col in filtered_squad.columns.tolist() if col.startswith("attributes_")]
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
            report_cols.extend(attributes)

        report_df = filtered_squad[report_cols].copy().round(2)
        report_df = report_df.merge(
            season_stats_df,
            how="left",
            left_on="uid",
            right_on="player_uid",
            suffixes=("", "_season"),
            validate="one_to_many",
        )
        report_df = report_df.drop(
            columns=[
                "uid",
                "player_uid",
                "morale",
                "team_slot",
                "club_name",
                "club_short_name",
                "club_uid",
                "starts_season",
                "substitute_appearances_season",
                "minutes_season",
                "average_rating_season",
                "team_id",
                "rated_appearances_season",
                "goals_season",
                "assists_season",
                "expected_goals_season",
                "expected_assists_season",
            ],
            errors="ignore",
        )

        st.dataframe(
            translate_dataframe_columns(report_df, t),
            hide_index=True,
            alt=f"{club_title} season squad report with contract and performance stats",
        )
