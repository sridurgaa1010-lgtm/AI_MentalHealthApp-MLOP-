"""
MLOps concept: HUMAN FEEDBACK LOOP (continuous learning data source)
Users / counsellors can correct a wrong prediction. Corrections are stored
(with consent) and merged into the next training run -> model improves over time.
"""
import csv
import threading

from mlops.config import load_params, resolve
from mlops.utils import utcnow

_lock = threading.Lock()
FIELDS = ["text", "emotion", "predicted", "model_version", "timestamp"]


def _path():
    return resolve(load_params()["data"]["feedback_path"])


def save_feedback(text: str, correct_emotion: str, predicted=None, model_version=None):
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock:
        new_file = not path.exists() or path.stat().st_size == 0
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, quoting=csv.QUOTE_ALL)
            if new_file:
                w.writeheader()
            w.writerow({"text": text, "emotion": correct_emotion,
                        "predicted": predicted or "", "model_version": model_version or "",
                        "timestamp": utcnow()})


def count_feedback() -> int:
    path = _path()
    if not path.exists():
        return 0
    with open(path, encoding="utf-8") as f:
        return max(sum(1 for _ in f) - 1, 0)
