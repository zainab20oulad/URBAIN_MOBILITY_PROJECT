"""
pages/data_quality_page.py — Data quality checks across all collections
"""
from dash import html, dcc, Output, Input
import plotly.graph_objects as go
import pandas as pd
from pages.db import (
    load, BG, CARD, PURPLE, LAVENDER, LAVENDER_DEEP, LAVENDER_MID,
    PINK_DEEP, TEXT, MUTED, BORDER,
    GREEN, GREEN_DEEP, AMBER, AMBER_DEEP, RED, RED_DEEP,
    CARD_STYLE
)

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=10, b=10),
)

layout = html.Div([
    html.Div(" Data Quality Monitor",
             style={"fontFamily": "'Quicksand',sans-serif", "fontSize": "20px",
                    "fontWeight": "700", "color": PURPLE, "marginBottom": "20px"}),

    html.Div(id="dq-overview", style={
        "display": "grid", "gridTemplateColumns": "repeat(4,minmax(180px,1fr))",
        "gap": "14px", "marginBottom": "24px",
    }),

    html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "16px",
                    "marginBottom": "24px"}, children=[
        html.Div([
            html.P("Missing Values per Collection", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
            dcc.Graph(id="dq-missing-bar", config={"displayModeBar": False}, style={"height": "280px"}),
        ], style=CARD_STYLE),

        html.Div([
            html.P("Record Count Over Time", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
            dcc.Graph(id="dq-count-bar", config={"displayModeBar": False}, style={"height": "280px"}),
        ], style=CARD_STYLE),
    ]),

    html.Div(id="dq-detail-cards", style={
        "display": "grid", "gridTemplateColumns": "repeat(2,minmax(180px,1fr))", "gap": "16px",
    }),
])


def _quality_score(df):
    """Return 0-100 quality score."""
    if df.empty:
        return 0
    missing_pct = df.isnull().mean().mean()
    return round((1 - missing_pct) * 100, 1)


def _score_color(score):
    if score >= 90: return GREEN_DEEP
    if score >= 70: return AMBER_DEEP
    return RED_DEEP


def _score_bg(score):
    if score >= 90: return GREEN
    if score >= 70: return AMBER
    return RED


def _detail_card(name, df, icon):
    if df.empty:
        return html.Div(style=CARD_STYLE, children=[
            html.P(f"{icon} {name}", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                                             "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
            html.P("No data available.", style={"color": MUTED, "fontSize": "13px"}),
        ])

    score = _quality_score(df)
    missing = df.isnull().sum()
    missing = missing[missing > 0]

    rows = []
    for col in df.columns[:8]:
        null_count = df[col].isnull().sum()
        null_pct   = null_count / len(df) * 100
        dtype      = str(df[col].dtype)
        rows.append(html.Tr([
            html.Td(col, style={"padding": "7px 10px", "fontWeight": "500",
                                 "borderBottom": f"1px solid {BG}", "fontSize": "12px"}),
            html.Td(dtype, style={"padding": "7px 10px", "color": MUTED,
                                   "borderBottom": f"1px solid {BG}", "fontSize": "11px"}),
            html.Td(
                html.Span(f"{null_pct:.1f}%", style={
                    "background": RED if null_pct > 5 else GREEN,
                    "color": RED_DEEP if null_pct > 5 else GREEN_DEEP,
                    "fontSize": "10px", "fontWeight": "700",
                    "padding": "2px 7px", "borderRadius": "8px",
                }),
                style={"padding": "7px 10px", "borderBottom": f"1px solid {BG}"},
            ),
            html.Td(
                str(df[col].nunique()),
                style={"padding": "7px 10px", "color": MUTED,
                       "borderBottom": f"1px solid {BG}", "fontSize": "12px"},
            ),
        ]))

    return html.Div(style=CARD_STYLE, children=[
        html.Div(style={"display": "flex", "alignItems": "center",
                        "justifyContent": "space-between", "marginBottom": "14px"}, children=[
            html.P(f"{icon} {name}", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                                              "fontSize": "15px", "color": TEXT, "margin": "0"}),
            html.Span(f"Quality: {score}%", style={
                "background": _score_bg(score),
                "color": _score_color(score),
                "fontSize": "11px", "fontWeight": "700",
                "padding": "3px 10px", "borderRadius": "12px",
            }),
        ]),
        html.P(f"{len(df):,} records · {len(df.columns)} columns",
               style={"fontSize": "12px", "color": MUTED, "margin": "0 0 12px"}),
        html.Table(style={"width": "100%", "borderCollapse": "collapse"}, children=[
            html.Thead(html.Tr([
                html.Th(h, style={"padding": "6px 10px", "color": MUTED, "fontWeight": "600",
                                  "fontSize": "10px", "textTransform": "uppercase",
                                  "borderBottom": f"1px solid {BORDER}", "textAlign": "left"})
                for h in ["Column", "Type", "Null %", "Unique"]
            ])),
            html.Tbody(rows),
        ]),
    ])


def register_callbacks(app):
    @app.callback(
        Output("dq-overview", "children"),
        Output("dq-missing-bar", "figure"),
        Output("dq-count-bar", "figure"),
        Output("dq-detail-cards", "children"),
        Input("interval-global", "n_intervals"),
    )
    def update_dq(n):
        collections = {
            "traffic_data":  ("🚗", load("traffic_data")),
            "bike_data":     ("🚲", load("bike_data")),
            "parking_data":  ("🅿",  load("parking_data")),
            "weather_data":  ("🌤", load("weather_data")),
        }

        # Overview KPIs
        kpi_children = []
        for cname, (icon, df) in collections.items():
            score = _quality_score(df)
            kpi_children.append(html.Div(style={
                "background": CARD, "border": f"1px solid {BORDER}",
                "borderRadius": "16px", "padding": "18px",
            }, children=[
                html.P(f"{icon} {cname.replace('_', ' ').title()}",
                       style={"fontSize": "11px", "color": MUTED, "fontWeight": "700",
                              "textTransform": "uppercase", "margin": "0 0 8px"}),
                html.P(f"{score}%",
                       style={"fontFamily": "'Quicksand',sans-serif", "fontSize": "26px",
                              "fontWeight": "700", "color": _score_color(score), "margin": "0"}),
                html.P(f"{len(df):,} records",
                       style={"fontSize": "11px", "color": MUTED, "margin": "4px 0 0"}),
            ]))
        overview = html.Div(
            style={"display": "grid", "gridTemplateColumns": "repeat(4,1fr)", "gap": "14px"},
            children=kpi_children,
        )

        # Missing values bar
        cnames = list(collections.keys())
        missing_pcts = [
            round(df.isnull().mean().mean() * 100, 2) if not df.empty else 0
            for _, (_, df) in collections.items()
        ]
        missing_fig = go.Figure(go.Bar(
            x=cnames, y=missing_pcts,
            marker_color=[RED_DEEP if v > 5 else GREEN_DEEP for v in missing_pcts],
            text=[f"{v}%" for v in missing_pcts],
            textposition="outside",
        ))
        missing_fig.update_layout(**PLOTLY_LAYOUT, yaxis=dict(title="Missing %", range=[0, max(missing_pcts or [1]) + 5]))

        # Count bar
        counts = [len(df) for _, (_, df) in collections.items()]
        count_fig = go.Figure(go.Bar(
            x=cnames, y=counts,
            marker_color=LAVENDER_DEEP,
            text=[f"{c:,}" for c in counts],
            textposition="outside",
        ))
        count_fig.update_layout(**PLOTLY_LAYOUT, yaxis=dict(title="Records"))

        # Detail cards
        detail_cards = [
            _detail_card(cname, df, icon)
            for cname, (icon, df) in collections.items()
        ]

        return overview, missing_fig, count_fig, detail_cards


def get_layout():
    return layout