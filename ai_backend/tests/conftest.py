import copy
import csv

import pytest

from mlops.config import load_params

LABELS = ["Angry", "Anxious", "Happy", "Neutral", "Sad", "Stressed"]
SAMPLES = {
    "Angry": ["I am furious with him", "so angry right now", "this makes me mad", "I am irritated and annoyed",
              "I hate this unfair rule", "I am livid about it", "he makes me so cross", "I am fuming today",
              "such rude behaviour angers me", "I am enraged by the lies"],
    "Anxious": ["I am scared about tomorrow", "I feel nervous and afraid", "I keep worrying about the exam",
                "my heart races with fear", "I am anxious about results", "I feel panicky now",
                "so worried about the interview", "I fear I will fail", "I feel uneasy and tense",
                "what if something goes wrong I worry"],
    "Happy": ["I am so happy today", "feeling great and joyful", "what a wonderful day", "I am delighted",
              "I feel cheerful and glad", "this is amazing news", "I am thrilled with my marks",
              "such a lovely happy morning", "I feel blessed and joyful", "I smile all day"],
    "Neutral": ["the class starts at nine", "I am going to the library", "today is monday",
                "the bus arrives at ten", "I need to submit a form", "lunch is at noon",
                "the lab is on the second floor", "I bought a notebook", "the seminar is next week",
                "I am walking to the hostel"],
    "Sad": ["I feel so sad and alone", "I am crying tonight", "I feel hopeless and down", "I miss home and cry",
            "everything feels empty", "I am heartbroken", "I feel lonely and low", "I feel miserable today",
            "I am grieving a loss", "I feel unloved and sad"],
    "Stressed": ["too many assignments and no time", "the workload is crushing me", "I am under huge pressure",
                 "I am overwhelmed with deadlines", "I feel burned out from studying", "the pressure is too much",
                 "I am swamped with projects", "so much work to finish", "deadlines are piling up",
                 "I cannot handle this workload"],
}


@pytest.fixture()
def tmp_params(tmp_path):
    """A complete params dict that writes everything into a temp folder."""
    csv_path = tmp_path / "train.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "emotion"])
        for emo, texts in SAMPLES.items():
            for t in texts:
                w.writerow([t, emo])

    params = copy.deepcopy(load_params())
    params["data"]["paths"] = [str(csv_path)]
    params["data"]["feedback_path"] = str(tmp_path / "feedback.csv")
    params["data"]["min_rows"] = 40
    params["data"]["min_samples_per_class"] = 5
    params["registry"]["root"] = str(tmp_path / "registry")
    params["registry"]["legacy_export_path"] = str(tmp_path / "legacy.pkl")
    params["reports_dir"] = str(tmp_path / "reports")
    params["tuning"]["enabled"] = False
    params["model"]["tfidf"]["ngram_range"] = [1, 3]
    params["model"]["classifier"]["C"] = 20.0
    params["quality_gate"].update(min_accuracy=0.3, min_macro_f1=0.3)
    return params
