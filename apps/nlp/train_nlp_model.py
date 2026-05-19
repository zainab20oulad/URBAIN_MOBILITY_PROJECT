"""
train_nlp_model.py
Trains a TF-IDF + Logistic Regression severity classifier on synthetic data.
Run ONCE offline before starting the pipeline.

Path: apps/nlp/train_nlp_model.py

Run:
    py -3.10 -m apps.nlp.train_nlp_model
"""

import pickle
import logging
import random
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

from apps.nlp.incident_text_generator import generate_description

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

MODEL_PATH = Path("apps/nlp/models/severity_model.pkl")
MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

# ── Severity keywords that anchor each class ──────────────────────────────────
INCIDENT_TYPES = ["collision", "breakdown", "obstacle", "roadworks"]
SEVERITIES     = ["minor", "moderate", "severe"]
ZONES          = list(range(1, 6))
ROADS          = [f"{z}-{r}" for z in ZONES for r in range(1, 11)]
DURATIONS      = {
    "minor":    (5,  30),
    "moderate": (30, 60),
    "severe":   (60, 120),
}


def generate_samples(n_per_class: int = 300):
    """Generate synthetic labelled text samples."""
    texts, labels = [], []

    for severity in SEVERITIES:
        d_min, d_max = DURATIONS[severity]
        for _ in range(n_per_class):
            incident = {
                "incident_type":          random.choice(INCIDENT_TYPES),
                "severity":               severity,
                "zone_id":                random.choice(ZONES),
                "road_id":                random.choice(ROADS),
                "expected_duration_mins": random.randint(d_min, d_max),
            }
            texts.append(generate_description(incident))
            labels.append(severity)

    return texts, labels


def train():
    logger.info("Generating synthetic training data...")
    texts, labels = generate_samples(n_per_class=300)
    logger.info(f"Total samples: {len(texts)} ({len(set(labels))} classes)")

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    logger.info("Training TF-IDF + Logistic Regression pipeline...")
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=5000,
            sublinear_tf=True,
        )),
        ("clf", LogisticRegression(
            max_iter=1000,
            random_state=42,
            C=1.0,
        )),
    ])

    pipeline.fit(X_train, y_train)

    logger.info("Evaluating...")
    y_pred = pipeline.predict(X_test)
    print(classification_report(y_test, y_pred))

    logger.info(f"Saving model to {MODEL_PATH}...")
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(pipeline, f)

    logger.info("Done. Model saved.")


if __name__ == "__main__":
    train()