"""
bias_analysis.py
────────────────
Detects bias in data used for ML training:
  - Zone / spatial bias (are some zones over-represented?)
  - Temporal bias (time-of-day / day-of-week skew)
  - Label imbalance (class distribution per split)
  - Weather condition coverage (are rare conditions absent from training data?)
  - Feature distribution drift (are enriched collections statistically different
    from raw collections?)


"""

import os
import json
import logging
from datetime import datetime, timezone
from collections import Counter

import numpy as np
import pandas as pd
from pymongo import MongoClient

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("bias_analysis")

# ── Config ────────────────────────────────────────────────────────────────────
MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://admin:admin123@localhost:27017/urban_mobility"
    "?authSource=admin&directConnection=true",
)
DB_NAME = "urban_mobility"
SAMPLE_SIZE = 2000
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "ml", "results")

# Acceptable max deviation from uniform distribution (Chi-square-inspired)
ZONE_BIAS_THRESHOLD = 0.30   # >30% deviation from expected uniform → biased
LABEL_IMBALANCE_THRESHOLD = 0.15  # minority class < 15% → imbalanced

WEATHER_CONDITIONS = ["clear", "rain", "fog", "snow", "wind"]

# ── Connection ────────────────────────────────────────────────────────────────

def connect():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    log.info("Connected to MongoDB.")
    return client, client[DB_NAME]


# ── Helpers ───────────────────────────────────────────────────────────────────

def load_sample(db, coll_name: str, fields: list[str]) -> pd.DataFrame:
    projection = {f: 1 for f in fields}
    projection["_id"] = 0
    docs = list(db[coll_name].find({}, projection).limit(SAMPLE_SIZE))
    if not docs:
        return pd.DataFrame()
    df = pd.DataFrame(docs)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    return df


def gini(counts: list[int]) -> float:
    """Gini impurity — 0 = one zone dominates, high = uniform."""
    total = sum(counts)
    if total == 0:
        return 0.0
    probs = [c / total for c in counts]
    return round(1 - sum(p ** 2 for p in probs), 4)


def max_deviation_from_uniform(counts: list[int]) -> float:
    """Max relative deviation of any category from a uniform distribution."""
    total = sum(counts)
    if total == 0:
        return 0.0
    n = len(counts)
    expected = total / n
    return round(max(abs(c - expected) / expected for c in counts), 4)


# ── 1. Zone / spatial bias ─────────────────────────────────────────────────────

def check_zone_bias(db) -> dict:
    """
    Checks whether certain zones are over/under-represented in each collection.
    """
    checks = {
        "traffic_data":  "zone_id",
        "parking_data":  "zone_id",
        "bike_data":     "station_zone",
    }
    results = {}
    for coll, zone_field in checks.items():
        df = load_sample(db, coll, [zone_field, "label"])
        if df.empty:
            results[coll] = {"status": "no_data"}
            continue

        counts = df[zone_field].value_counts().to_dict()
        counts_list = list(counts.values())
        max_dev = max_deviation_from_uniform(counts_list)
        gini_score = gini(counts_list)

        # Per-zone label distribution
        zone_label = {}
        if "label" in df.columns:
            for zone, grp in df.groupby(zone_field):
                zone_label[str(zone)] = grp["label"].value_counts().to_dict()

        status = "biased" if max_dev > ZONE_BIAS_THRESHOLD else "ok"
        results[coll] = {
            "zone_counts": {str(k): v for k, v in counts.items()},
            "max_deviation_from_uniform": max_dev,
            "gini_score": gini_score,
            "zone_label_distribution": zone_label,
            "status": status,
        }
        log.info(f"  {coll:<25} zone bias: max_dev={max_dev}  gini={gini_score}  [{status}]")
    return results


# ── 2. Temporal bias ──────────────────────────────────────────────────────────

def check_temporal_bias(db) -> dict:
    """
    Detects time-of-day and day-of-week skew — if all data comes from
    the same hours, the model won't generalise to other periods.
    """
    colls = ["traffic_data", "bike_data", "parking_data"]
    results = {}
    for coll in colls:
        df = load_sample(db, coll, ["timestamp", "label"])
        if df.empty or "timestamp" not in df.columns:
            results[coll] = {"status": "no_data"}
            continue

        df = df.dropna(subset=["timestamp"])
        df["hour"] = df["timestamp"].dt.hour
        df["dow"]  = df["timestamp"].dt.dayofweek  # 0=Mon … 6=Sun

        hour_dist = df["hour"].value_counts().sort_index().to_dict()
        dow_dist  = df["dow"].value_counts().sort_index().to_dict()

        # Coverage: how many of 24 hours / 7 days appear in the data?
        hour_coverage = len(hour_dist) / 24
        dow_coverage  = len(dow_dist)  / 7

        # Deviation from uniform
        hour_dev = max_deviation_from_uniform(list(hour_dist.values()))
        dow_dev  = max_deviation_from_uniform(list(dow_dist.values()))

        # Label distribution by hour bucket (peak vs off-peak)
        peak_hours    = list(range(7, 10)) + list(range(17, 20))
        offpeak_hours = [h for h in range(24) if h not in peak_hours]

        peak_labels    = df[df["hour"].isin(peak_hours)]["label"].value_counts().to_dict() if "label" in df.columns else {}
        offpeak_labels = df[df["hour"].isin(offpeak_hours)]["label"].value_counts().to_dict() if "label" in df.columns else {}

        hour_bias_flag = hour_dev > ZONE_BIAS_THRESHOLD or hour_coverage < 0.5
        dow_bias_flag  = dow_dev  > ZONE_BIAS_THRESHOLD or dow_coverage  < 0.7
        status = "biased" if (hour_bias_flag or dow_bias_flag) else "ok"

        results[coll] = {
            "hour_distribution": {str(k): v for k, v in hour_dist.items()},
            "dow_distribution":  {str(k): v for k, v in dow_dist.items()},
            "hour_coverage_pct": round(hour_coverage * 100, 1),
            "dow_coverage_pct":  round(dow_coverage  * 100, 1),
            "hour_max_deviation": hour_dev,
            "dow_max_deviation":  dow_dev,
            "peak_label_dist":    peak_labels,
            "offpeak_label_dist": offpeak_labels,
            "status": status,
        }
        log.info(
            f"  {coll:<25} hour_cov={hour_coverage*100:.0f}%  "
            f"dow_cov={dow_coverage*100:.0f}%  [{status}]"
        )
    return results


# ── 3. Label imbalance ────────────────────────────────────────────────────────

def check_label_imbalance(db) -> dict:
    """
    Detailed label imbalance check — includes per-zone imbalance
    to catch localised problems.
    """
    label_colls = {
        "traffic_data":  ("label", "zone_id"),
        "bike_data":     ("label", "station_zone"),
        "parking_data":  ("label", "zone_id"),
    }
    results = {}
    for coll, (label_field, zone_field) in label_colls.items():
        df = load_sample(db, coll, [label_field, zone_field])
        if df.empty:
            results[coll] = {"status": "no_data"}
            continue

        global_dist = df[label_field].value_counts()
        total = len(df)
        global_pct = (global_dist / total * 100).round(2).to_dict()
        min_pct = min(global_pct.values()) if global_pct else 0

        # Per-zone imbalance
        zone_imbalance = {}
        for zone, grp in df.groupby(zone_field):
            dist = grp[label_field].value_counts().to_dict()
            zone_total = len(grp)
            zone_pct = {k: round(v / zone_total * 100, 1) for k, v in dist.items()}
            zone_min = min(zone_pct.values()) if zone_pct else 0
            zone_imbalance[str(zone)] = {
                "dist": dist,
                "pct": zone_pct,
                "status": "imbalanced" if zone_min < LABEL_IMBALANCE_THRESHOLD * 100 else "ok",
            }

        status = "imbalanced" if min_pct < LABEL_IMBALANCE_THRESHOLD * 100 else "ok"
        results[coll] = {
            "global_distribution": global_dist.to_dict(),
            "global_pct": global_pct,
            "minority_class_pct": min_pct,
            "threshold_pct": LABEL_IMBALANCE_THRESHOLD * 100,
            "zone_imbalance": zone_imbalance,
            "status": status,
        }
        log.info(f"  {coll:<25} minority class: {min_pct}%  [{status}]")
    return results


# ── 4. Weather condition coverage ─────────────────────────────────────────────

def check_weather_coverage(db) -> dict:
    """
    Checks whether all expected weather conditions appear in the data.
    A model trained only on 'clear' weather won't work during rain.
    """
    # Check in both raw data (weather_condition field) and weather_data collection
    results: dict = {}

    # From weather_data collection
    df_w = load_sample(db, "weather_data", ["condition"])
    if df_w.empty:
        results["weather_data"] = {"status": "no_data"}
    else:
        found = set(df_w["condition"].dropna().unique())
        missing = [c for c in WEATHER_CONDITIONS if c not in found]
        coverage_pct = round(len(found.intersection(WEATHER_CONDITIONS)) / len(WEATHER_CONDITIONS) * 100, 1)
        results["weather_data"] = {
            "found_conditions": sorted(found),
            "expected_conditions": WEATHER_CONDITIONS,
            "missing_conditions": missing,
            "coverage_pct": coverage_pct,
            "status": "ok" if not missing else "incomplete_coverage",
        }
        log.info(f"  weather_data conditions: {sorted(found)}  coverage={coverage_pct}%")

    # From traffic_data (weather_condition field joined during streaming)
    df_t = load_sample(db, "traffic_data", ["weather_condition"])
    if not df_t.empty and "weather_condition" in df_t.columns:
        found_t = set(df_t["weather_condition"].dropna().unique())
        missing_t = [c for c in WEATHER_CONDITIONS if c not in found_t]
        cov_t = round(len(found_t.intersection(WEATHER_CONDITIONS)) / len(WEATHER_CONDITIONS) * 100, 1)
        results["traffic_data_weather_field"] = {
            "found_conditions": sorted(found_t),
            "missing_conditions": missing_t,
            "coverage_pct": cov_t,
            "status": "ok" if not missing_t else "incomplete_coverage",
        }
        log.info(f"  traffic weather_condition: {sorted(found_t)}  coverage={cov_t}%")

    return results


# ── 5. Feature distribution stats (for drift awareness) ───────────────────────

def check_feature_distributions(db) -> dict:
    """
    Computes basic statistics (mean, std, min, max, p25, p75) for
    key numeric features per collection.
    Useful to detect if enriched data drifts from raw.
    """
    feature_map = {
        "traffic_data": ["traffic_volume", "avg_speed_kmh", "jam_factor", "capacity"],
        "bike_data":    ["available_bikes", "inflow_per_hour", "outflow_per_hour", "availability_ratio"],
        "parking_data": ["occupancy_rate", "capacity", "occupied_spaces"],
    }
    results = {}
    for coll, features in feature_map.items():
        df = load_sample(db, coll, features)
        if df.empty:
            results[coll] = {"status": "no_data"}
            continue

        stats = {}
        for feat in features:
            if feat not in df.columns:
                stats[feat] = {"status": "missing"}
                continue
            s = df[feat].dropna()
            if len(s) == 0:
                stats[feat] = {"status": "all_null"}
                continue
            stats[feat] = {
                "count": len(s),
                "mean":  round(float(s.mean()), 4),
                "std":   round(float(s.std()),  4),
                "min":   round(float(s.min()),  4),
                "p25":   round(float(s.quantile(0.25)), 4),
                "p75":   round(float(s.quantile(0.75)), 4),
                "max":   round(float(s.max()),  4),
            }
        results[coll] = {"features": stats}
        log.info(f"  {coll:<25} feature stats computed for {len(features)} features")
    return results


# ── 6. NLP severity distribution ─────────────────────────────────────────────

def check_nlp_bias(db) -> dict:
    """
    Checks whether the NLP model's predicted severities are reasonably
    distributed across minor / moderate / severe.
    """
    df = load_sample(db, "incidents_data", ["severity", "nlp_severity", "incident_type"])
    if df.empty:
        return {"status": "no_data"}

    orig_dist = df["severity"].value_counts().to_dict()    if "severity"     in df.columns else {}
    nlp_dist  = df["nlp_severity"].value_counts().to_dict() if "nlp_severity" in df.columns else {}
    type_dist = df["incident_type"].value_counts().to_dict() if "incident_type" in df.columns else {}

    # Agreement rate between original and NLP severity
    if "severity" in df.columns and "nlp_severity" in df.columns:
        agree = (df["severity"] == df["nlp_severity"]).sum()
        agreement_pct = round(agree / len(df) * 100, 2)
    else:
        agreement_pct = None

    log.info(f"  incidents_data  nlp_dist={nlp_dist}  agreement={agreement_pct}%")
    return {
        "original_severity_dist": orig_dist,
        "nlp_severity_dist": nlp_dist,
        "incident_type_dist": type_dist,
        "severity_agreement_pct": agreement_pct,
        "status": "ok" if agreement_pct is None or agreement_pct >= 70 else "low_agreement",
    }


# ── Summary ───────────────────────────────────────────────────────────────────

def summarize(report: dict) -> dict:
    issues = []
    for coll, v in report.get("zone_bias", {}).items():
        if v.get("status") == "biased":
            issues.append(f"[ZONE_BIAS] {coll}: over/under-represented zones")

    for coll, v in report.get("temporal_bias", {}).items():
        if v.get("status") == "biased":
            issues.append(f"[TEMPORAL_BIAS] {coll}: skewed hour/day distribution")

    for coll, v in report.get("label_imbalance", {}).items():
        if v.get("status") == "imbalanced":
            issues.append(
                f"[LABEL_IMBALANCE] {coll}: minority class "
                f"{v.get('minority_class_pct', '?')}%"
            )

    for src, v in report.get("weather_coverage", {}).items():
        if v.get("status") != "ok":
            issues.append(f"[WEATHER] {src}: missing conditions {v.get('missing_conditions')}")

    nlp = report.get("nlp_bias", {})
    if nlp.get("status") not in ("ok", "no_data", None):
        issues.append(f"[NLP] severity agreement: {nlp.get('severity_agreement_pct')}%")

    return {
        "overall": "PASS" if not issues else "FAIL",
        "issue_count": len(issues),
        "issues": issues,
    }


def save_report(report: dict) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, "bias_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    log.info(f"Report saved → {path}")
    return path


# ── Main ──────────────────────────────────────────────────────────────────────

def run() -> dict:
    client, db = connect()
    try:
        log.info("── 1. Zone / spatial bias ────────────────────────────")
        zone_bias = check_zone_bias(db)

        log.info("── 2. Temporal bias ──────────────────────────────────")
        temporal_bias = check_temporal_bias(db)

        log.info("── 3. Label imbalance ────────────────────────────────")
        label_imbalance = check_label_imbalance(db)

        log.info("── 4. Weather coverage ───────────────────────────────")
        weather_coverage = check_weather_coverage(db)

        log.info("── 5. Feature distributions ──────────────────────────")
        feature_dists = check_feature_distributions(db)

        log.info("── 6. NLP severity bias ──────────────────────────────")
        nlp_bias = check_nlp_bias(db)

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "zone_bias": zone_bias,
            "temporal_bias": temporal_bias,
            "label_imbalance": label_imbalance,
            "weather_coverage": weather_coverage,
            "feature_distributions": feature_dists,
            "nlp_bias": nlp_bias,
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