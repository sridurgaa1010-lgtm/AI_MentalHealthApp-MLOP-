"""Training pipeline: validate data, cross-validate, track the run, gate, save."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent
DATA_FILES = [ROOT / "data" / "emotion_samples.csv",
              ROOT / "data" / "multilingual_emotion_samples.csv"]
LABELS = {"Happy", "Sad", "Anxious", "Stressed", "Angry", "Neutral"}


def load_data():
    data = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in DATA_FILES],
                     ignore_index=True)
    data = data.dropna(subset=["text", "emotion"]).drop_duplicates(subset=["text"])
    unknown = set(data["emotion"]) - LABELS
    if unknown:
        raise ValueError(f"Unknown labels in data: {unknown}")
    return data


def build_model(p):
    return Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char",
                                  ngram_range=(p["ngram_min"], p["ngram_max"]),
                                  max_features=p["max_features"])),
        ("classifier", LogisticRegression(C=p["C"], max_iter=1000)),
    ])


def main():
    params = json.loads((ROOT / "params.json").read_text())
    data = load_data()
    X, y = data["text"], data["emotion"]
    cv = StratifiedKFold(params["folds"], shuffle=True, random_state=params["seed"])

    def score(model):
        predicted = cross_val_predict(model, X, y, cv=cv)
        return (round(float(f1_score(y, predicted, average="macro", zero_division=0)), 4),
                round(float(accuracy_score(y, predicted)), 4))

    macro_f1, accuracy = score(build_model(params))
    dummy_f1, _ = score(DummyClassifier(strategy="stratified", random_state=params["seed"]))

    models = ROOT / "models"
    models.mkdir(exist_ok=True)
    metadata_file = models / "metadata.json"
    previous = json.loads(metadata_file.read_text()) if metadata_file.exists() else None

    # Quality gate: beat random guessing and do not get worse than the current model.
    passed = macro_f1 > dummy_f1 and (
        previous is None or macro_f1 >= previous["macro_f1"] - params["tolerance"])

    run = {
        "time": datetime.now(timezone.utc).isoformat(),
        "data_sha256": hashlib.sha256(
            b"".join(f.read_bytes().replace(b"\r\n", b"\n") for f in DATA_FILES)
        ).hexdigest(),
        "rows": len(data),
        "label_distribution": y.value_counts(normalize=True).round(3).to_dict(),
        "params": params,
        "sklearn": sklearn.__version__,
        "macro_f1": macro_f1,
        "accuracy": accuracy,
        "dummy_macro_f1": dummy_f1,
        "promoted": passed,
    }
    with open(ROOT / "experiments.jsonl", "a", encoding="utf-8") as log:
        log.write(json.dumps(run) + "\n")
    print(json.dumps(run, indent=2))

    if not passed:
        print("::warning::Quality gate failed: new model not saved, existing model kept.")
        return

    joblib.dump(build_model(params).fit(X, y), models / "emotion_model.pkl")
    metadata_file.write_text(json.dumps(run, indent=2))


if __name__ == "__main__":
    main()
