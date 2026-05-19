"""
components/live_feed.py — Latest events feed across all domains
"""
from dash import html
import pandas as pd


PURPLE     = "#7c4dab"
LAVENDER   = "#e8e0f7"
PINK       = "#f7e0ef"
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


def _label_pill(label: str) -> dict:
    colors = {
        "congestionné": (RED,   RED_DEEP),
        "fluide":        (GREEN, GREEN_DEEP),
        "saturée":       (AMBER, AMBER_DEEP),
        "saturé":        (AMBER, AMBER_DEEP),
        "disponible":    (GREEN, GREEN_DEEP),
    }
    bg, fg = colors.get(str(label), (LAVENDER, PURPLE))
    return {"background": bg, "color": fg, "fontSize": "10px", "fontWeight": "700",
            "padding": "2px 8px", "borderRadius": "10px", "display": "inline-block"}


def _feed_item(icon, domain_color, title, subtitle, label=None, ts=None):
    return html.Div(
        style={
            "display": "flex", "alignItems": "center", "gap": "12px",
            "padding": "10px 12px", "background": BG, "borderRadius": "10px",
            "marginBottom": "6px",
        },
        children=[
            html.Div(icon, style={
                "width": "34px", "height": "34px", "borderRadius": "9px",
                "background": domain_color, "display": "flex",
                "alignItems": "center", "justifyContent": "center",
                "fontSize": "16px", "flexShrink": "0",
            }),
            html.Div(style={"flex": "1", "minWidth": "0"}, children=[
                html.P(title,    style={"fontWeight": "700", "fontSize": "13px",
                                        "color": TEXT, "margin": "0", "whiteSpace": "nowrap",
                                        "overflow": "hidden", "textOverflow": "ellipsis"}),
                html.P(subtitle, style={"fontSize": "11px", "color": MUTED, "margin": "1px 0 0"}),
            ]),
            html.Div(style={"textAlign": "right", "flexShrink": "0"}, children=[
                html.Span(str(label), style=_label_pill(str(label))) if label is not None else None,
                html.P(str(ts)[:16] if ts else "", style={"fontSize": "10px", "color": MUTED, "margin": "3px 0 0"}),
            ]),
        ],
    )


def build_live_feed(traffic_df: pd.DataFrame, bike_df: pd.DataFrame,
                    parking_df: pd.DataFrame, limit: int = 15) -> html.Div:
    """
    Merge latest events from all domains sorted by timestamp.
    Embed the returned Div in any page layout.
    """
    items = []

    # Traffic
    if not traffic_df.empty and "timestamp" in traffic_df.columns:
        latest = traffic_df.sort_values("timestamp", ascending=False).head(5)
        for _, row in latest.iterrows():
            speed = f"{row['avg_speed_kmh']:.0f} km/h" if "avg_speed_kmh" in row else ""
            zone  = f"Zone {row['zone_id']}" if "zone_id" in row else "Traffic"
            items.append((
                str(row.get("timestamp", "")),
                _feed_item("🚗", LAVENDER, zone, speed,
                           row.get("label"), row.get("timestamp")),
            ))

    # Bikes
    if not bike_df.empty and "timestamp" in bike_df.columns:
        latest = bike_df.sort_values("timestamp", ascending=False).head(5)
        for _, row in latest.iterrows():
            bikes    = f"{row['available_bikes']} bikes available" if "available_bikes" in row else ""
            station  = f"Station {row['station_id']}" if "station_id" in row else "Bike"
            items.append((
                str(row.get("timestamp", "")),
                _feed_item("🚲", PINK, station, bikes,
                           row.get("label"), row.get("timestamp")),
            ))

    # Parking
    if not parking_df.empty and "timestamp" in parking_df.columns:
        latest = parking_df.sort_values("timestamp", ascending=False).head(5)
        for _, row in latest.iterrows():
            occ   = f"{row['occupancy_rate']:.0%} occupancy" if "occupancy_rate" in row else ""
            zone  = f"Zone {row['zone_id']} ({row.get('zone_type','')})" if "zone_id" in row else "Parking"
            items.append((
                str(row.get("timestamp", "")),
                _feed_item("🅿", GREEN, zone, occ,
                           row.get("label"), row.get("timestamp")),
            ))

    # Sort all by timestamp descending
    items.sort(key=lambda x: x[0], reverse=True)
    feed_items = [item for _, item in items[:limit]]

    if not feed_items:
        feed_items = [html.P("No events yet. Make sure producers are running.",
                             style={"color": MUTED, "fontSize": "13px", "padding": "20px 0"})]

    return html.Div([
        html.P(f"⚡ Live Event Feed",
               style={"fontFamily": "'Quicksand',sans-serif", "fontWeight": "700",
                      "fontSize": "15px", "color": TEXT, "margin": "0 0 12px"}),
        *feed_items,
    ])