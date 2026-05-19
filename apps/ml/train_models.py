"""

Trains 3 models per domain (9 total):
  - Traffic  : Random Forest, Logistic Regression, XGBoost → label: congestionné / fluide
  - Bikes    : Random Forest, Logistic Regression, XGBoost → label: saturée / disponible
  - Parking  : Random Forest, Logistic Regression, XGBoost → label: saturé / disponible

Data source: MongoDB raw collections joined with weather_data in pandas.
Works in all 3 Docker modes (local, pseudo, distributed).

Run: py -3.10 -m apps.ml.train_models
 or: python apps/ml/train_models.py
"""

import os
import json
import logging
import warnings
import pickle
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from pymongo import MongoClient

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, classification_report, confusion_matrix
)

try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    warnings.warn("XGBoost not installed. Run: pip install xgboost")

warnings.filterwarnings("ignore")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# ── Output directory ──────────────────────────────────────────────────────────
MODEL_DIR = Path("apps/ml/models")
MODEL_DIR.mkdir(parents=True, exist_ok=True)

RESULTS_DIR = Path("apps/ml/results")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ── MongoDB connection ────────────────────────────────────────────────────────
def get_mongo_client() -> MongoClient:
    user    = os.getenv("MONGO_USERNAME", "admin")
    pwd     = os.getenv("MONGO_PASSWORD", "admin123")
    port    = os.getenv("MONGO_PORT", "27017")
    db_name = os.getenv("MONGO_DB_NAME", "urban_mobility")

    # Always connect via localhost from Windows
    uri = f"mongodb://{user}:{pwd}@localhost:{port}/{db_name}?authSource=admin&directConnection=true"
    logger.info(f"Connecting to MongoDB at localhost:{port}...")
    return MongoClient(uri)


def _can_reach(host: str, port: int = 27017) -> bool:
    import socket
    try:
        socket.setdefaulttimeout(2)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((host, port))
        s.close()
        return True
    except Exception:
        return False


def load_collection(db, collection_name: str) -> pd.DataFrame:
    docs = list(db[collection_name].find({}, {"_id": 0}))
    if not docs:
        logger.warning(f"Collection {collection_name} is empty!")
        return pd.DataFrame()
    df = pd.DataFrame(docs)
    logger.info(f"Loaded {len(df)} rows from {collection_name}")
    return df


# ── Weather join ──────────────────────────────────────────────────────────────
def join_weather(df: pd.DataFrame, weather_df: pd.DataFrame, ts_col: str = "timestamp") -> pd.DataFrame:
    """Join domain dataframe with weather on nearest timestamp."""
    if weather_df.empty:
        logger.warning("Weather data empty — skipping weather join")
        return df

    df = df.copy()
    weather_df = weather_df.copy()

    df["_ts"] = pd.to_datetime(df[ts_col], errors="coerce")
    weather_df["_ts"] = pd.to_datetime(weather_df["timestamp"], errors="coerce")

    weather_cols = ["_ts", "temperature_celsius", "humidity_percent",
                    "wind_speed_kmh", "precip_mm_per_hour", "visibility_km"]
    weather_slim = weather_df[weather_cols].dropna().sort_values("_ts")

    merged = pd.merge_asof(
        df.sort_values("_ts"),
        weather_slim,
        on="_ts",
        direction="nearest",
        tolerance=pd.Timedelta("30min")
    )

    merged.drop(columns=["_ts"], inplace=True)
    logger.info(f"After weather join: {len(merged)} rows")
    return merged


# ── Model evaluation ──────────────────────────────────────────────────────────
def evaluate_model(name: str, model, X_test, y_test, label_encoder) -> dict:
    y_pred = model.predict(X_test)
    y_pred_labels = label_encoder.inverse_transform(y_pred)
    y_test_labels = label_encoder.inverse_transform(y_test)

    acc  = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, average="weighted", zero_division=0)
    rec  = recall_score(y_test, y_pred, average="weighted", zero_division=0)
    f1   = f1_score(y_test, y_pred, average="weighted", zero_division=0)

    logger.info(f"  [{name}] Accuracy={acc:.4f} Precision={prec:.4f} Recall={rec:.4f} F1={f1:.4f}")

    return {
        "model":     name,
        "accuracy":  round(acc,  4),
        "precision": round(prec, 4),
        "recall":    round(rec,  4),
        "f1_score":  round(f1,   4),
        "report":    classification_report(y_test_labels, y_pred_labels),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist()
    }


def save_model(model, scaler, label_encoder, feature_cols, domain: str, model_name: str):
    path = MODEL_DIR / f"{domain}_{model_name}.pkl"
    with open(path, "wb") as f:
        pickle.dump({
            "model":         model,
            "scaler":        scaler,
            "label_encoder": label_encoder,
            "feature_cols":  feature_cols,
            "trained_at":    datetime.now().isoformat()
        }, f)
    logger.info(f"  Saved model → {path}")


def train_domain(domain: str, df: pd.DataFrame, feature_cols: list, label_col: str) -> list:
    """Train 3 models for one domain. Returns list of result dicts."""
    logger.info(f"\n{'='*60}")
    logger.info(f"  Training domain: {domain.upper()}")
    logger.info(f"  Rows: {len(df)} | Features: {feature_cols}")
    logger.info(f"{'='*60}")

    # Drop rows with missing values in feature cols or label
    df = df[feature_cols + [label_col]].dropna()

    if len(df) < 50:
        logger.error(f"Not enough data for {domain}: {len(df)} rows. Need at least 50.")
        return []

    # Encode categorical features
    df = df.copy()
    encoders = {}
    for col in feature_cols:
        if df[col].dtype == object:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))
            encoders[col] = le

    # Encode label
    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df[label_col].astype(str))
    X = df[feature_cols]

    logger.info(f"  Label distribution: {dict(zip(label_encoder.classes_, np.bincount(y)))}")

    # Check class balance
    if len(np.unique(y)) < 2:
        logger.error(f"Only 1 class found in {domain} labels — cannot train. Check your data.")
        return []

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )

    results = []

    # ── 1. Random Forest ──────────────────────────────────────────────────────
    logger.info("  Training Random Forest...")
    rf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    res = evaluate_model("RandomForest", rf, X_test, y_test, label_encoder)
    save_model(rf, scaler, label_encoder, feature_cols, domain, "random_forest")
    results.append(res)

    # ── 2. Logistic Regression ────────────────────────────────────────────────
    logger.info("  Training Logistic Regression...")
    lr = LogisticRegression(max_iter=1000, random_state=42)
    lr.fit(X_train, y_train)
    res = evaluate_model("LogisticRegression", lr, X_test, y_test, label_encoder)
    save_model(lr, scaler, label_encoder, feature_cols, domain, "logistic_regression")
    results.append(res)

    # ── 3. XGBoost ────────────────────────────────────────────────────────────
    if XGBOOST_AVAILABLE:
        logger.info("  Training XGBoost...")
        xgb = XGBClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            random_state=42,
            eval_metric="logloss",
            use_label_encoder=False
        )
        xgb.fit(X_train, y_train)
        res = evaluate_model("XGBoost", xgb, X_test, y_test, label_encoder)
        save_model(xgb, scaler, label_encoder, feature_cols, domain, "xgboost")
        results.append(res)
    else:
        logger.warning("  XGBoost not available — skipping.")

    # Save results JSON
    results_path = RESULTS_DIR / f"{domain}_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    logger.info(f"  Results saved → {results_path}")

    # Print comparison table
    logger.info(f"\n  {'Model':<22} {'Accuracy':>10} {'Precision':>10} {'Recall':>10} {'F1':>10}")
    logger.info(f"  {'-'*62}")
    best = max(results, key=lambda r: r["f1_score"])
    for r in results:
        marker = " ← BEST" if r["model"] == best["model"] else ""
        logger.info(
            f"  {r['model']:<22} {r['accuracy']:>10.4f} {r['precision']:>10.4f} "
            f"{r['recall']:>10.4f} {r['f1_score']:>10.4f}{marker}"
        )

    return results


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    logger.info("=" * 60)
    logger.info("  URBAN MOBILITY — ML Training Pipeline")
    logger.info(f"  Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # Connect to MongoDB
    client = get_mongo_client()
    db     = client[os.getenv("MONGO_DB_NAME", "urban_mobility")]

    # Load all collections
    traffic_df = load_collection(db, "traffic_data")
    bike_df    = load_collection(db, "bike_data")
    parking_df = load_collection(db, "parking_data")
    weather_df = load_collection(db, "weather_data")

    all_results = {}

    # ── TRAFFIC ───────────────────────────────────────────────────────────────
    if not traffic_df.empty:
        traffic_joined = join_weather(traffic_df, weather_df)
        traffic_features = [
            "traffic_volume", "avg_speed_kmh", "capacity", "zone_id",
            "temperature_celsius", "humidity_percent", "wind_speed_kmh",
            "precip_mm_per_hour", "visibility_km"
        ]
        # Keep only existing columns
        traffic_features = [c for c in traffic_features if c in traffic_joined.columns]
        res = train_domain("traffic", traffic_joined, traffic_features, "label")
        all_results["traffic"] = res
    else:
        logger.error("traffic_data is empty — skipping traffic models")

    # ── BIKES ─────────────────────────────────────────────────────────────────
    if not bike_df.empty:
        bike_joined = join_weather(bike_df, weather_df)


        # Use inflow/outflow as proxy features since available_bikes is broken
        bike_features = [
            "inflow_per_hour", "outflow_per_hour", "capacity",
            "station_zone",
            "temperature_celsius", "humidity_percent", "wind_speed_kmh",
            "precip_mm_per_hour", "visibility_km"
        ]
        bike_features = [c for c in bike_features if c in bike_joined.columns]
        res = train_domain("bikes", bike_joined, bike_features, "label")
        all_results["bikes"] = res
    else:
        logger.error("bike_data is empty — skipping bike models")

    # ── PARKING ───────────────────────────────────────────────────────────────
    if not parking_df.empty:
        parking_joined = join_weather(parking_df, weather_df)
        parking_features = [
            "capacity", "zone_type",
            "temperature_celsius", "humidity_percent", "wind_speed_kmh",
            "precip_mm_per_hour", "visibility_km"
        ]
        parking_features = [c for c in parking_features if c in parking_joined.columns]
        res = train_domain("parking", parking_joined, parking_features, "label")
        all_results["parking"] = res
    else:
        logger.error("parking_data is empty — skipping parking models")

    # ── Final summary ─────────────────────────────────────────────────────────
    logger.info("\n" + "=" * 60)
    logger.info("  TRAINING COMPLETE — FINAL SUMMARY")
    logger.info("=" * 60)

    for domain, results in all_results.items():
        if not results:
            continue
        best = max(results, key=lambda r: r["f1_score"])
        logger.info(f"  {domain.upper():10} → Best model: {best['model']} (F1={best['f1_score']:.4f})")

    logger.info("\n  Models saved in: apps/ml/models/")
    logger.info("  Results saved in: apps/ml/results/")
    logger.info(f"  Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    client.close()


if __name__ == "__main__":
    while True:
        try:
            main()
        except Exception as e:
            logger.exception(f"Training failed: {e}")

        logger.info("Sleeping 5 minutes before next training cycle...")
        time.sleep(300)