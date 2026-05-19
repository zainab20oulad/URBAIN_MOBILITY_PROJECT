"""
components/metrics_panel.py — Reusable KPI card grid
"""
from dash import html
from typing import Optional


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


ACCENT_MAP = {
    "purple": (LAVENDER,  PURPLE),
    "pink":   (PINK,      "#c96fa3"),
    "green":  (GREEN,     GREEN_DEEP),
    "amber":  (AMBER,     AMBER_DEEP),
    "red":    (RED,       RED_DEEP),
}


def metric_card(
    label: str,
    value,
    sub: Optional[str] = None,
    accent: str = "purple",
    trend: Optional[str] = None,   # "up" | "down" | None
) -> html.Div:
    """
    Single KPI card.

    Usage:
        metric_card("Avg Speed", "54 km/h", sub="across all zones", accent="green")
    """
    bg, fg = ACCENT_MAP.get(accent, ACCENT_MAP["purple"])

    trend_el = None
    if trend == "up":
        trend_el = html.Span("▲", style={"color": GREEN_DEEP, "fontSize": "11px", "marginLeft": "5px"})
    elif trend == "down":
        trend_el = html.Span("▼", style={"color": RED_DEEP,   "fontSize": "11px", "marginLeft": "5px"})

    return html.Div(
        style={
            "background": CARD,
            "border": f"1px solid {BORDER}",
            "borderRadius": "16px",
            "padding": "18px",
            "position": "relative",
            "overflow": "hidden",
        },
        children=[
            # Decorative circle
            html.Div(style={
                "position": "absolute", "top": "-18px", "right": "-18px",
                "width": "60px", "height": "60px", "borderRadius": "50%",
                "background": bg, "opacity": "0.6",
            }),
            html.P(label, style={
                "fontSize": "11px", "color": MUTED, "fontWeight": "700",
                "textTransform": "uppercase", "letterSpacing": "0.5px",
                "margin": "0 0 8px",
            }),
            html.Div(style={"display": "flex", "alignItems": "baseline", "gap": "2px"}, children=[
                html.P(str(value), style={
                    "fontFamily": "'Quicksand', sans-serif",
                    "fontSize": "26px", "fontWeight": "700",
                    "color": TEXT, "margin": "0",
                }),
                trend_el,
            ]),
            html.P(sub or "", style={
                "fontSize": "11px", "color": MUTED, "margin": "4px 0 0",
            }) if sub else None,
        ],
    )


def metrics_grid(cards: list, columns: int = 4) -> html.Div:
    """
    Wrap a list of metric_card() calls in a responsive grid.

    Usage:
        metrics_grid([
            metric_card("Total Events", "2,340", accent="purple"),
            metric_card("Avg Speed",    "54 km/h", accent="green"),
        ], columns=4)
    """
    return html.Div(
        style={
            "display": "grid",
            "gridTemplateColumns": f"repeat({columns}, 1fr)",
            "gap": "14px",
            "marginBottom": "24px",
        },
        children=cards,
    )


def domain_header(icon: str, title: str, subtitle: Optional[str] = None) -> html.Div:
    """Page section header with icon."""
    return html.Div(
        style={"marginBottom": "20px"},
        children=[
            html.Div(
                style={"display": "flex", "alignItems": "center", "gap": "10px"},
                children=[
                    html.Span(icon, style={"fontSize": "22px"}),
                    html.H2(title, style={
                        "fontFamily": "'Quicksand', sans-serif",
                        "fontSize": "20px", "fontWeight": "700",
                        "color": PURPLE, "margin": "0",
                    }),
                ],
            ),
            html.P(subtitle, style={"fontSize": "13px", "color": MUTED, "margin": "4px 0 0"}) if subtitle else None,
        ],
    )


def status_badge(label: str) -> html.Span:
    """Inline status pill matching label value."""
    colors = {
        "congestionné": (RED,   RED_DEEP),
        "fluide":        (GREEN, GREEN_DEEP),
        "saturée":       (AMBER, AMBER_DEEP),
        "saturé":        (AMBER, AMBER_DEEP),
        "disponible":    (GREEN, GREEN_DEEP),
    }
    bg, fg = colors.get(label, (LAVENDER, PURPLE))
    return html.Span(label, style={
        "background": bg, "color": fg,
        "fontSize": "11px", "fontWeight": "700",
        "padding": "3px 10px", "borderRadius": "12px",
        "display": "inline-block",
    })


def card_wrapper(children, title: Optional[str] = None) -> html.Div:
    """Standard white card container."""
    inner = []
    if title:
        inner.append(html.P(title, style={
            "fontFamily": "'Quicksand', sans-serif", "fontWeight": "700",
            "fontSize": "15px", "color": TEXT, "margin": "0 0 14px",
        }))
    inner += children if isinstance(children, list) else [children]
    return html.Div(
        style={
            "background": CARD,
            "border": f"1px solid {BORDER}",
            "borderRadius": "16px",
            "padding": "20px",
            "marginBottom": "16px",
        },
        children=inner,
    )