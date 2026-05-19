"""
components/alerts_panel.py — Real-time alerts based on thresholds
"""
from dash import html
import pandas as pd
from datetime import datetime


# ── Theme ─────────────────────────────────────────────────────────────────────
PURPLE      = "#7c4dab"
LAVENDER    = "#e8e0f7"
TEXT        = "#3d2a52"
MUTED       = "#9b87b0"
BORDER      = "#ede0f5"
CARD        = "#ffffff"
BG          = "#fdf6fb"
GREEN       = "#b5e8d5"
GREEN_DEEP  = "#2d9e72"
AMBER       = "#fce8c8"
AMBER_DEEP  = "#c97a1a"
RED         = "#fcd5d5"
RED_DEEP    = "#d44a4a"


def _alert(icon, title, message, level="info"):
    colors = {
        "danger": (RED,    RED_DEEP),
        "warn":   (AMBER,  AMBER_DEEP),
        "ok":     (GREEN,  GREEN_DEEP),
        "info":   (LAVENDER, PURPLE),
    }
    bg, fg = colors.get(level, colors["info"])
    return html.Div(
        style={
            "background": bg,
            "border": f"1px solid {fg}22",
            "borderLeft": f"4px solid {fg}",
            "borderRadius": "10px",
            "padding": "12px 14px",
            "marginBottom": "8px",
            "display": "flex",
            "alignItems": "flex-start",
            "gap": "10px",
        },
        children=[
            html.Span(icon, style={"fontSize": "16px", "flexShrink": "0", "marginTop": "1px"}),
            html.Div([
                html.P(title,   style={"fontWeight": "700", "fontSize": "13px", "color": fg, "margin": "0 0 2px"}),
                html.P(message, style={"fontSize": "12px",  "color": fg,        "margin": "0", "opacity": "0.85"}),
            ]),
        ],
    )


def build_alerts(traffic_df: pd.DataFrame, bike_df: pd.DataFrame,
                 parking_df: pd.DataFrame, weather_df: pd.DataFrame) -> html.Div:
    """
    Generate alert items from raw dataframes.
    Call this from any page callback and embed the returned Div.
    """
    alerts = []
    now = datetime.utcnow().strftime("%H:%M:%S")

    # ── Traffic alerts ────────────────────────────────────────────────────────
    if not traffic_df.empty:
        if "label" in traffic_df.columns:
            cong_rate = (traffic_df["label"] == "congestionné").mean()
            if cong_rate > 0.7:
                alerts.append(_alert("🚨", "High Congestion",
                                     f"{cong_rate:.0%} of traffic zones congested at {now}", "danger"))
            elif cong_rate > 0.4:
                alerts.append(_alert("⚠️", "Moderate Congestion",
                                     f"{cong_rate:.0%} of zones — monitor closely", "warn"))
            else:
                alerts.append(_alert("✅", "Traffic Flowing",
                                     f"Only {cong_rate:.0%} congestion rate", "ok"))

        if "jam_factor" in traffic_df.columns:
            max_jam = traffic_df["jam_factor"].max()
            if max_jam > 8:
                alerts.append(_alert("🔴", "Critical Jam Factor",
                                     f"Max jam factor: {max_jam:.1f}/10 detected", "danger"))

        if "avg_speed_kmh" in traffic_df.columns:
            low_speed = (traffic_df["avg_speed_kmh"] < 20).mean()
            if low_speed > 0.3:
                alerts.append(_alert("🐢", "Low Average Speeds",
                                     f"{low_speed:.0%} of zones under 20 km/h", "warn"))
    else:
        alerts.append(_alert("📡", "Traffic Data Missing",
                             "No traffic records in MongoDB — check Spark stream", "warn"))

    # ── Bike alerts ───────────────────────────────────────────────────────────
    if not bike_df.empty:
        if "label" in bike_df.columns:
            sat_rate = (bike_df["label"] == "saturée").mean()
            if sat_rate > 0.6:
                alerts.append(_alert("🚲", "Many Stations Saturated",
                                     f"{sat_rate:.0%} of bike stations saturated", "danger"))
            else:
                alerts.append(_alert("✅", "Bike Network OK",
                                     f"Only {sat_rate:.0%} station saturation", "ok"))

        if "available_bikes" in bike_df.columns:
            empty_stations = (bike_df["available_bikes"] == 0).mean()
            if empty_stations > 0.2:
                alerts.append(_alert("⚠️", "Empty Bike Stations",
                                     f"{empty_stations:.0%} stations have 0 bikes", "warn"))
    else:
        alerts.append(_alert("📡", "Bike Data Missing",
                             "No bike records in MongoDB — check Spark stream", "warn"))

    # ── Parking alerts ────────────────────────────────────────────────────────
    if not parking_df.empty:
        if "occupancy_rate" in parking_df.columns:
            avg_occ = parking_df["occupancy_rate"].mean()
            if avg_occ > 0.85:
                alerts.append(_alert("🅿", "Parking Almost Full",
                                     f"Average occupancy: {avg_occ:.0%}", "danger"))
            elif avg_occ > 0.65:
                alerts.append(_alert("⚠️", "Parking Filling Up",
                                     f"Average occupancy: {avg_occ:.0%}", "warn"))
            else:
                alerts.append(_alert("✅", "Parking Available",
                                     f"Average occupancy: {avg_occ:.0%}", "ok"))
    else:
        alerts.append(_alert("📡", "Parking Data Missing",
                             "No parking records in MongoDB — check Spark stream", "warn"))

    # ── Weather alerts ────────────────────────────────────────────────────────
    if not weather_df.empty:
        if "condition" in weather_df.columns:
            latest_cond = weather_df.sort_values("timestamp").iloc[-1]["condition"] if "timestamp" in weather_df.columns else weather_df.iloc[-1]["condition"]
            if str(latest_cond).lower() in ["stormy", "rainy"]:
                alerts.append(_alert("🌧", f"Weather Alert: {latest_cond}",
                                     "Expect reduced bike usage and slower traffic", "warn"))
        if "wind_speed_kmh" in weather_df.columns:
            max_wind = weather_df["wind_speed_kmh"].max()
            if max_wind > 60:
                alerts.append(_alert("💨", "High Wind Warning",
                                     f"Max wind: {max_wind:.0f} km/h", "danger"))
    else:
        alerts.append(_alert("📡", "Weather Data Missing",
                             "No weather records in MongoDB — check Spark stream", "warn"))

    if not alerts:
        alerts.append(_alert("✅", "All Systems Normal", "No alerts at this time", "ok"))

    return html.Div([
        html.P(f"🔔 Alerts ({len(alerts)})",
               style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                      "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
        *alerts,
    ])