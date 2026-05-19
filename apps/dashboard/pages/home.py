"""
pages/home.py — Overview page
Uses: alerts_panel, live_feed, weather_widget, metrics_panel
"""
from dash import html, dcc, Output, Input
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pages.db import (
    load, BG, CARD, PURPLE, LAVENDER_DEEP, PINK_DEEP,
    TEXT, MUTED, BORDER, GREEN_DEEP, RED_DEEP, AMBER_DEEP, CARD_STYLE
)
from components.alerts_panel  import build_alerts
from components.live_feed     import build_live_feed
from components.weather_widget import build_weather_widget
from components.metrics_panel import metric_card, metrics_grid

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=10, b=10),
    legend=dict(orientation="h", y=-0.15),
)


def get_layout():
    return html.Div([
        # ── KPI row ───────────────────────────────────────────────────────────
        html.Div(id="home-kpis", style={
            "display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))",
            "gap": "14px", "marginBottom": "24px",
        }),

        # ── Charts row ────────────────────────────────────────────────────────
        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                        "marginBottom": "24px"}, children=[
            html.Div([
                html.P(" Traffic Labels", style={"fontFamily": "'Quicksand',sans-serif",
                       "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="home-traffic-pie", config={"displayModeBar": False}, style={"height": "240px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P(" Bike Station Status", style={"fontFamily": "'Quicksand',sans-serif",
                       "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="home-bike-pie", config={"displayModeBar": False}, style={"height": "240px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Parking Occupancy Over Time", style={"fontFamily": "'Quicksand',sans-serif",
                       "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="home-parking-line", config={"displayModeBar": False}, style={"height": "240px"}),
            ], style=CARD_STYLE),

            # Weather widget placeholder
            html.Div(id="home-weather-widget", style=CARD_STYLE),
        ]),

        # ── Alerts + Live feed row ─────────────────────────────────────────────
        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px"}, children=[
            html.Div(id="home-alerts",    style=CARD_STYLE),
            html.Div(id="home-live-feed", style=CARD_STYLE),
        ]),
    ])


def register_callbacks(app):
    @app.callback(
        Output("home-kpis",           "children"),
        Output("home-traffic-pie",    "figure"),
        Output("home-bike-pie",       "figure"),
        Output("home-parking-line",   "figure"),
        Output("home-weather-widget", "children"),
        Output("home-alerts",         "children"),
        Output("home-live-feed",      "children"),
        Input("interval-global",      "n_intervals"),
    )
    def update_home(n):
        traffic_df = load("traffic_data")
        bike_df    = load("bike_data")
        parking_df = load("parking_data")
        weather_df = load("weather_data")

        # ── KPIs ──────────────────────────────────────────────────────────────
        cong_rate = (traffic_df["label"] == "congestionné").mean() if not traffic_df.empty and "label" in traffic_df.columns else 0
        sat_rate  = (bike_df["label"]    == "saturée").mean()      if not bike_df.empty    and "label" in bike_df.columns    else 0
        avg_occ   = parking_df["occupancy_rate"].mean()            if not parking_df.empty and "occupancy_rate" in parking_df.columns else 0
        avg_speed = traffic_df["avg_speed_kmh"].mean()             if not traffic_df.empty and "avg_speed_kmh" in traffic_df.columns else 0

        kpis = html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))", "gap": "14px"}, children=[
            metric_card("Congestion Rate",   f"{cong_rate:.0%}", sub="traffic zones",    accent="red"    if cong_rate > 0.5 else "green"),
            metric_card("Bike Saturation",   f"{sat_rate:.0%}",  sub="stations",         accent="amber"  if sat_rate  > 0.5 else "green"),
            metric_card("Parking Occupancy", f"{avg_occ:.0%}",   sub="avg across zones", accent="amber"  if avg_occ   > 0.7 else "green"),
            metric_card("Avg Traffic Speed", f"{avg_speed:.0f} km/h", sub="all zones",   accent="purple"),
        ])

        # ── Traffic pie ───────────────────────────────────────────────────────
        if not traffic_df.empty and "label" in traffic_df.columns:
            vc = traffic_df["label"].value_counts()
            traffic_fig = go.Figure(go.Pie(
                labels=vc.index.tolist(), values=vc.values.tolist(),
                marker_colors=[RED_DEEP, GREEN_DEEP], hole=0.5,
            ))
        else:
            traffic_fig = go.Figure()
        traffic_fig.update_layout(**PLOTLY_LAYOUT)

        # ── Bike pie ──────────────────────────────────────────────────────────
        if not bike_df.empty and "label" in bike_df.columns:
            vc = bike_df["label"].value_counts()
            bike_fig = go.Figure(go.Pie(
                labels=vc.index.tolist(), values=vc.values.tolist(),
                marker_colors=[AMBER_DEEP, GREEN_DEEP], hole=0.5,
            ))
        else:
            bike_fig = go.Figure()
        bike_fig.update_layout(**PLOTLY_LAYOUT)

        # ── Parking line ──────────────────────────────────────────────────────
        if not parking_df.empty and "timestamp" in parking_df.columns and "occupancy_rate" in parking_df.columns:
            df_s = parking_df.sort_values("timestamp").tail(100)
            parking_fig = go.Figure(go.Scatter(
                x=df_s["timestamp"].astype(str),
                y=(df_s["occupancy_rate"] * 100).round(1),
                mode="lines", fill="tozeroy",
                line=dict(color=LAVENDER_DEEP, width=2),
                fillcolor="rgba(155,127,212,0.15)",
            ))
        else:
            parking_fig = go.Figure()
        parking_fig.update_layout(**PLOTLY_LAYOUT, xaxis=dict(showticklabels=False))

        # ── Components ────────────────────────────────────────────────────────
        weather  = build_weather_widget(weather_df)
        alerts   = build_alerts(traffic_df, bike_df, parking_df, weather_df)
        livefeed = build_live_feed(traffic_df, bike_df, parking_df)

        return kpis, traffic_fig, bike_fig, parking_fig, weather, alerts, livefeed