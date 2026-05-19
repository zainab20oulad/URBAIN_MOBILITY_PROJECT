"""
pages/parking_page.py — Parking domain page
Uses: metrics_panel, prediction_chart, heatmap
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
from components.heatmap          import parking_heatmap, heatmap_card

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=10, b=10),
)


def get_layout():
    return html.Div([
        domain_header( "Parking Analysis", "Real-time occupancy monitoring"),

        html.Div(id="parking-kpis", style={
            "display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))",
            "gap": "14px", "marginBottom": "24px",
        }),

        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                        "marginBottom": "24px"}, children=[
            html.Div([
                html.P("Occupancy by Zone Type", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="parking-zone-bar", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Label Distribution", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="parking-label-pie", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Occupancy Rate Over Time", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="parking-occ-line", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Capacity vs Occupied Spaces", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="parking-scatter", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
        ]),

        # Heatmap
        html.Div(id="parking-heatmap", style={"marginBottom": "24px"}),

        # ML Predictions
        html.P(" ML Predictions", style={"fontFamily": "'Quicksand',sans-serif",
               "fontWeight": "700", "fontSize": "18px", "color": PURPLE, "margin": "0 0 16px"}),
        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                        "marginBottom": "24px"}, children=[
            html.Div([
                html.P("Predicted Labels", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="parking-pred-bar", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
            html.Div([
                html.P("Model Confidence", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="parking-conf-hist", config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
        ]),

        html.Div(style=CARD_STYLE, children=[
            html.P("Latest Events + Predictions", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 14px"}),
            html.Div(id="parking-pred-table"),
        ]),
    ])


def register_callbacks(app):
    @app.callback(
        Output("parking-kpis",       "children"),
        Output("parking-zone-bar",   "figure"),
        Output("parking-label-pie",  "figure"),
        Output("parking-occ-line",   "figure"),
        Output("parking-scatter",    "figure"),
        Output("parking-heatmap",    "children"),
        Output("parking-pred-bar",   "figure"),
        Output("parking-conf-hist",  "figure"),
        Output("parking-pred-table", "children"),
        Input("interval-global",     "n_intervals"),
    )
    def update_parking(n):
        df = load("parking_data")
        empty_fig = go.Figure()
        empty_fig.update_layout(**PLOTLY_LAYOUT)

        if df.empty:
            return (html.Div(), empty_fig, empty_fig, empty_fig, empty_fig,
                    html.Div(), empty_fig, empty_fig,
                    html.P("No parking data.", style={"color": MUTED}))

        avg_occ  = df["occupancy_rate"].mean()       if "occupancy_rate" in df.columns else 0
        avg_cap  = df["capacity"].mean()             if "capacity"       in df.columns else 0
        sat_rate = (df["label"] == "saturé").mean()  if "label"          in df.columns else 0

        kpis = html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))", "gap": "14px"}, children=[
            metric_card("Total Events",    f"{len(df):,}",      sub="records",          accent="purple"),
            metric_card("Avg Occupancy",   f"{avg_occ:.0%}",    sub="across zones",     accent="red" if avg_occ > 0.8 else "amber" if avg_occ > 0.6 else "green"),
            metric_card("Avg Capacity",    f"{avg_cap:.0f}",    sub="spaces per zone",  accent="purple"),
            metric_card("Saturation Rate", f"{sat_rate:.0%}",   sub="of events",        accent="amber" if sat_rate > 0.5 else "green"),
        ])

        # Zone type bar
        if "zone_type" in df.columns and "occupancy_rate" in df.columns:
            zone_avg = df.groupby("zone_type")["occupancy_rate"].mean().reset_index()
            zone_fig = go.Figure(go.Bar(x=zone_avg["zone_type"],
                                        y=(zone_avg["occupancy_rate"] * 100).round(1),
                                        marker_color=LAVENDER_DEEP))
            zone_fig.update_layout(yaxis_title="Avg Occupancy %")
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

        # Occupancy line
        if "timestamp" in df.columns and "occupancy_rate" in df.columns:
            df_s = df.sort_values("timestamp").tail(200)
            line_fig = go.Figure(go.Scatter(x=df_s["timestamp"].astype(str),
                                            y=(df_s["occupancy_rate"] * 100).round(1),
                                            mode="lines", line=dict(color=PINK_DEEP, width=2),
                                            fill="tozeroy", fillcolor="rgba(201,111,163,0.12)"))
            line_fig.update_layout(yaxis_title="Occupancy %")
        else:
            line_fig = go.Figure()
        line_fig.update_layout(**PLOTLY_LAYOUT, xaxis=dict(showticklabels=False))

        # Scatter
        if "capacity" in df.columns and "occupied_spaces" in df.columns:
            scat_fig = go.Figure(go.Scatter(x=df["capacity"], y=df["occupied_spaces"],
                                            mode="markers", marker=dict(color=LAVENDER_DEEP, size=5, opacity=0.6)))
            scat_fig.update_layout(xaxis_title="Capacity", yaxis_title="Occupied")
        else:
            scat_fig = go.Figure()
        scat_fig.update_layout(**PLOTLY_LAYOUT)

        # Heatmap
        hmap = heatmap_card("🗺 Parking Occupancy Heatmap (Zone Type × Hour)", parking_heatmap(df))

        # ML Predictions
        df_pred = predict_df("parking", df.tail(500))
        if "prediction" in df_pred.columns:
            pred_bar  = prediction_bar_chart(df_pred)
            conf_hist = confidence_histogram(df_pred)
            pred_bar.update_layout(**PLOTLY_LAYOUT)
            conf_hist.update_layout(**PLOTLY_LAYOUT)
            pred_tbl = prediction_table(df_pred, "zone_id", ["zone_type", "occupancy_rate", "label"])
        else:
            pred_bar  = empty_fig
            conf_hist = empty_fig
            pred_tbl  = model_not_ready_message("parking")

        return kpis, zone_fig, pie_fig, line_fig, scat_fig, hmap, pred_bar, conf_hist, pred_tbl