import logging
import os
from datetime import datetime

def setup_logging():
    log_dir = os.path.join(os.path.dirname(__file__), "../logs/application")
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, f"smart-mobility-{datetime.now().strftime('%Y-%m-%d')}.log")

    handler = logging.FileHandler(log_file)
    handler.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.addHandler(handler)

    return root

logger = setup_logging()