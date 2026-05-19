"""
pages/traffic_page.py — Traffic domain page
Uses: metrics_panel, prediction_chart, heatmap
"""
from dash import html, dcc, Output, Input
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pages.db import (
    load, BG, CARD, PURPLE, LAVENDER_DEEP, PINK_DEEP,
    TEXT, MUTED, BORDER, GREEN_DEEP, RED_DEEP, AMBER_DEEP, CARD_STYLE, label_pill
)
from components.metrics_panel  import metric_card, card_wrapper, domain_header
from components.prediction_chart import predict_df, prediction_bar_chart, confidence_histogram, prediction_table, model_not_ready_message
from components.heatmap        import traffic_heatmap, heatmap_card

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=10, b=10),
)


def get_layout():
    return html.Div([
        domain_header( "Traffic Analysis", "Real-time traffic monitoring across all zones"),

        html.Div(id="traffic-kpis", style={
            "display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))",
            "gap": "14px", "marginBottom": "24px",
        }),

        # Charts row
        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                        "marginBottom": "24px"}, children=[
            html.Div([
                html.P("Volume by Zone", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="traffic-zone-bar", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Speed Distribution", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="traffic-speed-hist", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Jam Factor Over Time", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="traffic-jam-line", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Label Distribution", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="traffic-label-pie", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
        ]),

        # Heatmap
        html.Div(id="traffic-heatmap", style={"marginBottom": "24px"}),

        # ML Predictions section
        html.Div(style={"marginBottom": "8px"}, children=[
            html.P(" ML Predictions", style={"fontFamily": "'Quicksand',sans-serif",
                   "fontWeight": "700", "fontSize": "18px", "color": PURPLE, "margin": "0 0 16px"}),
        ]),
        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                        "marginBottom": "24px"}, children=[
            html.Div([
                html.P("Predicted Labels", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="traffic-pred-bar", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
            html.Div([
                html.P("Model Confidence", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="traffic-conf-hist", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
        ]),

        html.Div(style=CARD_STYLE, children=[
            html.P("Latest Events + Predictions", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 14px"}),
            html.Div(id="traffic-pred-table"),
        ]),
    ])


def register_callbacks(app):
    @app.callback(
        Output("traffic-kpis",       "children"),
        Output("traffic-zone-bar",   "figure"),
        Output("traffic-speed-hist", "figure"),
        Output("traffic-jam-line",   "figure"),
        Output("traffic-label-pie",  "figure"),
        Output("traffic-heatmap",    "children"),
        Output("traffic-pred-bar",   "figure"),
        Output("traffic-conf-hist",  "figure"),
        Output("traffic-pred-table", "children"),
        Input("interval-global",     "n_intervals"),
    )
    def update_traffic(n):
        df = load("traffic_data")
        empty_fig = go.Figure()
        empty_fig.update_layout(**PLOTLY_LAYOUT)

        if df.empty:
            msg = html.P("No traffic data yet.", style={"color": MUTED, "fontSize": "13px"})
            return (html.Div(), empty_fig, empty_fig, empty_fig,
                    empty_fig, html.Div(), empty_fig, empty_fig, msg)

        avg_speed = df["avg_speed_kmh"].mean() if "avg_speed_kmh" in df.columns else 0
        avg_jam   = df["jam_factor"].mean()     if "jam_factor"    in df.columns else 0
        cong_rate = (df["label"] == "congestionné").mean() if "label" in df.columns else 0

        kpis = html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))", "gap": "14px"}, children=[
            metric_card("Total Events",    f"{len(df):,}",           sub="records",          accent="purple"),
            metric_card("Avg Speed",       f"{avg_speed:.1f} km/h",  sub="all zones",        accent="green"),
            metric_card("Avg Jam Factor",  f"{avg_jam:.2f}",         sub="0=free 10=blocked",accent="amber" if avg_jam > 5 else "green"),
            metric_card("Congestion Rate", f"{cong_rate:.0%}",       sub="of events",        accent="red"   if cong_rate > 0.5 else "green"),
        ])

        # Zone bar
        if "zone_id" in df.columns and "traffic_volume" in df.columns:
            zone_avg = df.groupby("zone_id")["traffic_volume"].mean().reset_index()
            zone_fig = go.Figure(go.Bar(x=[f"Zone {z}" for z in zone_avg["zone_id"]],
                                        y=zone_avg["traffic_volume"].round(0), marker_color=LAVENDER_DEEP))
        else:
            zone_fig = go.Figure()
        zone_fig.update_layout(**PLOTLY_LAYOUT)

        # Speed histogram
        if "avg_speed_kmh" in df.columns:
            speed_fig = go.Figure(go.Histogram(x=df["avg_speed_kmh"], nbinsx=20,
                                               marker_color=PINK_DEEP, opacity=0.8))
        else:
            speed_fig = go.Figure()
        speed_fig.update_layout(**PLOTLY_LAYOUT)

        # Jam line
        if "timestamp" in df.columns and "jam_factor" in df.columns:
            df_s = df.sort_values("timestamp").tail(200)
            jam_fig = go.Figure(go.Scatter(x=df_s["timestamp"].astype(str), y=df_s["jam_factor"],
                                           mode="lines", line=dict(color=LAVENDER_DEEP, width=2),
                                           fill="tozeroy", fillcolor="rgba(155,127,212,0.12)"))
        else:
            jam_fig = go.Figure()
        jam_fig.update_layout(**PLOTLY_LAYOUT, xaxis=dict(showticklabels=False))

        # Label pie
        if "label" in df.columns:
            vc = df["label"].value_counts()
            pie_fig = go.Figure(go.Pie(labels=vc.index.tolist(), values=vc.values.tolist(),
                                       marker_colors=[RED_DEEP, GREEN_DEEP], hole=0.5))
        else:
            pie_fig = go.Figure()
        pie_fig.update_layout(**PLOTLY_LAYOUT)

        # Heatmap
        hmap = heatmap_card("🗺 Traffic Volume Heatmap (Zone × Hour)", traffic_heatmap(df))

        # ML Predictions
        df_pred = predict_df("traffic", df.tail(500))
        if "prediction" in df_pred.columns:
            pred_bar  = prediction_bar_chart(df_pred)
            conf_hist = confidence_histogram(df_pred)
            pred_bar.update_layout(**PLOTLY_LAYOUT)
            conf_hist.update_layout(**PLOTLY_LAYOUT)
            pred_tbl = prediction_table(df_pred, "zone_id", ["avg_speed_kmh", "jam_factor", "label"])
        else:
            pred_bar  = empty_fig
            conf_hist = empty_fig
            pred_tbl  = model_not_ready_message("traffic")

        return kpis, zone_fig, speed_fig, jam_fig, pie_fig, hmap, pred_bar, conf_hist, pred_tbl