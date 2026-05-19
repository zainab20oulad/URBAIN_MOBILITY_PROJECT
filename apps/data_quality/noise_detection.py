"""
noise_detection.py
──────────────────
Detects noise in MongoDB collections:
  - Statistical outliers (IQR method + Z-score)
  - Duplicate event IDs
  - Physically impossible values (negative speeds, occupancy > 1, etc.)
  - Schema violations (unexpected types, out-of-range categoricals)
  - Sensor anomalies (stuck sensors — same value repeated many times)
  - Inconsistent derived fields (e.g. label doesn't match its threshold)

ENSA-Tétouan | Pr. Imad Sassi | M126 | 2025-2026
"""

import os
import json
import logging
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from pymongo import MongoClient

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("noise_detection")

# ── Config ────────────────────────────────────────────────────────────────────
MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://admin:admin123@localhost:27017/urban_mobility"
    "?authSource=admin&directConnection=true",
)
DB_NAME = "urban_mobility"
SAMPLE_SIZE = 2000
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "ml", "results")

# IQR multiplier: values beyond Q1 - k*IQR or Q3 + k*IQR are outliers
IQR_K = 3.0
# Z-score threshold (for normally distributed features)
ZSCORE_THRESHOLD = 3.5
# Stuck sensor: if top 1 value accounts for >80% of rows → suspect
STUCK_SENSOR_THRESHOLD = 0.80

# ── Domain constraints: physically impossible values ──────────────────────────
DOMAIN_CONSTRAINTS: dict[str, list[dict]] = {
    "traffic_data": [
        {"field": "traffic_volume",  "min": 0,    "max": 10_000},
        {"field": "avg_speed_kmh",   "min": 0,    "max": 200},
        {"field": "jam_factor",      "min": 0,    "max": 10},
        {"field": "capacity",        "min": 1,    "max": 10_000},
    ],
    "bike_data": [
        {"field": "available_bikes", "min": 0,    "max": 500},
        {"field": "available_docks", "min": 0,    "max": 500},
        {"field": "capacity",        "min": 1,    "max": 500},
        {"field": "inflow_per_hour", "min": 0,    "max": 2_000},
        {"field": "outflow_per_hour","min": 0,    "max": 2_000},
        {"field": "availability_ratio", "min": 0, "max": 1},
        {"field": "lat",             "min": -90,  "max": 90},
        {"field": "lon",             "min": -180, "max": 180},
    ],
    "parking_data": [
        {"field": "capacity",        "min": 1,    "max": 5_000},
        {"field": "occupied_spaces", "min": 0,    "max": 5_000},
        {"field": "occupancy_rate",  "min": 0,    "max": 1},
        {"field": "lat",             "min": -90,  "max": 90},
        {"field": "lon",             "min": -180, "max": 180},
    ],
    "weather_data": [
        {"field": "temperature_celsius",  "min": -50, "max": 60},
        {"field": "humidity_percent",     "min": 0,   "max": 100},
        {"field": "wind_speed_kmh",       "min": 0,   "max": 300},
        {"field": "precip_mm_per_hour",   "min": 0,   "max": 200},
        {"field": "visibility_km",        "min": 0,   "max": 100},
    ],
}

# Label consistency rules
LABEL_RULES = {
    "traffic_data":  {"field": "jam_factor",      "threshold": 0.7,  "pos_label": "congestionné", "neg_label": "fluide",     "op": ">="},
    "bike_data":     {"field": "availability_ratio","threshold": 0.2,  "pos_label": "saturée",     "neg_label": "disponible", "op": "<="},
    "parking_data":  {"field": "occupancy_rate",   "threshold": 0.85, "pos_label": "saturé",       "neg_label": "disponible", "op": ">="},
}

# Valid categorical values
VALID_CATEGORICALS = {
    "traffic_data":  {"weather_condition": {"clear", "rain", "fog", "snow", "wind"}},
    "bike_data":     {"weather_condition": {"clear", "rain", "fog", "snow", "wind"}},
    "parking_data":  {"zone_type": {"residential", "commercial", "mixed", "industrial"}},
    "weather_data":  {"condition": {"clear", "rain", "fog", "snow", "wind"}},
    "incidents_data":{"severity": {"minor", "moderate", "severe"}, "nlp_severity": {"minor", "moderate", "severe"}},
}


# ── Connection ────────────────────────────────────────────────────────────────

def connect():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    log.info("Connected to MongoDB.")
    return client, client[DB_NAME]


def load_sample(db, coll_name: str, fields: list[str]) -> pd.DataFrame:
    projection = {f: 1 for f in fields}
    projection["_id"] = 0
    docs = list(db[coll_name].find({}, projection).limit(SAMPLE_SIZE))
    return pd.DataFrame(docs) if docs else pd.DataFrame()


# ── 1. Duplicate event IDs ────────────────────────────────────────────────────

def check_duplicates(db) -> dict:
    """Counts duplicate event_id values in each collection."""
    colls = list(DOMAIN_CONSTRAINTS.keys()) + ["incidents_data"]
    results = {}
    for coll in colls:
        count = db[coll].count_documents({})
        if count == 0:
            results[coll] = {"status": "no_data"}
            continue

        pipeline = [
            {"$group": {"_id": "$event_id", "cnt": {"$sum": 1}}},
            {"$match": {"cnt": {"$gt": 1}}},
            {"$count": "duplicate_groups"},
        ]
        agg = list(db[coll].aggregate(pipeline))
        dup_groups = agg[0]["duplicate_groups"] if agg else 0
        dup_rate = round(dup_groups / count * 100, 3)

        status = "ok" if dup_groups == 0 else ("warning" if dup_rate < 1 else "critical")
        results[coll] = {
            "total_docs": count,
            "duplicate_event_id_groups": dup_groups,
            "duplicate_rate_pct": dup_rate,
            "status": status,
        }
        log.info(f"  {coll:<25} dup_groups={dup_groups}  rate={dup_rate}%  [{status}]")
    return results


# ── 2. Domain constraint violations ──────────────────────────────────────────

def check_domain_constraints(db) -> dict:
    """Detects records with physically impossible field values."""
    results = {}
    for coll, constraints in DOMAIN_CONSTRAINTS.items():
        fields = [c["field"] for c in constraints]
        df = load_sample(db, coll, fields)
        if df.empty:
            results[coll] = {"status": "no_data"}
            continue

        violations = {}
        for c in constraints:
            f = c["field"]
            if f not in df.columns:
                continue
            col = pd.to_numeric(df[f], errors="coerce")
            below = int((col < c["min"]).sum())
            above = int((col > c["max"]).sum())
            null  = int(col.isna().sum())
            total = len(col)
            v_count = below + above
            vio_pct = round(v_count / total * 100, 2)
            if v_count > 0 or null > 0:
                violations[f] = {
                    "below_min": below,
                    "above_max": above,
                    "null":      null,
                    "violation_pct": vio_pct,
                    "allowed_range": [c["min"], c["max"]],
                    "status": "critical" if vio_pct > 5 else "warning",
                }

        status = "ok" if not violations else "violations_found"
        results[coll] = {
            "sampled": len(df),
            "violations": violations,
            "total_violation_fields": len(violations),
            "status": status,
        }
        log.info(
            f"  {coll:<25} violation fields: {len(violations)}  [{status}]"
        )
    return results


# ── 3. Statistical outlier detection (IQR + Z-score) ─────────────────────────

def check_outliers(db) -> dict:
    """
    IQR method: flag records beyond Q1 - k*IQR or Q3 + k*IQR.
    Z-score: flag records with |z| > threshold.
    """
    numeric_features = {
        "traffic_data":  ["traffic_volume", "avg_speed_kmh", "jam_factor"],
        "bike_data":     ["available_bikes", "inflow_per_hour", "outflow_per_hour"],
        "parking_data":  ["occupancy_rate", "occupied_spaces"],
        "weather_data":  ["temperature_celsius", "humidity_percent", "wind_speed_kmh"],
    }
    results = {}
    for coll, features in numeric_features.items():
        df = load_sample(db, coll, features)
        if df.empty:
            results[coll] = {"status": "no_data"}
            continue

        feature_results = {}
        for feat in features:
            if feat not in df.columns:
                continue
            s = pd.to_numeric(df[feat], errors="coerce").dropna()
            if len(s) < 10:
                continue

            # IQR
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            lower, upper = q1 - IQR_K * iqr, q3 + IQR_K * iqr
            iqr_outliers = int(((s < lower) | (s > upper)).sum())

            # Z-score
            z = np.abs((s - s.mean()) / s.std())
            z_outliers = int((z > ZSCORE_THRESHOLD).sum())

            outlier_pct = round(max(iqr_outliers, z_outliers) / len(s) * 100, 2)
            feature_results[feat] = {
                "iqr_outliers": iqr_outliers,
                "zscore_outliers": z_outliers,
                "outlier_pct": outlier_pct,
                "iqr_bounds": [round(lower, 2), round(upper, 2)],
                "status": "ok" if outlier_pct < 1 else ("warning" if outlier_pct < 5 else "critical"),
            }

        n_flagged = sum(1 for v in feature_results.values() if v["status"] != "ok")
        results[coll] = {
            "sampled": len(df),
            "features": feature_results,
            "flagged_features": n_flagged,
            "status": "ok" if n_flagged == 0 else "outliers_detected",
        }
        log.info(f"  {coll:<25} flagged features: {n_flagged}  [{results[coll]['status']}]")
    return results


# ── 4. Stuck sensor detection ─────────────────────────────────────────────────

def check_stuck_sensors(db) -> dict:
    """
    If a numeric field has the same value for >80% of rows, the sensor
    might be stuck (broken / not updating).
    """
    features_to_check = {
        "traffic_data":  ["traffic_volume", "avg_speed_kmh"],
        "bike_data":     ["available_bikes", "inflow_per_hour"],
        "parking_data":  ["occupied_spaces", "occupancy_rate"],
        "weather_data":  ["temperature_celsius", "wind_speed_kmh"],
    }
    results = {}
    for coll, features in features_to_check.items():
        df = load_sample(db, coll, features)
        if df.empty:
            results[coll] = {"status": "no_data"}
            continue

        stuck = {}
        for feat in features:
            if feat not in df.columns:
                continue
            s = df[feat].dropna()
            if len(s) == 0:
                continue
            top_val_pct = s.value_counts(normalize=True).iloc[0]
            if top_val_pct > STUCK_SENSOR_THRESHOLD:
                stuck[feat] = {
                    "dominant_value": float(s.value_counts().index[0]),
                    "occurrence_pct": round(top_val_pct * 100, 1),
                    "status": "stuck",
                }

        results[coll] = {
            "stuck_fields": stuck,
            "status": "stuck_sensor_detected" if stuck else "ok",
        }
        if stuck:
            log.warning(f"  {coll:<25} stuck fields: {list(stuck.keys())}")
        else:
            log.info(f"  {coll:<25} no stuck sensors")
    return results


# ── 5. Categorical schema violations ─────────────────────────────────────────

def check_categorical_validity(db) -> dict:
    """Checks that categorical fields contain only expected values."""
    results = {}
    for coll, fields in VALID_CATEGORICALS.items():
        field_list = list(fields.keys())
        df = load_sample(db, coll, field_list)
        if df.empty:
            results[coll] = {"status": "no_data"}
            continue

        field_results = {}
        for field, valid_set in fields.items():
            if field not in df.columns:
                field_results[field] = {"status": "missing_column"}
                continue
            found = set(df[field].dropna().unique())
            invalid = found - valid_set
            invalid_count = int(df[field].isin(invalid).sum()) if invalid else 0
            field_results[field] = {
                "found_values": sorted(found),
                "invalid_values": sorted(invalid),
                "invalid_count": invalid_count,
                "status": "ok" if not invalid else "invalid_values",
            }

        any_invalid = any(v["status"] == "invalid_values" for v in field_results.values())
        results[coll] = {
            "fields": field_results,
            "status": "violations_found" if any_invalid else "ok",
        }
        log.info(f"  {coll:<25} categorical validity: [{results[coll]['status']}]")
    return results


# ── 6. Label consistency ──────────────────────────────────────────────────────

def check_label_consistency(db) -> dict:
    """
    Verifies that labels match their derivation rule.
    e.g. jam_factor >= 0.7 should always → label='congestionné'
    """
    results = {}
    for coll, rule in LABEL_RULES.items():
        df = load_sample(db, coll, [rule["field"], "label"])
        if df.empty or rule["field"] not in df.columns or "label" not in df.columns:
            results[coll] = {"status": "no_data"}
            continue

        df = df.dropna(subset=[rule["field"], "label"])
        df[rule["field"]] = pd.to_numeric(df[rule["field"]], errors="coerce")
        df = df.dropna(subset=[rule["field"]])

        if rule["op"] == ">=":
            expected = np.where(
                df[rule["field"]] >= rule["threshold"],
                rule["pos_label"], rule["neg_label"]
            )
        else:  # <=
            expected = np.where(
                df[rule["field"]] <= rule["threshold"],
                rule["pos_label"], rule["neg_label"]
            )

        mismatches = int((df["label"].values != expected).sum())
        mismatch_pct = round(mismatches / len(df) * 100, 2)

        status = "ok" if mismatch_pct < 1 else ("warning" if mismatch_pct < 5 else "critical")
        results[coll] = {
            "checked": len(df),
            "mismatches": mismatches,
            "mismatch_pct": mismatch_pct,
            "rule": f"label={rule['pos_label']} when {rule['field']} {rule['op']} {rule['threshold']}",
            "status": status,
        }
        log.info(
            f"  {coll:<25} label mismatches: {mismatches} ({mismatch_pct}%)  [{status}]"
        )
    return results


# ── Summary ───────────────────────────────────────────────────────────────────

def summarize(report: dict) -> dict:
    issues = []

    for coll, v in report.get("duplicates", {}).items():
        if v.get("status") not in ("ok", "no_data"):
            issues.append(f"[DUPLICATE] {coll}: {v.get('duplicate_event_id_groups')} dup groups")

    for coll, v in report.get("domain_constraints", {}).items():
        if v.get("status") == "violations_found":
            fields = list(v.get("violations", {}).keys())
            issues.append(f"[CONSTRAINT] {coll}: violations in {fields}")

    for coll, v in report.get("outliers", {}).items():
        if v.get("status") == "outliers_detected":
            issues.append(f"[OUTLIER] {coll}: {v.get('flagged_features')} flagged features")

    for coll, v in report.get("stuck_sensors", {}).items():
        if v.get("status") == "stuck_sensor_detected":
            issues.append(f"[STUCK_SENSOR] {coll}: {list(v.get('stuck_fields', {}).keys())}")

    for coll, v in report.get("categorical_validity", {}).items():
        if v.get("status") == "violations_found":
            issues.append(f"[CATEGORICAL] {coll}: invalid categorical values")

    for coll, v in report.get("label_consistency", {}).items():
        if v.get("status") not in ("ok", "no_data"):
            issues.append(f"[LABEL] {coll}: {v.get('mismatch_pct')}% label mismatches")

    return {
        "overall": "PASS" if not issues else "FAIL",
        "issue_count": len(issues),
        "issues": issues,
    }


def save_report(report: dict) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, "noise_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    log.info(f"Report saved → {path}")
    return path


# ── Main ──────────────────────────────────────────────────────────────────────

def run() -> dict:
    client, db = connect()
    try:
        log.info("── 1. Duplicate event IDs ────────────────────────────")
        duplicates = check_duplicates(db)

        log.info("── 2. Domain constraint violations ───────────────────")
        constraints = check_domain_constraints(db)

        log.info("── 3. Statistical outliers ───────────────────────────")
        outliers = check_outliers(db)

        log.info("── 4. Stuck sensors ──────────────────────────────────")
        stuck = check_stuck_sensors(db)

        log.info("── 5. Categorical schema violations ──────────────────")
        categorical = check_categorical_validity(db)

        log.info("── 6. Label consistency ──────────────────────────────")
        label_cons = check_label_consistency(db)

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "duplicates": duplicates,
            "domain_constraints": constraints,
            "outliers": outliers,
            "stuck_sensors": stuck,
            "categorical_validity": categorical,
            "label_consistency": label_cons,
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