"""
severity_classifier.py
Loads the trained severity model and classifies incident text descriptions.

Path: apps/nlp/severity_classifier.py

Usage:
    from apps.nlp.severity_classifier import classify_severity
    severity = classify_severity("Severe collision blocking 3 lanes on road 2-5")
    # Returns: "severe"
"""

import pickle
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

MODEL_PATH = Path("apps/nlp/models/severity_model.pkl")

# Cache model in memory after first load
_model = None


def _load_model():
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Severity model not found at {MODEL_PATH}. "
                f"Run: py -3.10 -m apps.nlp.train_nlp_model"
            )
        with open(MODEL_PATH, "rb") as f:
            _model = pickle.load(f)
        logger.info(f"Severity model loaded from {MODEL_PATH}")
    return _model


def classify_severity(text: str) -> str:
    """
    Classify the severity of an incident from its text description.

    Args:
        text: Natural language incident description

    Returns:
        str: "minor", "moderate", or "severe"
    """
    if not text or not text.strip():
        return "minor"

    model = _load_model()
    prediction = model.predict([text])[0]
    return str(prediction)


def classify_batch(texts: list) -> list:
    """
    Classify a list of incident texts at once.

    Args:
        texts: List of description strings

    Returns:
        List of severity strings
    """
    if not texts:
        return []
    model = _load_model()
    return [str(p) for p in model.predict(texts)]


if __name__ == "__main__":
    # Quick test
    test_cases = [
        ("minor",    "Slight vehicle breakdown on road 1-3. Low-impact obstruction. Recovery in 10 minutes."),
        ("moderate", "Significant collision on road 2-5 in zone 2. Road partially obstructed for 45 minutes."),
        ("severe",   "Critical multi-vehicle accident blocking 3 lanes on road 3-7. Major traffic disruption. 95 minutes."),
    ]

    print("Testing severity classifier...\n")
    for expected, text in test_cases:
        result = classify_severity(text)
        status = "✅" if result == expected else "❌"
        print(f"{status} Expected: {expected:8} | Got: {result:8}")
        print(f"   Text: {text[:70]}...\n")