"""
components/heatmap.py — Zone activity heatmap
"""
from dash import html, dcc
import plotly.graph_objects as go
import pandas as pd


PURPLE      = "#7c4dab"
LAVENDER    = "#e8e0f7"
LAVENDER_DEEP = "#9b7fd4"
TEXT        = "#3d2a52"
MUTED       = "#9b87b0"
BORDER      = "#ede0f5"
CARD        = "#ffffff"
BG          = "#fdf6fb"

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=30, b=10),
)


def traffic_heatmap(traffic_df: pd.DataFrame) -> go.Figure:
    """
    Heatmap of traffic volume by zone_id vs hour of day.
    """
    if traffic_df.empty or "timestamp" not in traffic_df.columns:
        fig = go.Figure()
        fig.update_layout(**PLOTLY_LAYOUT, title="No traffic data")
        return fig

    df = traffic_df.copy()
    df["hour"] = pd.to_datetime(df["timestamp"], errors="coerce").dt.hour
    df["zone_id"] = df["zone_id"].astype(str)

    if "traffic_volume" not in df.columns or df["hour"].isna().all():
        fig = go.Figure()
        fig.update_layout(**PLOTLY_LAYOUT)
        return fig

    pivot = df.pivot_table(
        index="zone_id", columns="hour",
        values="traffic_volume", aggfunc="mean"
    ).fillna(0)

    fig = go.Figure(go.Heatmap(
        z=pivot.values.tolist(),
        x=[f"{h}h" for h in pivot.columns],
        y=[f"Zone {z}" for z in pivot.index],
        colorscale=[
            [0.0, "#f0e6fa"],
            [0.5, LAVENDER_DEEP],
            [1.0, PURPLE],
        ],
        showscale=True,
    ))
    fig.update_layout(
        **PLOTLY_LAYOUT,
        title="Traffic Volume · Zone × Hour",
        xaxis_title="Hour of day",
        yaxis_title="Zone",
    )
    return fig


def parking_heatmap(parking_df: pd.DataFrame) -> go.Figure:
    """
    Heatmap of parking occupancy_rate by zone_type vs hour of day.
    """
    if parking_df.empty or "timestamp" not in parking_df.columns:
        fig = go.Figure()
        fig.update_layout(**PLOTLY_LAYOUT, title="No parking data")
        return fig

    df = parking_df.copy()
    df["hour"] = pd.to_datetime(df["timestamp"], errors="coerce").dt.hour

    if "occupancy_rate" not in df.columns or "zone_type" not in df.columns:
        fig = go.Figure()
        fig.update_layout(**PLOTLY_LAYOUT)
        return fig

    pivot = df.pivot_table(
        index="zone_type", columns="hour",
        values="occupancy_rate", aggfunc="mean"
    ).fillna(0)

    fig = go.Figure(go.Heatmap(
        z=(pivot.values * 100).tolist(),
        x=[f"{h}h" for h in pivot.columns],
        y=pivot.index.tolist(),
        colorscale=[
            [0.0, "#b5e8d5"],
            [0.5, "#fce8c8"],
            [1.0, "#d44a4a"],
        ],
        showscale=True,
        colorbar=dict(title="Occupancy %"),
    ))
    fig.update_layout(
        **PLOTLY_LAYOUT,
        title="Parking Occupancy % · Zone Type × Hour",
        xaxis_title="Hour of day",
        yaxis_title="Zone Type",
    )
    return fig


def heatmap_card(title: str, fig: go.Figure) -> html.Div:
    """Wrap a heatmap figure in a styled card."""
    return html.Div(
        style={
            "background": CARD, "border": f"1px solid {BORDER}",
            "borderRadius": "16px", "padding": "20px", "marginBottom": "16px",
        },
        children=[
            html.P(title, style={
                "fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                "fontSize": "15px", "color": TEXT, "margin": "0 0 12px",
            }),
            dcc.Graph(figure=fig, config={"displayModeBar": False}, style={"height": "320px"}),
        ],
    )