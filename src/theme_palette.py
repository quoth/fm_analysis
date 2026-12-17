"""Shared light data-analysis color palette matching `.streamlit/config.toml`."""

# Surfaces & neutral analytical chrome
WHITE = "#FFFFFF"
TEXT_PRIMARY = "#0F172A"
TEXT_MUTED = "#475569"
GRID_LINE = "#E2E8F0"
BORDER_SUBTLE = "#CBD5E1"
REF_LINE = "#94A3B8"
TRACK_BG = "#E2E8F0"

# Core analytical accents (mirroring .streamlit/config.toml)
PRIMARY = "#1D4ED8"
TEAL = "#0F766E"
CRIMSON = "#DC2626"
AMBER = "#D97706"
VIOLET = "#6D28D9"
SKY = "#0284C7"
ROSE = "#BE185D"
SLATE = "#64748B"

# Club scatter & trend accents
CLUB_DEFAULT = PRIMARY
CLUB_MUTED = "#94A3B8"
CLUB_HIGHLIGHT = CRIMSON
XG_FOR_COLOR = PRIMARY
XG_AGAINST_COLOR = CRIMSON

# Savant-style diverging percentile pieces (all pass WCAG AA with white #FFFFFF labels)
SAVANT_PIECES: list[dict[str, object]] = [
    {"min": 90, "color": "#B91C1C"},
    {"min": 70, "max": 89.99, "color": "#DC2626"},
    {"min": 40, "max": 69.99, "color": "#64748B"},
    {"min": 20, "max": 39.99, "color": "#2563EB"},
    {"max": 19.99, "color": "#1E3A8A"},
]

# Player radar pizza chart tonal cobalt-to-slate ramp on light canvas
RADAR_CATEGORY_STYLES: dict[str, dict[str, str]] = {
    "Goal Scoring": {"color": "#1E40AF", "label_color": WHITE},
    "Shot Stopping": {"color": "#1E40AF", "label_color": WHITE},
    "Creation": {"color": "#2563EB", "label_color": WHITE},
    "Passing": {"color": "#60A5FA", "label_color": TEXT_PRIMARY},
    "Distribution": {"color": "#60A5FA", "label_color": TEXT_PRIMARY},
    "Ball Carrying": {"color": "#93C5FD", "label_color": TEXT_PRIMARY},
    "Sweeping & Composure": {"color": "#93C5FD", "label_color": TEXT_PRIMARY},
    "Aerial & OOP": {"color": "#CBD5E1", "label_color": TEXT_PRIMARY},
}

# Player style scatter position bucket palette (high contrast on light #F8FAFC / #FFFFFF)
POSITION_COLORS: dict[str, str] = {
    "GK": "#881337",
    "DF": "#BE185D",
    "SB": "#D97706",
    "DM": "#4D7C0F",
    "CM": "#0F766E",
    "WG": "#0284C7",
    "AM": "#6D28D9",
    "FW": "#1E3A8A",
}

# Top performers horizontal bar colors
LEADER_DEFAULT = PRIMARY
LEADER_HIGHLIGHT = CRIMSON
