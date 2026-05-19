"""
pages/models_page.py — ML model results comparison page
Reads from apps/ml/results/*.json
"""
import json
from pathlib import Path
from dash import html, dcc, Output, Input
import plotly.graph_objects as go
from pages.db import (
    CARD, PURPLE, LAVENDER, LAVENDER_DEEP, LAVENDER_MID,
    PINK_DEEP, TEXT, MUTED, BORDER, BG,
    GREEN, GREEN_DEEP, AMBER, AMBER_DEEP,
    CARD_STYLE, label_pill
)

RESULTS_DIR = Path("apps/ml/results")

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=30, b=10),
)

layout = html.Div([
    html.Div("ML Model Comparison",
             style={"fontFamily": "'Quicksand',sans-serif", "fontSize": "20px",
                    "fontWeight": "700", "color": PURPLE, "marginBottom": "20px"}),

    html.Div(id="models-summary", style={
        "display": "grid", "gridTemplateColumns": "repeat(3,minmax(180px,1fr))",
        "gap": "14px", "marginBottom": "24px",
    }),

    html.Div(style={"display": "grid", "gridTemplateColumns": "1fr 1fr 1fr", "gap": "16px",
                    "marginBottom": "24px"}, children=[
        html.Div([
            html.P(" Traffic Models", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
            dcc.Graph(id="models-traffic-bar", config={"displayModeBar": False}, style={"height": "260px"}),
        ], style=CARD_STYLE),
        html.Div([
            html.P("Bike Models", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
            dcc.Graph(id="models-bike-bar", config={"displayModeBar": False}, style={"height": "260px"}),
        ], style=CARD_STYLE),
        html.Div([
            html.P(" Parking Models", style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700", "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
            dcc.Graph(id="models-parking-bar", config={"displayModeBar": False}, style={"height": "260px"}),
        ], style=CARD_STYLE),
    ]),

    # Detailed tables
    html.Div(id="models-tables"),
])


def _load_results():
    out = {}
    for domain in ["traffic", "bikes", "parking"]:
        path = RESULTS_DIR / f"{domain}_results.json"
        if path.exists():
            with open(path) as f:
                out[domain] = json.load(f)
        else:
            out[domain] = []
    return out


def _metric_bar(results, metric="f1_score"):
    if not results:
        fig = go.Figure()
        fig.update_layout(**PLOTLY_LAYOUT)
        return fig
    names  = [r["model"] for r in results]
    values = [round(r.get(metric, r.get("f1", 0)) * 100, 1) for r in results]
    colors = [LAVENDER_DEEP if v == max(values) else LAVENDER_MID for v in values]
    fig = go.Figure(go.Bar(
        x=names, y=values,
        marker_color=colors,
        text=[f"{v}%" for v in values],
        textposition="outside",
    ))
    fig.update_layout(**PLOTLY_LAYOUT, yaxis=dict(range=[0, 110], title="F1 Score %"))
    return fig


def _domain_table(domain, results):
    if not results:
        return html.P(f"No results for {domain} yet. Run train_models.py first.",
                      style={"color": MUTED, "fontSize": "13px"})

    best_f1 = max(r.get("f1_score", r.get("f1", 0)) for r in results)

    rows = []
    for r in results:
        f1    = r.get("f1_score", r.get("f1", 0))
        is_best = abs(f1 - best_f1) < 1e-6
        rows.append(html.Tr([
            html.Td([
                r["model"],
                html.Span("★ BEST", style={
                    "background": LAVENDER, "color": PURPLE,
                    "fontSize": "10px", "fontWeight": "700",
                    "padding": "2px 7px", "borderRadius": "8px", "marginLeft": "8px",
                }) if is_best else None,
            ], style={"padding": "10px 12px", "fontWeight": "700" if is_best else "400",
                      "borderBottom": f"1px solid {BG}"}),
            *[
                html.Td(f"{r.get(m, 0)*100:.1f}%",
                        style={"padding": "10px 12px", "borderBottom": f"1px solid {BG}",
                               "color": PURPLE if is_best else TEXT})
                for m in ["accuracy", "precision", "recall", "f1_score"]
            ],
        ], style={"background": LAVENDER if is_best else CARD}))

    return html.Div(style={**CARD_STYLE, "marginBottom": "0"}, children=[
        html.P(f"{'🚗' if domain=='traffic' else '🚲' if domain=='bikes' else '🅿'} {domain.title()} — Detailed Results",
               style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                      "fontSize": "15px", "color": TEXT, "margin": "0 0 14px"}),
        html.Table(style={"width": "100%", "borderCollapse": "collapse", "fontSize": "13px"}, children=[
            html.Thead(html.Tr([
                html.Th(h, style={"padding": "8px 12px", "color": MUTED, "fontWeight": "600",
                                  "fontSize": "11px", "textTransform": "uppercase",
                                  "borderBottom": f"1px solid {BORDER}", "textAlign": "left"})
                for h in ["Model", "Accuracy", "Precision", "Recall", "F1 Score"]
            ])),
            html.Tbody(rows),
        ]),
    ])


def _best_kpi(domain, results):
    icon = "🚗" if domain == "traffic" else "🚲" if domain == "bikes" else "🅿"
    if not results:
        value, model = "—", "No results"
    else:
        best = max(results, key=lambda r: r.get("f1_score", r.get("f1", 0)))
        value = f"{best.get('f1_score', best.get('f1', 0))*100:.1f}%"
        model = best["model"]

    return html.Div(style={
        "background": CARD, "border": f"1px solid {BORDER}",
        "borderRadius": "16px", "padding": "18px",
    }, children=[
        html.P(f"{icon} {domain.title()} — Best Model",
               style={"fontSize": "11px", "color": MUTED, "fontWeight": "700",
                      "textTransform": "uppercase", "margin": "0 0 8px"}),
        html.P(value, style={"fontFamily": "'Quicksand',sans-serif", "fontSize": "26px",
                              "fontWeight": "700", "color": PURPLE, "margin": "0"}),
        html.P(model, style={"fontSize": "12px", "color": MUTED, "margin": "4px 0 0"}),
    ])


def register_callbacks(app):
    @app.callback(
        Output("models-summary", "children"),
        Output("models-traffic-bar", "figure"),
        Output("models-bike-bar", "figure"),
        Output("models-parking-bar", "figure"),
        Output("models-tables", "children"),
        Input("interval-global", "n_intervals"),
    )
    def update_models(n):
        results = _load_results()

        summary = html.Div(
            style={"display": "grid", "gridTemplateColumns": "repeat(3,1fr)", "gap": "14px"},
            children=[_best_kpi(d, results[d]) for d in ["traffic", "bikes", "parking"]],
        )

        traffic_fig = _metric_bar(results["traffic"])
        bike_fig    = _metric_bar(results["bikes"])
        parking_fig = _metric_bar(results["parking"])

        tables = html.Div(style={"display": "flex", "flexDirection": "column", "gap": "16px"}, children=[
            _domain_table(d, results[d]) for d in ["traffic", "bikes", "parking"]
        ])

        return summary, traffic_fig, bike_fig, parking_fig, tables


def get_layout():
    return layout