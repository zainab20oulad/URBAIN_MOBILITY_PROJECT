"""
completeness_check.py
─────────────────────
Checks data completeness across all MongoDB collections:
  - Missing / null fields
  - Empty collections
  - Temporal gaps in streaming data
  - Feature coverage required by ML models

ENSA-Tétouan | Pr. Imad Sassi | M126 | 2025-2026
"""

import os
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd
from pymongo import MongoClient

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("completeness_check")

# ── MongoDB connection ────────────────────────────────────────────────────────
MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://admin:admin123@localhost:27017/urban_mobility"
    "?authSource=admin&directConnection=true",
)
DB_NAME = "urban_mobility"

# ── Required fields per collection (for ML + pipeline correctness) ────────────
REQUIRED_FIELDS: dict[str, list[str]] = {
    "traffic_data": [
        "event_id", "zone_id", "timestamp", "traffic_volume",
        "avg_speed_kmh", "jam_factor", "capacity", "label",
        "weather_condition", "incident_active",
    ],
    "bike_data": [
        "event_id", "station_id", "timestamp", "capacity",
        "available_bikes", "available_docks", "inflow_per_hour",
        "outflow_per_hour", "station_zone", "lat", "lon",
        "availability_ratio", "label",
    ],
    "parking_data": [
        "event_id", "zone_id", "timestamp", "zone_type",
        "capacity", "occupied_spaces", "occupancy_rate",
        "lat", "lon", "label",
    ],
    "weather_data": [
        "event_id", "city", "timestamp", "temperature_celsius",
        "humidity_percent", "wind_speed_kmh", "condition",
        "precip_mm_per_hour", "visibility_km",
    ],
    "incidents_data": [
        "event_id", "incident_id", "zone_id", "road_id",
        "incident_type", "severity", "nlp_severity",
        "description", "processed_at",
    ]
   
}

# ML features that MUST be non-null for training to succeed
ML_CRITICAL_FEATURES: dict[str, list[str]] = {
    "traffic_data": [
        "traffic_volume", "avg_speed_kmh", "capacity", "zone_id", "label",
    ],
    "bike_data": [
        "inflow_per_hour", "outflow_per_hour", "capacity",
        "station_zone", "label",
    ],
    "parking_data": ["capacity", "zone_type", "occupancy_rate", "label"],
}

# Minimum document counts to consider a collection usable for ML
MIN_DOCS_FOR_ML = {"traffic_data": 500, "bike_data": 500, "parking_data": 200}

# Maximum tolerated gap between consecutive records (minutes)
MAX_GAP_MINUTES = 10

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "ml", "results")

# ─────────────────────────────────────────────────────────────────────────────


def connect() -> tuple[MongoClient, Any]:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    log.info("Connected to MongoDB.")
    return client, client[DB_NAME]


# ── 1. Collection existence & size ───────────────────────────────────────────

def check_collection_counts(db) -> dict:
    """Returns count per collection and flags empty ones."""
    results = {}
    for coll_name in REQUIRED_FIELDS:
        count = db[coll_name].count_documents({})
        min_required = MIN_DOCS_FOR_ML.get(coll_name, 0)
        status = "ok" if count >= max(min_required, 1) else (
            "empty" if count == 0 else "insufficient"
        )
        results[coll_name] = {
            "count": count,
            "min_required": min_required,
            "status": status,
        }
        log.info(f"  {coll_name:<25} {count:>6} docs  [{status}]")
    return results


# ── 2. Field completeness ─────────────────────────────────────────────────────

def check_field_completeness(db, sample_size: int = 1000) -> dict:
    """
    For each collection, computes the % of documents where each required
    field is present and non-null.
    """
    results = {}
    for coll_name, fields in REQUIRED_FIELDS.items():
        count = db[coll_name].count_documents({})
        if count == 0:
            results[coll_name] = {"skipped": True, "reason": "empty collection"}
            continue

        sample = list(
            db[coll_name].find({}, {"_id": 0}).limit(sample_size)
        )
        df = pd.DataFrame(sample)
        field_stats = {}

        for field in fields:
            if field not in df.columns:
                field_stats[field] = {
                    "present_pct": 0.0,
                    "null_pct": 100.0,
                    "status": "missing_column",
                }
            else:
                present = df[field].notna().sum()
                pct = round(present / len(df) * 100, 2)
                field_stats[field] = {
                    "present_pct": pct,
                    "null_pct": round(100 - pct, 2),
                    "status": "ok" if pct >= 95 else (
                        "warning" if pct >= 80 else "critical"
                    ),
                }

        # ML-critical fields get an extra flag
        if coll_name in ML_CRITICAL_FEATURES:
            for f in ML_CRITICAL_FEATURES[coll_name]:
                if f in field_stats:
                    field_stats[f]["ml_critical"] = True

        results[coll_name] = {
            "sampled": len(df),
            "fields": field_stats,
            "completeness_score": round(
                sum(v["present_pct"] for v in field_stats.values()) / len(fields), 2
            ),
        }
        log.info(
            f"  {coll_name:<25} completeness score: "
            f"{results[coll_name]['completeness_score']}%"
        )
    return results


# ── 3. Temporal gap detection ─────────────────────────────────────────────────

def check_temporal_gaps(db, window_minutes: int = 60) -> dict:
    """
    Looks at the last `window_minutes` of data in streaming collections
    and reports any gap > MAX_GAP_MINUTES.
    """
    streaming_colls = ["traffic_data", "bike_data", "parking_data", "weather_data"]
    results = {}
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)

    for coll_name in streaming_colls:
        docs = list(
            db[coll_name]
            .find(
                {"kafka_timestamp": {"$gte": cutoff}},
                {"kafka_timestamp": 1, "_id": 0},
            )
            .sort("kafka_timestamp", 1)
        )
        if len(docs) < 2:
            results[coll_name] = {
                "status": "insufficient_data",
                "doc_count_in_window": len(docs),
            }
            continue

        timestamps = [d["kafka_timestamp"] for d in docs]
        gaps = [
            (timestamps[i + 1] - timestamps[i]).total_seconds() / 60
            for i in range(len(timestamps) - 1)
        ]
        max_gap = round(max(gaps), 2)
        large_gaps = [g for g in gaps if g > MAX_GAP_MINUTES]

        results[coll_name] = {
            "doc_count_in_window": len(docs),
            "max_gap_minutes": max_gap,
            "gaps_above_threshold": len(large_gaps),
            "threshold_minutes": MAX_GAP_MINUTES,
            "status": "ok" if not large_gaps else "gap_detected",
        }
        log.info(
            f"  {coll_name:<25} max gap: {max_gap} min  "
            f"gaps>{MAX_GAP_MINUTES}min: {len(large_gaps)}"
        )
    return results


# ── 4. Label distribution (class balance check) ───────────────────────────────

def check_label_distribution(db) -> dict:
    """
    Verifies that both classes exist in labelled collections.
    Imbalanced labels could hurt ML training.
    """
    label_colls = {
        "traffic_data":  ("label", ["fluide", "congestionné"]),
        "bike_data":     ("label", ["disponible", "saturée"]),
        "parking_data":  ("label", ["disponible", "saturé"]),
    }
    results = {}
    for coll_name, (label_field, expected_classes) in label_colls.items():
        pipeline = [{"$group": {"_id": f"${label_field}", "count": {"$sum": 1}}}]
        agg = list(db[coll_name].aggregate(pipeline))
        dist = {d["_id"]: d["count"] for d in agg}
        total = sum(dist.values())

        balance = {}
        for cls in expected_classes:
            cnt = dist.get(cls, 0)
            balance[cls] = {
                "count": cnt,
                "pct": round(cnt / total * 100, 2) if total > 0 else 0,
            }

        # Imbalance: minority class < 15%
        min_pct = min((v["pct"] for v in balance.values()), default=0)
        status = "ok" if min_pct >= 15 else "imbalanced"
        missing = [cls for cls in expected_classes if dist.get(cls, 0) == 0]

        results[coll_name] = {
            "distribution": balance,
            "total": total,
            "min_class_pct": min_pct,
            "missing_classes": missing,
            "status": "missing_class" if missing else status,
        }
        log.info(f"  {coll_name:<25} dist: {dist}  [{status}]")
    return results


# ── 5. Recency check ──────────────────────────────────────────────────────────

def check_recency(db, max_age_minutes: int = 15) -> dict:
    """Checks that each streaming collection received data recently."""
    streaming_colls = ["traffic_data", "bike_data", "parking_data", "weather_data"]
    results = {}
    now = datetime.now(timezone.utc)

    for coll_name in streaming_colls:
        last = db[coll_name].find_one(
            {}, {"kafka_timestamp": 1, "_id": 0},
            sort=[("kafka_timestamp", -1)],
        )
        if not last or "kafka_timestamp" not in last:
            results[coll_name] = {"status": "no_data", "age_minutes": None}
            continue

        age = (now - last["kafka_timestamp"].replace(tzinfo=timezone.utc)).total_seconds() / 60
        age = round(age, 1)
        status = "ok" if age <= max_age_minutes else "stale"
        results[coll_name] = {
            "last_record": last["kafka_timestamp"].isoformat(),
            "age_minutes": age,
            "max_age_minutes": max_age_minutes,
            "status": status,
        }
        log.info(f"  {coll_name:<25} last record: {age} min ago  [{status}]")
    return results


# ── Summary & export ──────────────────────────────────────────────────────────

def summarize(report: dict) -> dict:
    counts = report["collection_counts"]
    fields = report["field_completeness"]
    labels = report["label_distribution"]
    recency = report["recency"]

    issues = []

    for c, v in counts.items():
        if v["status"] != "ok":
            issues.append(f"[COUNT] {c}: {v['status']} ({v['count']} docs)")

    for c, v in fields.items():
        if "fields" not in v:
            continue
        for f, s in v["fields"].items():
            if s["status"] in ("critical", "missing_column"):
                issues.append(f"[FIELD] {c}.{f}: {s['status']} ({s.get('present_pct', 0)}%)")

    for c, v in labels.items():
        if v["status"] != "ok":
            issues.append(f"[LABEL] {c}: {v['status']}")

    for c, v in recency.items():
        if v["status"] != "ok":
            issues.append(f"[RECENCY] {c}: {v['status']}")

    overall = "PASS" if not issues else "FAIL"
    return {"overall": overall, "issue_count": len(issues), "issues": issues}


def save_report(report: dict) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, "completeness_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    log.info(f"Report saved → {path}")
    return path


# ── Main ──────────────────────────────────────────────────────────────────────

def run() -> dict:
    client, db = connect()
    try:
        log.info("── 1. Collection counts ──────────────────────────────")
        counts = check_collection_counts(db)

        log.info("── 2. Field completeness ─────────────────────────────")
        fields = check_field_completeness(db)

        log.info("── 3. Temporal gaps ──────────────────────────────────")
        gaps = check_temporal_gaps(db)

        log.info("── 4. Label distribution ─────────────────────────────")
        labels = check_label_distribution(db)

        log.info("── 5. Recency ────────────────────────────────────────")
        recency = check_recency(db)

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "collection_counts": counts,
            "field_completeness": fields,
            "temporal_gaps": gaps,
            "label_distribution": labels,
            "recency": recency,
        }
        report["summary"] = summarize(report)

        log.info("── Summary ───────────────────────────────────────────")
        s = report["summary"]
        log.info(f"  Overall: {s['overall']}  |  Issues: {s['issue_count']}")
        for issue in s["issues"]:
            log.warning(f"  ⚠  {issue}")

        save_report(report)
        return report

    finally:
        client.close()


if __name__ == "__main__":
    run()