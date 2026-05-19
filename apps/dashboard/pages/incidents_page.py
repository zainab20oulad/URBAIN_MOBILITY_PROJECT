"""
pages/incidents_page.py — NLP Incidents page
Reads from MongoDB incidents_data collection
"""
from dash import html, dcc, Output, Input
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from pages.db import (
    load, BG, CARD, PURPLE, LAVENDER, LAVENDER_DEEP, PINK_DEEP,
    TEXT, MUTED, BORDER, GREEN_DEEP, AMBER_DEEP, RED_DEEP,
    GREEN, AMBER, RED, CARD_STYLE
)
from components.metrics_panel import metric_card, domain_header

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=10, b=10),
)

SEVERITY_COLORS = {
    "minor":    (GREEN,  GREEN_DEEP),
    "moderate": (AMBER,  AMBER_DEEP),
    "severe":   (RED,    RED_DEEP),
}


def _severity_pill(severity: str) -> html.Span:
    bg, fg = SEVERITY_COLORS.get(str(severity).lower(), (LAVENDER, PURPLE))
    return html.Span(str(severity), style={
        "background": bg, "color": fg,
        "fontSize": "11px", "fontWeight": "700",
        "padding": "3px 10px", "borderRadius": "12px",
        "display": "inline-block",
    })


def get_layout():
    return html.Div([
        domain_header( "Incidents NLP Analysis",
                      "Real-time incident severity classification via NLP pipeline"),

        html.Div(id="incidents-kpis", style={
            "display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))",
            "gap": "14px", "marginBottom": "24px",
        }),

        html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                        "marginBottom": "24px"}, children=[

            html.Div([
                html.P("NLP Severity Distribution", style={
                    "fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                    "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="incidents-severity-pie",
                          config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Incidents by Type", style={
                    "fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                    "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="incidents-type-bar",
                          config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("NLP vs Original Severity Agreement", style={
                    "fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                    "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="incidents-agreement-bar",
                          config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),

            html.Div([
                html.P("Incidents Over Time", style={
                    "fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                    "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
                dcc.Graph(id="incidents-timeline",
                          config={"displayModeBar": False}, style={"height": "260px"}),
            ], style=CARD_STYLE),
        ]),

        # NLP model info card
        html.Div(style={**CARD_STYLE, "marginBottom": "24px",
                        "background": LAVENDER, "border": f"1px solid #c9b8ef"}, children=[
            html.P(" NLP Model Info", style={
                "fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                "fontSize": "15px", "color": PURPLE, "margin": "0 0 12px"}),
            html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(3,1fr)", "gap": "12px"},
                     children=[
                html.Div([
                    html.P("Model", style={"fontSize": "11px", "color": MUTED,
                                           "fontWeight": "700", "margin": "0 0 4px"}),
                    html.P("TF-IDF + Logistic Regression",
                           style={"fontSize": "13px", "fontWeight": "700", "color": TEXT, "margin": "0"}),
                ]),
                html.Div([
                    html.P("Classes", style={"fontSize": "11px", "color": MUTED,
                                              "fontWeight": "700", "margin": "0 0 4px"}),
                    html.P("minor · moderate · severe",
                           style={"fontSize": "13px", "fontWeight": "700", "color": TEXT, "margin": "0"}),
                ]),
                html.Div([
                    html.P("Input", style={"fontSize": "11px", "color": MUTED,
                                           "fontWeight": "700", "margin": "0 0 4px"}),
                    html.P("Natural language description",
                           style={"fontSize": "13px", "fontWeight": "700", "color": TEXT, "margin": "0"}),
                ]),
            ]),
        ]),

        # Latest incidents table
        html.Div(style=CARD_STYLE, children=[
            html.P("Latest Incidents + NLP Classification", style={
                "fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                "fontSize": "15px", "color": TEXT, "margin": "0 0 14px"}),
            html.Div(id="incidents-table"),
        ]),
    ])


def register_callbacks(app):
    @app.callback(
        Output("incidents-kpis",          "children"),
        Output("incidents-severity-pie",  "figure"),
        Output("incidents-type-bar",      "figure"),
        Output("incidents-agreement-bar", "figure"),
        Output("incidents-timeline",      "figure"),
        Output("incidents-table",         "children"),
        Input("interval-global",          "n_intervals"),
    )
    def update_incidents(n):
        df = load("incidents_data", limit=2000)
        empty_fig = go.Figure()
        empty_fig.update_layout(**PLOTLY_LAYOUT)

        if df.empty:
            msg = html.Div(style={
                "background": AMBER, "borderLeft": f"4px solid {AMBER_DEEP}",
                "borderRadius": "10px", "padding": "14px 16px",
            }, children=[
                html.P(" No incidents yet",
                       style={"fontWeight": "700", "fontSize": "13px",
                              "color": AMBER_DEEP, "margin": "0 0 4px"}),
                html.P("Run: py -3.10 -m apps.nlp.incident_pipeline",
                       style={"fontSize": "12px", "color": AMBER_DEEP,
                              "margin": "0", "fontFamily": "monospace"}),
            ])
            return (html.Div(), empty_fig, empty_fig,
                    empty_fig, empty_fig, msg)

        total      = len(df)
        severe_cnt = (df["nlp_severity"] == "severe").sum()   if "nlp_severity" in df.columns else 0
        mod_cnt    = (df["nlp_severity"] == "moderate").sum() if "nlp_severity" in df.columns else 0

        # Agreement rate between original severity and NLP
        agreement = 0
        if "severity" in df.columns and "nlp_severity" in df.columns:
            agreement = (df["severity"] == df["nlp_severity"]).mean()

        kpis = html.Div(style={"display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))", "gap": "14px"},
                        children=[
            metric_card("Total Incidents",  f"{total:,}",          sub="processed",       accent="purple"),
            metric_card("Severe",           f"{severe_cnt:,}",     sub="NLP classified",  accent="red"),
            metric_card("Moderate",         f"{mod_cnt:,}",        sub="NLP classified",  accent="amber"),
            metric_card("NLP Agreement",    f"{agreement:.0%}",    sub="vs original label",accent="green" if agreement > 0.8 else "amber"),
        ])

        # Severity pie
        if "nlp_severity" in df.columns:
            vc = df["nlp_severity"].value_counts()
            color_list = [SEVERITY_COLORS.get(l, (LAVENDER, PURPLE))[1] for l in vc.index]
            pie_fig = go.Figure(go.Pie(
                labels=vc.index.tolist(), values=vc.values.tolist(),
                marker_colors=color_list, hole=0.5,
            ))
        else:
            pie_fig = go.Figure()
        pie_fig.update_layout(**PLOTLY_LAYOUT)

        # Type bar
        if "incident_type" in df.columns:
            vc2 = df["incident_type"].value_counts()
            type_fig = go.Figure(go.Bar(
                x=vc2.index.tolist(), y=vc2.values.tolist(),
                marker_color=LAVENDER_DEEP,
                text=vc2.values.tolist(), textposition="outside",
            ))
        else:
            type_fig = go.Figure()
        type_fig.update_layout(**PLOTLY_LAYOUT)

        # Agreement bar — NLP vs original per severity class
        if "severity" in df.columns and "nlp_severity" in df.columns:
            agree_data = []
            for sev in ["minor", "moderate", "severe"]:
                subset = df[df["severity"] == sev]
                if len(subset) > 0:
                    pct = (subset["nlp_severity"] == sev).mean() * 100
                    agree_data.append((sev, round(pct, 1)))
            if agree_data:
                labels, vals = zip(*agree_data)
                colors = [SEVERITY_COLORS[l][1] for l in labels]
                agree_fig = go.Figure(go.Bar(
                    x=list(labels), y=list(vals),
                    marker_color=colors,
                    text=[f"{v}%" for v in vals], textposition="outside",
                ))
                agree_fig.update_layout(yaxis=dict(range=[0, 115], title="Agreement %"))
            else:
                agree_fig = go.Figure()
        else:
            agree_fig = go.Figure()
        agree_fig.update_layout(**PLOTLY_LAYOUT)

        # Timeline
        if "processed_at" in df.columns:
            df_t = df.copy()
            df_t["processed_at"] = df_t["processed_at"].astype(str)
            df_t = df_t.sort_values("processed_at").tail(200)
            timeline_fig = go.Figure(go.Scatter(
                x=df_t["processed_at"],
                y=list(range(len(df_t))),
                mode="lines",
                line=dict(color=LAVENDER_DEEP, width=2),
                fill="tozeroy", fillcolor="rgba(155,127,212,0.12)",
            ))
        else:
            timeline_fig = go.Figure()
        timeline_fig.update_layout(**PLOTLY_LAYOUT,
                                   xaxis=dict(showticklabels=False),
                                   yaxis_title="Cumulative incidents")

        # Table
        cols = [c for c in ["processed_at", "incident_type", "zone_id",
                             "severity", "nlp_severity", "description"]
                if c in df.columns]
        latest = df.sort_values("processed_at", ascending=False).head(10) \
            if "processed_at" in df.columns else df.head(10)

        def _cell(col, val):
            if col in ("severity", "nlp_severity"):
                return _severity_pill(str(val))
            if col == "description":
                return html.Span(str(val)[:80] + "…" if len(str(val)) > 80 else str(val),
                                 style={"fontSize": "11px", "color": MUTED})
            if col == "processed_at":
                return str(val)[:16]
            return str(val)

        table = html.Table(
            style={"width": "100%", "borderCollapse": "collapse", "fontSize": "12px"},
            children=[
                html.Thead(html.Tr([
                    html.Th(c, style={"padding": "8px 12px", "color": MUTED, "fontWeight": "600",
                                      "fontSize": "11px", "textTransform": "uppercase",
                                      "borderBottom": f"1px solid {BORDER}", "textAlign": "left"})
                    for c in cols
                ])),
                html.Tbody([
                    html.Tr([
                        html.Td(_cell(c, row[c]),
                                style={"padding": "9px 12px", "borderBottom": f"1px solid {BG}",
                                       "verticalAlign": "middle"})
                        for c in cols
                    ], style={"background": CARD if i % 2 == 0 else BG})
                    for i, (_, row) in enumerate(latest.iterrows())
                ]),
            ],
        )

        return kpis, pie_fig, type_fig, agree_fig, timeline_fig, table