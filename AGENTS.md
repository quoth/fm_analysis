# Project Guidelines

## Chart & Graph Library Preference

When choosing a library for creating graphs and charts in this project, follow this order of preference (overriding general Streamlit skill defaults):

1. **Plotly** (`st.plotly_chart` with `plotly.graph_objects` or `plotly.express`) — preferred default for new plots and charts.
2. **Apache ECharts** (`st.echarts_chart`) — fallback / secondary choice when Plotly is not the best fit or when extending an existing ECharts chart.

## In-Game Data Visibility (No Hidden FM Spoilers)

To preserve the Football Manager gaming experience, only display, plot, rank, or export abilities and attributes that are explicitly shown as numerical figures in-game.

- **Never use or expose hidden overall ability ratings** (vaguely understood only via squad comparison in-game):
  - `ability_current` (CA)
  - `ability_potential` (PA)
  - `ability_potential_range_code` and any derived metrics such as `PA - CA` headroom
- **Never use or expose hidden attributes** (hidden everywhere in-game, including on managed teams):
  - `attributes_dirtiness` (`dirtiness`)
  - `attributes_important_matches` (`important_matches`)
  - `attributes_versatility` (`versatility`)
  - `attributes_injury_proneness` (`injury_proneness`)
  - `attributes_consistency` (`consistency`)
- **Strip these fields early** when building DataFrames so they do not leak into charts, KPIs, tooltips, leaderboards, or raw-data expanders/exports.
- **Allowed numerical figures:** Standard in-game visible attributes (Technical, Mental, Physical, Goalkeeping, and Set Pieces—e.g., `technique`, `anticipation`) on managed teams, plus all visible match/season statistics, contracts, wages, finances, and injury records.
