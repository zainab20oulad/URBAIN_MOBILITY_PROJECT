"""
run_data_quality.py
───────────────────
Orchestrator — runs all three data quality checks and writes a
consolidated report to apps/ml/results/data_quality_report.json.

Usage:
    py -3.10 -m apps.data_quality.run_data_quality
    py -3.10 apps/data_quality/run_data_quality.py

"""

import json
import logging
import os
from datetime import datetime, timezone

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("run_data_quality")

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "ml", "results")


def run():
    from apps.data_quality.completeness_check import run as run_completeness
    from apps.data_quality.bias_analysis      import run as run_bias
    from apps.data_quality.noise_detection    import run as run_noise

    log.info("═" * 60)
    log.info("  DATA QUALITY PIPELINE — Urban Mobility")
    log.info("═" * 60)

    log.info("\n▶ COMPLETENESS CHECK")
    completeness = run_completeness()

    log.info("\n▶ BIAS ANALYSIS")
    bias = run_bias()

    log.info("\n▶ NOISE DETECTION")
    noise = run_noise()

    # ── Consolidated report ───────────────────────────────────────────────────
    consolidated = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "completeness": completeness.get("summary", {}),
        "bias":         bias.get("summary", {}),
        "noise":        noise.get("summary", {}),
    }

    all_issues = (
        [f"[COMPLETENESS] {i}" for i in completeness.get("summary", {}).get("issues", [])]
        + [f"[BIAS] {i}"         for i in bias.get("summary", {}).get("issues", [])]
        + [f"[NOISE] {i}"        for i in noise.get("summary", {}).get("issues", [])]
    )
    overall = "PASS" if not all_issues else "FAIL"
    consolidated["overall"] = overall
    consolidated["total_issues"] = len(all_issues)
    consolidated["all_issues"] = all_issues

    os.makedirs(RESULTS_DIR, exist_ok=True)
    path = os.path.join(RESULTS_DIR, "data_quality_report.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(consolidated, f, indent=2, default=str)

    log.info("\n" + "═" * 60)
    log.info(f"  OVERALL: {overall}  |  Total issues: {len(all_issues)}")
    for issue in all_issues:
        log.warning(f"  ⚠  {issue}")
    log.info(f"  Consolidated report → {path}")
    log.info("═" * 60)

    return consolidated


if __name__ == "__main__":
    run()