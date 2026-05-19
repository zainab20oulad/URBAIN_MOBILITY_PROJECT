"""
pages/db.py — shared MongoDB connection for all dashboard pages
"""
import os
from pymongo import MongoClient
import pandas as pd


def get_db():
    user    = os.getenv("MONGO_USERNAME", "admin")
    pwd     = os.getenv("MONGO_PASSWORD", "admin123")
    port    = os.getenv("MONGO_PORT", "27017")
    db_name = os.getenv("MONGO_DB_NAME", "urban_mobility")
    uri = (
        f"mongodb://{user}:{pwd}@localhost:{port}/{db_name}"
        f"?authSource=admin&directConnection=true"
    )
    client = MongoClient(uri, serverSelectionTimeoutMS=3000)
    return client[db_name]


def load(collection: str, limit: int = 5000) -> pd.DataFrame:
    try:
        db   = get_db()
        docs = list(db[collection].find({}, {"_id": 0}).sort("timestamp", -1).limit(limit))
        print(f"[db] {collection}: {len(docs)} docs loaded")
        if not docs:
            return pd.DataFrame()
        return pd.DataFrame(docs)
    except Exception as e:
        print(f"[db] Failed to load {collection}: {e}")
        return pd.DataFrame()


# ── Shared theme colors ───────────────────────────────────────────────────────
PURPLE        = "#7c4dab"
LAVENDER      = "#e8e0f7"
LAVENDER_MID  = "#c9b8ef"
LAVENDER_DEEP = "#9b7fd4"
PINK          = "#f7e0ef"
PINK_MID      = "#e8a8cc"
PINK_DEEP     = "#c96fa3"
BG            = "#fdf6fb"
CARD          = "#ffffff"
TEXT          = "#3d2a52"
MUTED         = "#9b87b0"
BORDER        = "#ede0f5"
GREEN         = "#b5e8d5"
GREEN_DEEP    = "#2d9e72"
AMBER         = "#fce8c8"
AMBER_DEEP    = "#c97a1a"
RED           = "#fcd5d5"
RED_DEEP      = "#d44a4a"

CARD_STYLE = {
    "background": CARD,
    "border": f"1px solid {BORDER}",
    "borderRadius": "16px",
    "padding": "20px",
    "marginBottom": "16px",
}


def label_pill(label: str) -> dict:
    """Return inline style dict for a label badge."""
    colors = {
        "congestionné": (RED,   RED_DEEP),
        "fluide":       (GREEN, GREEN_DEEP),
        "saturée":      (AMBER, AMBER_DEEP),
        "saturé":       (AMBER, AMBER_DEEP),
        "disponible":   (GREEN, GREEN_DEEP),
    }
    bg, fg = colors.get(label, (LAVENDER, PURPLE))
    return {
        "background":   bg,
        "color":        fg,
        "fontSize":     "11px",
        "fontWeight":   "700",
        "padding":      "3px 10px",
        "borderRadius": "12px",
        "display":      "inline-block",
    }