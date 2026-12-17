"""Prediction monitoring. Message text is never stored."""
import json
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_FILE = ROOT / "logs" / "predictions.jsonl"


def log_prediction(source, emotion, latency_ms, **extra):
    LOG_FILE.parent.mkdir(exist_ok=True)
    record = {"time": time.time(), "source": source, "emotion": str(emotion),
              "latency_ms": round(latency_ms, 1), **extra}
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        log.write(json.dumps(record) + "\n")


def summary():
    """Counts, latency, and live label mix compared with the training mix."""
    records = []
    if LOG_FILE.exists():
        records = [json.loads(line) for line in LOG_FILE.read_text().splitlines()]
    runs = ROOT / "experiments.jsonl"
    training = json.loads(runs.read_text().splitlines()[-1])["label_distribution"] if runs.exists() else {}

    # Only the ML model is compared with its own training data.
    model_records = [r for r in records if r["source"] == "ml_model"]
    counts = Counter(r["emotion"] for r in model_records)
    drift = None
    if model_records and training:
        total = len(model_records)
        drift = round(sum(abs(counts[k] / total - training.get(k, 0))
                          for k in set(training) | set(counts)) / 2, 3)
    return {
        "requests": len(records),
        "average_latency_ms": round(sum(r["latency_ms"] for r in records) / len(records), 1)
        if records else 0,
        "fallback_replies": sum(1 for r in records if r.get("fallback")),
        "model_emotion_counts": dict(counts),
        "label_drift_score": drift,
    }
