"""
components/weather_widget.py — Weather summary widget
"""
from dash import html
import pandas as pd


PURPLE     = "#7c4dab"
LAVENDER   = "#e8e0f7"
TEXT       = "#3d2a52"
MUTED      = "#9b87b0"
BORDER     = "#ede0f5"
CARD       = "#ffffff"
BG         = "#fdf6fb"
GREEN      = "#b5e8d5"
GREEN_DEEP = "#2d9e72"
AMBER      = "#fce8c8"
AMBER_DEEP = "#c97a1a"
RED        = "#fcd5d5"
RED_DEEP   = "#d44a4a"


CONDITION_ICONS = {
    "clear":   ("☀️",  GREEN,  GREEN_DEEP),
    "cloudy":  ("☁️",  LAVENDER, PURPLE),
    "rainy":   ("🌧",  AMBER,  AMBER_DEEP),
    "stormy":  ("⛈",  RED,    RED_DEEP),
    "windy":   ("💨",  LAVENDER, PURPLE),
    "foggy":   ("🌫",  LAVENDER, MUTED),
}


def _stat(label, value, unit=""):
    return html.Div(style={"textAlign": "center", "padding": "10px"}, children=[
        html.P(f"{value}{unit}",
               style={"fontFamily": "'Quicksand',sans-serif", "fontSize": "20px",
                      "fontWeight": "700", "color": TEXT, "margin": "0"}),
        html.P(label, style={"fontSize": "11px", "color": MUTED, "margin": "2px 0 0",
                              "fontWeight": "600", "textTransform": "uppercase"}),
    ])


def build_weather_widget(weather_df: pd.DataFrame) -> html.Div:
    """
    Compact weather summary card.
    Embed in any page layout.
    """
    if weather_df.empty:
        return html.Div(
            style={"background": CARD, "border": f"1px solid {BORDER}",
                   "borderRadius": "16px", "padding": "20px"},
            children=[
                html.P("🌤 Weather", style={"fontFamily": "'Quicksand',sans-serif",
                                             "fontWeight": "700", "fontSize": "15px",
                                             "color": TEXT, "margin": "0 0 10px"}),
                html.P("No weather data available.", style={"color": MUTED, "fontSize": "13px"}),
            ],
        )

    # Get latest record
    if "timestamp" in weather_df.columns:
        latest = weather_df.sort_values("timestamp", ascending=False).iloc[0]
    else:
        latest = weather_df.iloc[-1]

    condition = str(latest.get("condition", "clear")).lower()
    icon, bg, fg = CONDITION_ICONS.get(condition, ("🌤", LAVENDER, PURPLE))

    temp      = latest.get("temperature_celsius", "—")
    humidity  = latest.get("humidity_percent",    "—")
    wind      = latest.get("wind_speed_kmh",      "—")
    precip    = latest.get("precip_mm_per_hour",  "—")
    visibility= latest.get("visibility_km",       "—")

    def _fmt(v, decimals=1):
        try:
            return round(float(v), decimals)
        except (TypeError, ValueError):
            return "—"

    # Historical stats
    avg_temp = _fmt(weather_df["temperature_celsius"].mean()) if "temperature_celsius" in weather_df.columns else "—"
    max_wind = _fmt(weather_df["wind_speed_kmh"].max(), 0)    if "wind_speed_kmh"      in weather_df.columns else "—"
    records  = len(weather_df)

    return html.Div(
        style={"background": CARD, "border": f"1px solid {BORDER}",
               "borderRadius": "16px", "padding": "20px"},
        children=[
            # Header
            html.Div(style={"display": "flex", "alignItems": "center",
                            "justifyContent": "space-between", "marginBottom": "16px"}, children=[
                html.P("🌤 Weather",
                       style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                              "fontSize": "15px", "color": TEXT, "margin": "0"}),
                html.Span(f"{records} records",
                          style={"fontSize": "11px", "color": MUTED}),
            ]),

            # Current condition banner
            html.Div(
                style={"background": bg, "borderRadius": "12px", "padding": "14px",
                       "display": "flex", "alignItems": "center", "gap": "14px",
                       "marginBottom": "16px"},
                children=[
                    html.Span(icon, style={"fontSize": "32px"}),
                    html.Div([
                        html.P(condition.title(),
                               style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                                      "fontSize": "18px", "color": fg, "margin": "0"}),
                        html.P(f"{_fmt(temp)}°C · Latest reading",
                               style={"fontSize": "12px", "color": fg, "margin": "2px 0 0",
                                      "opacity": "0.8"}),
                    ]),
                ],
            ),

            # Stats grid
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "repeat(4,1fr)",
                       "background": BG, "borderRadius": "12px", "overflow": "hidden"},
                children=[
                    _stat("Humidity",   _fmt(humidity, 0), "%"),
                    _stat("Wind",       _fmt(wind, 0),     " km/h"),
                    _stat("Precip",     _fmt(precip),      " mm/h"),
                    _stat("Visibility", _fmt(visibility),  " km"),
                ],
            ),

            # Historical
            html.Div(
                style={"display": "flex", "justifyContent": "space-between",
                       "marginTop": "12px", "paddingTop": "12px",
                       "borderTop": f"1px solid {BORDER}"},
                children=[
                    html.P(f"Avg temp: {avg_temp}°C",
                           style={"fontSize": "12px", "color": MUTED, "margin": "0"}),
                    html.P(f"Max wind: {max_wind} km/h",
                           style={"fontSize": "12px", "color": MUTED, "margin": "0"}),
                ],
            ),
        ],
    )