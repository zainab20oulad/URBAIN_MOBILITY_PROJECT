"""
pages/bike_page.py — Bike stations domain page
Uses: metrics_panel, prediction_chart
"""
from dash import html, dcc, Output, Input
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pages.db import (
    load, BG, CARD, PURPLE, LAVENDER_DEEP, PINK_DEEP,
    TEXT, MUTED, BORDER, GREEN_DEEP, AMBER_DEEP, CARD_STYLE, label_pill
)
from components.metrics_panel    import metric_card, domain_header
from components.prediction_chart import predict_df, prediction_bar_chart, confidence_histogram, prediction_table, model_not_ready_message

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=10, b=10),
)


def get_layout():
    return html.Div([
        domain_header( "Bike Station Analysis", "Real-time availability across all stations"),

        html.Div(id="bike-kpis", style={
            "display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))",
            "gap": "14px", "marginBottom": "24px",
        }),

        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                        "marginBottom": "24px"}, children=[
            html.Div([
                html.P("Available Bikes by Zone", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="bike-zone-bar", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Label Distribution", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="bike-label-pie", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Inflow vs Outflow Over Time", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="bike-flow-line", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Availability Ratio Distribution", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="bike-ratio-hist", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
        ]),

        # ML Predictions
        html.P(" ML Predictions", style={"fontFamily": "'Quicksand',sans-serif",
               "fontWeight": "700", "fontSize": "18px", "color": PURPLE, "margin": "0 0 16px"}),
        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                        "marginBottom": "24px"}, children=[
            html.Div([
                html.P("Predicted Labels", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="bike-pred-bar", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
            html.Div([
                html.P("Model Confidence", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="bike-conf-hist", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
        ]),

        html.Div(style=CARD_STYLE, children=[
            html.P("Latest Events + Predictions", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 14px"}),
            html.Div(id="bike-pred-table"),
        ]),
    ])


def register_callbacks(app):
    @app.callback(
        Output("bike-kpis",       "children"),
        Output("bike-zone-bar",   "figure"),
        Output("bike-label-pie",  "figure"),
        Output("bike-flow-line",  "figure"),
        Output("bike-ratio-hist", "figure"),
        Output("bike-pred-bar",   "figure"),
        Output("bike-conf-hist",  "figure"),
        Output("bike-pred-table", "children"),
        Input("interval-global",  "n_intervals"),
    )
    def update_bikes(n):
        df = load("bike_data")
        empty_fig = go.Figure()
        empty_fig.update_layout(**PLOTLY_LAYOUT)

        if df.empty:
            return (html.Div(), empty_fig, empty_fig, empty_fig,
                    empty_fig, empty_fig, empty_fig,
                    html.P("No bike data.", style={"color": MUTED}))

        avg_bikes  = df["available_bikes"].mean()    if "available_bikes"   in df.columns else 0
        avg_ratio  = df["availability_ratio"].mean() if "availability_ratio" in df.columns else 0
        sat_rate   = (df["label"] == "saturée").mean() if "label"           in df.columns else 0

        kpis = html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))", "gap": "14px"}, children=[
            metric_card("Total Events",     f"{len(df):,}",       sub="records",           accent="purple"),
            metric_card("Avg Available",    f"{avg_bikes:.1f}",   sub="bikes per station", accent="green"),
            metric_card("Avg Availability", f"{avg_ratio:.0%}",   sub="ratio",             accent="green" if avg_ratio > 0.3 else "amber"),
            metric_card("Saturation Rate",  f"{sat_rate:.0%}",    sub="of stations",       accent="amber" if sat_rate > 0.5 else "green"),
        ])

        # Zone bar
        if "station_zone" in df.columns and "available_bikes" in df.columns:
            zone_avg = df.groupby("station_zone")["available_bikes"].mean().reset_index()
            zone_fig = go.Figure(go.Bar(x=[f"Zone {z}" for z in zone_avg["station_zone"]],
                                        y=zone_avg["available_bikes"].round(1), marker_color=PINK_DEEP))
        else:
            zone_fig = go.Figure()
        zone_fig.update_layout(**PLOTLY_LAYOUT)

        # Label pie
        if "label" in df.columns:
            vc = df["label"].value_counts()
            pie_fig = go.Figure(go.Pie(labels=vc.index.tolist(), values=vc.values.tolist(),
                                       marker_colors=[AMBER_DEEP, GREEN_DEEP], hole=0.5))
        else:
            pie_fig = go.Figure()
        pie_fig.update_layout(**PLOTLY_LAYOUT)

        # Inflow/outflow line
        if "timestamp" in df.columns and "inflow_per_hour" in df.columns:
            df_s = df.sort_values("timestamp").tail(200)
            flow_fig = go.Figure([
                go.Scatter(x=df_s["timestamp"].astype(str), y=df_s["inflow_per_hour"],
                           mode="lines", name="Inflow", line=dict(color=GREEN_DEEP, width=2)),
                go.Scatter(x=df_s["timestamp"].astype(str), y=df_s["outflow_per_hour"],
                           mode="lines", name="Outflow", line=dict(color=PINK_DEEP, width=2)),
            ])
        else:
            flow_fig = go.Figure()
        flow_fig.update_layout(**PLOTLY_LAYOUT, xaxis=dict(showticklabels=False),
                               legend=dict(orientation="h", y=-0.15))

        # Ratio histogram
        if "availability_ratio" in df.columns:
            ratio_fig = go.Figure(go.Histogram(x=df["availability_ratio"], nbinsx=20,
                                               marker_color=LAVENDER_DEEP, opacity=0.8))
        else:
            ratio_fig = go.Figure()
        ratio_fig.update_layout(**PLOTLY_LAYOUT)

        # ML Predictions
        df_pred = predict_df("bikes", df.tail(500))
        if "prediction" in df_pred.columns:
            pred_bar  = prediction_bar_chart(df_pred)
            conf_hist = confidence_histogram(df_pred)
            pred_bar.update_layout(**PLOTLY_LAYOUT)
            conf_hist.update_layout(**PLOTLY_LAYOUT)
            pred_tbl = prediction_table(df_pred, "station_id", ["available_bikes", "availability_ratio", "label"])
        else:
            pred_bar  = empty_fig
            conf_hist = empty_fig
            pred_tbl  = model_not_ready_message("bikes")

        return kpis, zone_fig, pie_fig, flow_fig, ratio_fig, pred_bar, conf_hist, pred_tbl