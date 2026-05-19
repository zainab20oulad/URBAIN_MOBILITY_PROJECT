"""
data_quality_scheduler.py
─────────────────────────
Background scheduler — runs all 3 data quality checks every N minutes
and upserts the consolidated result into MongoDB collection
`data_quality_results` so the dashboard can read it in real time.

Usage (Terminal 5, after train_models.py):
    py -3.10 -m apps.data_quality.data_quality_scheduler

ENSA-Tétouan | Pr. Imad Sassi | M126 | 2025-2026
"""

import logging
import os
import time
from datetime import datetime, timezone

from pymongo import MongoClient

from apps.data_quality.completeness_check import run as run_completeness
from apps.data_quality.bias_analysis      import run as run_bias
from apps.data_quality.noise_detection    import run as run_noise

# ── Config ────────────────────────────────────────────────────────────────────
INTERVAL_SECONDS = int(os.getenv("DQ_INTERVAL_SECONDS", "300"))   # default 5 min
MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://admin:admin123@localhost:27017/urban_mobility"
    "?authSource=admin&directConnection=true",
)
DB_NAME   = "urban_mobility"
COLL_NAME = "data_quality_results"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("dq_scheduler")


# ── Runner ────────────────────────────────────────────────────────────────────

def run_all_checks() -> dict:
    """Executes the three checks and returns a consolidated document."""
    log.info("Running completeness check …")
    completeness = run_completeness()

    log.info("Running bias analysis …")
    bias = run_bias()

    log.info("Running noise detection …")
    noise = run_noise()

    all_issues = (
        [f"[COMPLETENESS] {i}" for i in completeness.get("summary", {}).get("issues", [])]
        + [f"[BIAS] {i}"       for i in bias.get("summary", {}).get("issues", [])]
        + [f"[NOISE] {i}"      for i in noise.get("summary", {}).get("issues", [])]
    )

    return {
        "_id":          "latest",          # single upsert key — always overwrites
        "generated_at": datetime.now(timezone.utc),
        "overall":      "PASS" if not all_issues else "FAIL",
        "total_issues": len(all_issues),
        "all_issues":   all_issues,

        # Summary per module (used by dashboard cards)
        "completeness": {
            "overall":      completeness.get("summary", {}).get("overall"),
            "issue_count":  completeness.get("summary", {}).get("issue_count", 0),
            "issues":       completeness.get("summary", {}).get("issues", []),
            # Collection counts for the bar chart
            "collection_counts": completeness.get("collection_counts", {}),
            # Field completeness scores per collection
            "scores": {
                coll: v.get("completeness_score")
                for coll, v in completeness.get("field_completeness", {}).items()
                if isinstance(v, dict) and "completeness_score" in v
            },
        },

        "bias": {
            "overall":     bias.get("summary", {}).get("overall"),
            "issue_count": bias.get("summary", {}).get("issue_count", 0),
            "issues":      bias.get("summary", {}).get("issues", []),
            # Label imbalance minority % per collection
            "label_minority_pct": {
                coll: v.get("minority_class_pct")
                for coll, v in bias.get("label_imbalance", {}).items()
                if isinstance(v, dict)
            },
            # Weather coverage %
            "weather_coverage_pct": bias.get("weather_coverage", {})
                .get("weather_data", {}).get("coverage_pct"),
            # NLP agreement
            "nlp_agreement_pct": bias.get("nlp_bias", {}).get("severity_agreement_pct"),
        },

        "noise": {
            "overall":     noise.get("summary", {}).get("overall"),
            "issue_count": noise.get("summary", {}).get("issue_count", 0),
            "issues":      noise.get("summary", {}).get("issues", []),
            # Duplicate rates per collection
            "duplicate_rates": {
                coll: v.get("duplicate_rate_pct")
                for coll, v in noise.get("duplicates", {}).items()
                if isinstance(v, dict)
            },
            # Outlier flagged features count per collection
            "outlier_flagged": {
                coll: v.get("flagged_features", 0)
                for coll, v in noise.get("outliers", {}).items()
                if isinstance(v, dict)
            },
            # Label consistency mismatch %
            "label_mismatch_pct": {
                coll: v.get("mismatch_pct")
                for coll, v in noise.get("label_consistency", {}).items()
                if isinstance(v, dict)
            },
        },
    }


def upsert_to_mongo(doc: dict) -> None:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        db   = client[DB_NAME]
        coll = db[COLL_NAME]
        coll.replace_one({"_id": "latest"}, doc, upsert=True)
        log.info(f"Upserted to MongoDB → {DB_NAME}.{COLL_NAME}  [overall={doc['overall']}]")
    finally:
        client.close()


# ── Main loop ─────────────────────────────────────────────────────────────────

def main():
    log.info(f"Data quality scheduler started — interval={INTERVAL_SECONDS}s")
    while True:
        try:
            doc = run_all_checks()
            upsert_to_mongo(doc)
            log.info(
                f"Cycle complete — overall={doc['overall']}  "
                f"issues={doc['total_issues']}  "
                f"next run in {INTERVAL_SECONDS}s"
            )
        except Exception as exc:
            log.error(f"Check cycle failed: {exc}", exc_info=True)

        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()