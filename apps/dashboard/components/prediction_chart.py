"""
components/prediction_chart.py — ML prediction visualization helpers
"""
from dash import html, dcc
import plotly.graph_objects as go
import pandas as pd
import pickle
from pathlib import Path


PURPLE       = "#7c4dab"
LAVENDER     = "#e8e0f7"
LAVENDER_MID = "#c9b8ef"
LAVENDER_DEEP= "#9b7fd4"
PINK_DEEP    = "#c96fa3"
TEXT         = "#3d2a52"
MUTED        = "#9b87b0"
BORDER       = "#ede0f5"
CARD         = "#ffffff"
BG           = "#fdf6fb"
GREEN        = "#b5e8d5"
GREEN_DEEP   = "#2d9e72"
AMBER        = "#fce8c8"
AMBER_DEEP   = "#c97a1a"
RED          = "#fcd5d5"
RED_DEEP     = "#d44a4a"

MODEL_DIR = Path("apps/ml/models")

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Nunito", color=TEXT),
    margin=dict(l=10, r=10, t=10, b=10),
)


def load_model(domain: str, model_name: str = "random_forest"):
    """Load a saved pkl model bundle."""
    path = MODEL_DIR / f"{domain}_{model_name}.pkl"
    if not path.exists():
        return None
    with open(path, "rb") as f:
        return pickle.load(f)


def predict_df(domain: str, df: pd.DataFrame, model_name: str = "random_forest") -> pd.DataFrame:
    """
    Run predictions on a dataframe using the saved model.
    Returns df with added 'prediction' and 'confidence' columns.
    """
    bundle = load_model(domain, model_name)
    if bundle is None or df.empty:
        return df

    model         = bundle["model"]
    scaler        = bundle["scaler"]
    label_encoder = bundle["label_encoder"]
    feature_cols  = bundle["feature_cols"]

    # Build sub with ALL expected features, fill missing ones with 0
    sub = pd.DataFrame(0, index=df.index, columns=feature_cols)
    for col in feature_cols:
        if col in df.columns:
            sub[col] = df[col]

    # Encode categoricals
    for col in feature_cols:
        if sub[col].dtype == object:
            from sklearn.preprocessing import LabelEncoder
            le = LabelEncoder()
            sub[col] = le.fit_transform(sub[col].astype(str))

    sub = sub.fillna(0)
    X_scaled = scaler.transform(sub)

    preds      = model.predict(X_scaled)
    pred_proba = model.predict_proba(X_scaled).max(axis=1)

    df = df.copy()
    df["prediction"] = label_encoder.inverse_transform(preds)
    df["confidence"]  = (pred_proba * 100).round(1)
    return df


def prediction_bar_chart(df: pd.DataFrame, label_col: str = "prediction") -> go.Figure:
    """Bar chart of prediction label distribution."""
    if df.empty or label_col not in df.columns:
        fig = go.Figure()
        fig.update_layout(**PLOTLY_LAYOUT)
        return fig

    vc = df[label_col].value_counts()
    color_map = {
        "congestionné": RED_DEEP,
        "fluide":        GREEN_DEEP,
        "saturée":       AMBER_DEEP,
        "saturé":        AMBER_DEEP,
        "disponible":    GREEN_DEEP,
    }
    colors = [color_map.get(l, LAVENDER_DEEP) for l in vc.index]

    fig = go.Figure(go.Bar(
        x=vc.index.tolist(),
        y=vc.values.tolist(),
        marker_color=colors,
        text=vc.values.tolist(),
        textposition="outside",
    ))
    fig.update_layout(**PLOTLY_LAYOUT)
    return fig


def confidence_histogram(df: pd.DataFrame) -> go.Figure:
    """Histogram of model confidence scores."""
    if df.empty or "confidence" not in df.columns:
        fig = go.Figure()
        fig.update_layout(**PLOTLY_LAYOUT)
        return fig

    fig = go.Figure(go.Histogram(
        x=df["confidence"], nbinsx=20,
        marker_color=LAVENDER_DEEP, opacity=0.8,
    ))
    fig.update_layout(**PLOTLY_LAYOUT, xaxis_title="Confidence %", yaxis_title="Count")
    return fig


def prediction_table(df: pd.DataFrame, id_col: str, extra_cols: list,
                     max_rows: int = 10) -> html.Table:
    """Render a predictions table with colored label pills."""
    cols = [c for c in [id_col] + extra_cols + ["prediction", "confidence"]
            if c in df.columns]
    latest = df.head(max_rows)

    def _label_pill(label):
        colors = {
            "congestionné": (RED,   RED_DEEP),
            "fluide":        (GREEN, GREEN_DEEP),
            "saturée":       (AMBER, AMBER_DEEP),
            "saturé":        (AMBER, AMBER_DEEP),
            "disponible":    (GREEN, GREEN_DEEP),
        }
        bg, fg = colors.get(str(label), (LAVENDER, PURPLE))
        return html.Span(str(label), style={
            "background": bg, "color": fg,
            "fontSize": "10px", "fontWeight": "700",
            "padding": "2px 8px", "borderRadius": "10px",
        })

    return html.Table(
        style={"width": "100%", "borderCollapse": "collapse", "fontSize": "12px"},
        children=[
            html.Thead(html.Tr([
                html.Th(c, style={
                    "padding": "8px 12px", "color": MUTED, "fontWeight": "600",
                    "fontSize": "11px", "textTransform": "uppercase",
                    "borderBottom": f"1px solid {BORDER}", "textAlign": "left",
                }) for c in cols
            ])),
            html.Tbody([
                html.Tr([
                    html.Td(
                        _label_pill(row[c]) if c == "prediction" else
                        f"{row[c]:.1f}%" if c == "confidence" else
                        f"{row[c]:.2f}" if isinstance(row.get(c), float) else str(row.get(c, "")),
                        style={"padding": "9px 12px", "borderBottom": f"1px solid {BG}"},
                    )
                    for c in cols
                ], style={"background": CARD if i % 2 == 0 else BG})
                for i, (_, row) in enumerate(latest.iterrows())
            ]),
        ],
    )


def model_not_ready_message(domain: str) -> html.Div:
    """Shown when model pkl file doesn't exist yet."""
    return html.Div(
        style={
            "background": AMBER, "border": f"1px solid {AMBER_DEEP}33",
            "borderLeft": f"4px solid {AMBER_DEEP}",
            "borderRadius": "10px", "padding": "14px 16px",
        },
        children=[
            html.P(f"⏳ {domain.title()} model not trained yet",
                   style={"fontWeight": "700", "fontSize": "13px",
                          "color": AMBER_DEEP, "margin": "0 0 4px"}),
            html.P("Run: py -3.10 -m apps.ml.train_models",
                   style={"fontSize": "12px", "color": AMBER_DEEP, "margin": "0",
                          "fontFamily": "monospace"}),
        ],
    )