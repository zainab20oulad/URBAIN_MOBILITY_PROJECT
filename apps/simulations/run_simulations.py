"""
run_simulations.py
Starts all producers and/or consumers as parallel subprocesses.
Each runs in its own process using: py -3.10 -m <module>

Usage:
    # Run all producers
    py -3.10 -m apps.simulations.run_simulations --mode producers

    # Run all consumers
    py -3.10 -m apps.simulations.run_simulations --mode consumers

    # Run both producers and consumers together
    py -3.10 -m apps.simulations.run_simulations --mode all

    # Run specific producers only
    py -3.10 -m apps.simulations.run_simulations --mode producers --only traffic weather

    # Run specific consumers only
    py -3.10 -m apps.simulations.run_simulations --mode consumers --only bike parking
"""

import subprocess
import sys
import time
import argparse
import signal
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# ── Module paths ───────────────────────────────────────────────────────────

PRODUCERS = {
    "traffic"  : "apps.producers.traffic_producer",
    "bike"     : "apps.producers.bike_producer",
    "parking"  : "apps.producers.parking_producer",
    "weather"  : "apps.producers.weather_producer",
    "incident" : "apps.producers.incident_producer",
}

CONSUMERS = {
    "traffic"  : "apps.consumers.traffic_consumer",
    "bike"     : "apps.consumers.bike_consumer",
    "parking"  : "apps.consumers.parking_consumer",
    "weather"  : "apps.consumers.weather_consumer",
    "incident" : "apps.consumers.incident_consumer",
}

# ── Process management ─────────────────────────────────────────────────────

processes = []


def start_module(name: str, module: str) -> subprocess.Popen:
    """Launch a single module as a subprocess using py -3.10 -m."""
    cmd = [sys.executable, "-m", module]
    logger.info(f"Starting [{name}] → {' '.join(cmd)}")
    proc = subprocess.Popen(
        cmd,
        stdout=sys.stdout,
        stderr=sys.stderr,
    )
    return proc


def stop_all():
    """Gracefully terminate all running subprocesses."""
    logger.info("Stopping all processes...")
    for name, proc in processes:
        if proc.poll() is None:
            proc.terminate()
            logger.info(f"  [{name}] terminated (PID {proc.pid})")
    # Wait up to 5s for clean exit
    for name, proc in processes:
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            logger.warning(f"  [{name}] force killed.")
    logger.info("All processes stopped.")


def handle_signal(sig, frame):
    logger.info("Interrupt received. Shutting down...")
    stop_all()
    sys.exit(0)


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Run Urban Mobility producers and/or consumers."
    )
    parser.add_argument(
        "--mode",
        choices=["producers", "consumers", "all"],
        default="producers",
        help="Which services to start (default: producers)"
    )
    parser.add_argument(
        "--only",
        nargs="+",
        choices=["traffic", "bike", "parking", "weather", "incident"],
        help="Optional: start only specific services by name"
    )
    args = parser.parse_args()

    # Decide which modules to launch
    to_launch = {}

    if args.mode in ("producers", "all"):
        selected = PRODUCERS if not args.only else {
            k: v for k, v in PRODUCERS.items() if k in args.only
        }
        to_launch.update({f"producer-{k}": v for k, v in selected.items()})

    if args.mode in ("consumers", "all"):
        selected = CONSUMERS if not args.only else {
            k: v for k, v in CONSUMERS.items() if k in args.only
        }
        to_launch.update({f"consumer-{k}": v for k, v in selected.items()})

    if not to_launch:
        logger.error("Nothing to launch. Check your --mode and --only arguments.")
        sys.exit(1)

    # Register signal handlers for clean Ctrl+C shutdown
    signal.signal(signal.SIGINT,  handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    logger.info("=" * 55)
    logger.info(f"  Mode    : {args.mode}")
    logger.info(f"  Launching {len(to_launch)} service(s):")
    for name in to_launch:
        logger.info(f"    • {name}")
    logger.info("=" * 55)

    # Launch all selected modules
    for name, module in to_launch.items():
        proc = start_module(name, module)
        processes.append((name, proc))
        time.sleep(0.5)  # small delay between launches

    logger.info("All services started. Press Ctrl+C to stop.")

    # Monitor — restart any process that crashes
    while True:
        for i, (name, proc) in enumerate(processes):
            ret = proc.poll()
            if ret is not None:
                logger.warning(f"[{name}] crashed (exit {ret}). Restarting...")
                module = to_launch[name]
                new_proc = start_module(name, module)
                processes[i] = (name, new_proc)
        time.sleep(5)


if __name__ == "__main__":
    main()