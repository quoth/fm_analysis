import plotly.graph_objects as go


# 2. Color mapping function (Blue -> Gray -> Red like Savant)
def get_savant_color(p):
    if p >= 90:
        return "#d62728"  # Deep Red (Elite)
    elif p >= 70:
        return "#ff6b6b"  # Light Red / Coral
    elif p >= 40:
        return "#9e9e9e"  # Neutral Gray (Average)
    elif p >= 20:
        return "#6baed6"  # Light Blue
    else:
        return "#2171b5"  # Deep Blue (Poor)


def savant_bar(percentile):
    # 1. Sample Data (Baseball Savant style metrics)
    metrics = [""]
    percentiles = [percentile][::-1]

    colors = [get_savant_color(p) for p in percentiles]

    fig = go.Figure()

    # 3. Background Track (0 to 100 light gray bar)
    fig.add_trace(
        go.Bar(
            x=[100] * len(metrics),
            y=metrics,
            orientation="h",
            marker=dict(color="#f0f0f0", line=dict(width=0)),
            width=0.25,
            hoverinfo="none",
            showlegend=False,
        )
    )

    # 4. Foreground Colored Bar (0 to percentile)
    fig.add_trace(
        go.Bar(
            x=percentiles,
            y=metrics,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            width=0.25,
            hoverinfo="none",
            showlegend=False,
        )
    )

    # 5. Circular Marker at the end of the bar with the number inside
    fig.add_trace(
        go.Scatter(
            x=percentiles,
            y=metrics,
            mode="markers+text",
            marker=dict(size=26, color=colors, line=dict(color="white", width=2)),
            text=[str(p) for p in percentiles],
            textposition="middle center",
            textfont=dict(color="white", size=11, family="Arial Black"),
            hoverinfo="none",
            showlegend=False,
        )
    )

    # 6. Layout styling to match Savant's clean aesthetic
    fig.update_layout(
        # title=dict(text="<b>MLB Percentile Rankings</b>", x=0.05, font=dict(size=18)),
        barmode="overlay",  # Crucial: allows bars to overlap on the same row
        plot_bgcolor="white",
        paper_bgcolor="white",
        width=300,
        height=36,
        margin=dict(l=0, r=0, t=0, b=0),
        xaxis=dict(range=[-5, 118], showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, tickfont=dict(size=12, color="#222222", family="Arial")),
        # Vertical reference lines at 10th, 50th, and 90th percentiles
        shapes=[
            dict(
                type="line",
                x0=50,
                x1=50,
                y0=-0.5,
                y1=len(metrics) - 0.5,
                line=dict(color="#cccccc", width=1, dash="dash"),
                layer="below",
            ),
            dict(
                type="line",
                x0=10,
                x1=10,
                y0=-0.5,
                y1=len(metrics) - 0.5,
                line=dict(color="#e5e5e5", width=1, dash="dot"),
                layer="below",
            ),
            dict(
                type="line",
                x0=90,
                x1=90,
                y0=-0.5,
                y1=len(metrics) - 0.5,
                line=dict(color="#e5e5e5", width=1, dash="dot"),
                layer="below",
            ),
        ],
    )

    return fig
