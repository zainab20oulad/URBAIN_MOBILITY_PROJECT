"""
app.py — Mobilité Urbaine Intelligente
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
from datetime import datetime

import pages.home              as pg_home
import pages.traffic_page      as pg_traffic
import pages.bike_page         as pg_bike
import pages.parking_page      as pg_parking
import pages.models_page       as pg_models
import pages.data_quality_page as pg_dq
import pages.incidents_page    as pg_incidents

BG       = "#fdf6fb"
CARD     = "#ffffff"
PURPLE   = "#7c4dab"
LAVENDER = "#e8e0f7"
MUTED    = "#9b87b0"
BORDER   = "#ede0f5"

TAB_STYLE = {
    "background": CARD, "color": MUTED,
    "border": f"1px solid {BORDER}", "borderBottom": "none",
    "borderRadius": "12px 12px 0 0", "padding": "10px 20px",
    "fontFamily": "'Nunito', sans-serif", "fontWeight": "600", "fontSize": "13px",
    "marginRight": "4px",
}
TAB_SELECTED = {
    **TAB_STYLE,
    "background": LAVENDER, "color": PURPLE,
    "borderTop": f"2px solid {PURPLE}",
}

app = dash.Dash(
    __name__,
    suppress_callback_exceptions=True,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        "https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700;800&family=Quicksand:wght@500;600;700&display=swap",
    ],
    title="Mobilité Urbaine — ENSA Tétouan",
)

app.layout = html.Div(
    style={"background": BG, "minHeight": "100vh", "fontFamily": "'Nunito', sans-serif"},
    children=[
        html.Div(
            style={
                "background": "linear-gradient(135deg, #f0e6fa 0%, #fde8f4 50%, #e8e0f7 100%)",
                "padding": "24px 32px", "borderBottom": f"1px solid {BORDER}",
                "display": "flex", "alignItems": "center", "justifyContent": "space-between",
            },
            children=[
                html.Div([
                    html.H1("🌸lamia🌸 Mobilité Urbaine Intelligente 🌸zainab🌸", style={
                        "fontFamily": "'Quicksand', sans-serif", "fontSize": "24px",
                        "fontWeight": "700", "color": PURPLE, "margin": "0",
                    }),
                    html.P("ENSA-Tétouan ·BigData project· 2025-2026",
                           style={"fontSize": "12px", "color": MUTED, "margin": "4px 0 0"}),
                ]),
                html.Div(style={"display": "flex", "alignItems": "center", "gap": "12px"}, children=[
                    html.Div(style={
                        "background": "#b5e8d5", "color": "#2d9e72", "fontSize": "11px",
                        "fontWeight": "700", "padding": "5px 12px", "borderRadius": "20px",
                        "display": "flex", "alignItems": "center", "gap": "6px",
                    }, children=[
                        html.Span(style={"width": "7px", "height": "7px", "borderRadius": "50%",
                                         "background": "#2d9e72", "display": "inline-block"}),
                        "Live",
                    ]),
                    html.P(id="last-update", style={"fontSize": "11px", "color": MUTED, "margin": 0}),
                ]),
            ],
        ),

        dcc.Tabs(
            id="main-tabs", value="home",
            style={"padding": "0 32px", "background": CARD, "borderBottom": f"1px solid {BORDER}"},
            children=[
                dcc.Tab(label=" Overview",     value="home",      style=TAB_STYLE, selected_style=TAB_SELECTED),
                dcc.Tab(label=" Traffic",      value="traffic",   style=TAB_STYLE, selected_style=TAB_SELECTED),
                dcc.Tab(label=" Bikes",        value="bikes",     style=TAB_STYLE, selected_style=TAB_SELECTED),
                dcc.Tab(label=" Parking",      value="parking",   style=TAB_STYLE, selected_style=TAB_SELECTED),
                dcc.Tab(label=" Incidents",    value="incidents", style=TAB_STYLE, selected_style=TAB_SELECTED),
                dcc.Tab(label=" ML Models",    value="models",    style=TAB_STYLE, selected_style=TAB_SELECTED),
                dcc.Tab(label=" Data Quality", value="dq",        style=TAB_STYLE, selected_style=TAB_SELECTED),
            ],
        ),

        html.Div(id="page-content", style={"padding": "24px 32px"}),
        dcc.Interval(id="interval-global", interval=30_000, n_intervals=0),

        html.Div(style={
            "textAlign": "center", "padding": "28px",
            "borderTop": f"1px solid {BORDER}",
            "background": CARD, "marginTop": "20px",
        }, children=[
            html.P("🐱 Made with love by Zainab & Lamia 🦋", style={
                "fontFamily": "'Quicksand', sans-serif", "fontSize": "15px",
                "fontWeight": "700", "color": PURPLE, "margin": "0 0 4px",
            }),
            html.P("ENSA-Tétouan · BigData Project · 2025-2026",
                   style={"fontSize": "12px", "color": MUTED, "margin": 0}),
        ]),
    ],
)


@app.callback(Output("page-content", "children"), Input("main-tabs", "value"))
def render_page(tab):
    if tab == "home":      return pg_home.get_layout()
    if tab == "traffic":   return pg_traffic.get_layout()
    if tab == "bikes":     return pg_bike.get_layout()
    if tab == "parking":   return pg_parking.get_layout()
    if tab == "incidents": return pg_incidents.get_layout()
    if tab == "models":    return pg_models.get_layout()
    if tab == "dq":        return pg_dq.get_layout()
    return pg_home.get_layout()


@app.callback(Output("last-update", "children"), Input("interval-global", "n_intervals"))
def update_time(n):
    return f"Updated: {datetime.now().strftime('%H:%M:%S')}"


pg_home.register_callbacks(app)
pg_traffic.register_callbacks(app)
pg_bike.register_callbacks(app)
pg_parking.register_callbacks(app)
pg_incidents.register_callbacks(app)
pg_models.register_callbacks(app)
pg_dq.register_callbacks(app)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8050)