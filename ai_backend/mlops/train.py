"""
MLOps concepts implemented in this file
---------------------------------------
 * Experiment tracking          (MLflow: params, metrics, artifacts, tags)
 * Hyper-parameter tuning      (GridSearchCV + stratified cross-validation,
                                every candidate logged as a nested MLflow run)
 * Reproducibility             (fixed seeds, params.yaml, git commit, data hash)
 * Model evaluation            (accuracy / macro-F1, confusion matrix,
                                per-language slice metrics, baseline comparison)
 * Quality gate                (auto-reject weak models)
 * Champion / challenger       (new model must not be worse than production)
 * Model registry + promotion  (local registry + MLflow Model Registry alias)

Run:  python -m mlops.train
"""
import argparse
import json
import platform
import sys
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import mlflow  # noqa: E402
import mlflow.pyfunc  # noqa: E402
import numpy as np  # noqa: E402
import sklearn  # noqa: E402
from mlflow.models import infer_signature  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402

from mlops.config import load_params, resolve  # noqa: E402
from mlops.data_validation import clean_dataset, dataset_fingerprint, load_raw_dataset, validate  # noqa: E402
from mlops.registry import ModelRegistry  # noqa: E402
from mlops.utils import detect_script, git_commit, write_json  # noqa: E402


# ------------------------------------------------------------------ model
def build_pipeline(params: dict) -> Pipeline:
    t = params["model"]["tfidf"]
    c = params["model"]["classifier"]
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            analyzer=t["analyzer"],
            ngram_range=tuple(t["ngram_range"]),
            max_features=t["max_features"],
        )),
        ("classifier", LogisticRegression(
            C=c["C"], max_iter=c["max_iter"], random_state=params["split"]["random_state"]
        )),
    ])


def _flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flatten(v, key + "."))
        else:
            out[key] = str(v) if isinstance(v, (list, tuple)) else v
    return out


# ------------------------------------------------------------- evaluation
def evaluate_model(model, X_test, y_test, labels) -> dict:
    preds = model.predict(X_test)
    metrics = {
        "accuracy": float(accuracy_score(y_test, preds)),
        "macro_f1": float(f1_score(y_test, preds, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_test, preds, average="weighted", zero_division=0)),
    }
    report = classification_report(y_test, preds, labels=labels,
                                   output_dict=True, zero_division=0)

    # Slice evaluation: is the model equally good for every language/script?
    slices = {}
    scripts = np.array([detect_script(t) for t in X_test])
    for s in sorted(set(scripts)):
        idx = scripts == s
        slices[s] = {
            "n": int(idx.sum()),
            "accuracy": float(accuracy_score(np.array(y_test)[idx], np.array(preds)[idx])),
        }
    cm = confusion_matrix(y_test, preds, labels=labels)
    return {"metrics": metrics, "report": report, "slices": slices,
            "confusion_matrix": cm, "preds": preds}


def keyword_baseline_accuracy(X_test, y_test) -> float:
    """Accuracy of the old rule-based detector, to prove the ML model adds value."""
    from emotion_service import detect_emotion
    preds = [detect_emotion(t)["emotion"] for t in X_test]
    return float(accuracy_score(y_test, preds))


def save_confusion_matrix(cm, labels, path):
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title("Emotion model - confusion matrix (test set)")
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, int(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    fig.colorbar(im)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=140)
    plt.close(fig)


# ---------------------------------------------------------- quality gate
def quality_gate(metrics: dict, params: dict, champion_meta) -> dict:
    g = params["quality_gate"]
    checks = {
        "accuracy >= min": metrics["accuracy"] >= g["min_accuracy"],
        "macro_f1 >= min": metrics["macro_f1"] >= g["min_macro_f1"],
    }
    if champion_meta:
        champ_f1 = champion_meta["metrics"]["macro_f1"]
        checks["not worse than champion"] = (
            metrics["macro_f1"] >= champ_f1 - g["max_regression_vs_champion"]
        )
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "thresholds": g,
        "champion_version": champion_meta["version"] if champion_meta else None,
    }


def _log_mlflow_model(model, X_test, preds, params):
    """Log + register the model in MLflow (pyfunc wrapper: DataFrame[text] -> label)."""
    import tempfile
    from pathlib import Path

    import joblib
    import pandas as pd
    from mlops.mlflow_model import EmotionPyfunc

    example = pd.DataFrame({"text": X_test[:3]})
    sig = infer_signature(example, np.array(preds[:3]))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "model.joblib"
        joblib.dump(model, path)
        mlflow.pyfunc.log_model(
            name="model",
            python_model=EmotionPyfunc(),
            artifacts={"sklearn_model": str(path)},
            signature=sig,
            input_example=example,
            code_paths=[str(resolve("mlops"))],
            registered_model_name=params["mlflow"]["registered_model_name"],
        )


def _set_champion_alias(name: str):
    """Mark the newest MLflow model version with the 'champion' alias."""
    try:
        client = mlflow.MlflowClient()
        latest = max(int(v.version) for v in client.search_model_versions(f"name='{name}'"))
        client.set_registered_model_alias(name, "champion", latest)
    except Exception as exc:  # alias is a nice-to-have, never break training
        print("[mlflow] could not set alias:", exc)


# ------------------------------------------------------------- main flow
def run(params=None, tune=None, include_feedback=None, register=True, tracking=True) -> dict:
    params = params or load_params()
    seed = params["split"]["random_state"]
    labels = params["data"]["labels"]
    tune = params["tuning"]["enabled"] if tune is None else tune

    # 1. data (validated first - bad data never reaches training)
    report = validate(params, include_feedback)
    write_json(resolve(params["reports_dir"]) / "data_validation.json", report)
    if not report["passed"]:
        raise RuntimeError("Data validation failed - see reports/data_validation.json")

    raw, _ = load_raw_dataset(params, include_feedback)
    df = clean_dataset(raw, params)
    data_hash = dataset_fingerprint(df)

    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["emotion"], test_size=params["split"]["test_size"],
        random_state=seed, stratify=df["emotion"],
    )
    X_train, X_test = X_train.tolist(), X_test.tolist()
    y_train, y_test = y_train.tolist(), y_test.tolist()

    # 2. MLflow set-up
    if tracking:
        mlflow.set_tracking_uri(params["mlflow"]["tracking_uri"])
        mlflow.set_experiment(params["mlflow"]["experiment_name"])
    run_name = f"emotion-{datetime.now():%Y%m%d-%H%M%S}"

    class _NoRun:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        class info:  # noqa: N801
            run_id = None

    ctx = mlflow.start_run(run_name=run_name) if tracking else _NoRun()
    with ctx as active:
        run_id = active.info.run_id
        if tracking:
            mlflow.log_params(_flatten({k: params[k] for k in ("split", "model", "quality_gate")}))
            mlflow.set_tags({
                "git_commit": git_commit(),
                "data_version_hash": data_hash[:16],
                "python": platform.python_version(),
                "sklearn": sklearn.__version__,
                "stage": "training",
                "used_feedback": str(bool(include_feedback if include_feedback is not None
                                          else params["data"]["include_feedback"])),
            })
            mlflow.log_metrics({"n_train": len(X_train), "n_test": len(X_test),
                                "n_total": len(df)})

        # 3. hyper-parameter tuning with cross-validation
        pipeline = build_pipeline(params)
        used_params = {"tfidf": dict(params["model"]["tfidf"]),
                       "classifier": dict(params["model"]["classifier"])}
        cv_score = None

        if tune:
            tcfg = params["tuning"]
            min_class = min(np.unique(y_train, return_counts=True)[1])
            folds = int(max(2, min(tcfg["cv_folds"], min_class)))
            grid = {k: [tuple(x) if isinstance(x, list) else x for x in v]
                    for k, v in tcfg["param_grid"].items()}
            search = GridSearchCV(
                pipeline, grid, scoring=tcfg["scoring"],
                cv=StratifiedKFold(folds, shuffle=True, random_state=seed),
                n_jobs=1, refit=True,
            )
            n_cfg = int(np.prod([len(v) for v in grid.values()]))
            print(f"Tuning: {n_cfg} configurations x {folds}-fold CV ...")
            search.fit(X_train, y_train)
            model = search.best_estimator_
            cv_score = float(search.best_score_)
            best = search.best_params_
            used_params["tuned"] = {k: str(v) for k, v in best.items()}

            if tracking:
                # each candidate configuration -> nested run (compare them in the UI)
                res = search.cv_results_
                for i, p in enumerate(res["params"]):
                    with mlflow.start_run(run_name=f"candidate-{i + 1:02d}", nested=True):
                        mlflow.log_params({k: str(v) for k, v in p.items()})
                        mlflow.log_metrics({
                            "cv_macro_f1_mean": float(res["mean_test_score"][i]),
                            "cv_macro_f1_std": float(res["std_test_score"][i]),
                            "rank": int(res["rank_test_score"][i]),
                        })
                mlflow.log_params({f"best.{k}": str(v) for k, v in best.items()})
                mlflow.log_metric("cv_best_macro_f1", cv_score)
        else:
            pipeline.fit(X_train, y_train)
            model = pipeline

        # 4. evaluation on the held-out test set
        ev = evaluate_model(model, X_test, y_test, labels)
        metrics = ev["metrics"]
        metrics["baseline_keyword_accuracy"] = keyword_baseline_accuracy(X_test, y_test)
        metrics["improvement_over_baseline"] = metrics["accuracy"] - metrics["baseline_keyword_accuracy"]
        if cv_score is not None:
            metrics["cv_macro_f1"] = cv_score

        # 5. baseline statistics saved with the model (used later for drift detection)
        proba = model.predict_proba(X_test)
        conf = proba.max(axis=1)
        hist, _ = np.histogram(conf, bins=10, range=(0, 1))
        baseline_stats = {
            "class_distribution": {k: float(v) for k, v in
                                   (df["emotion"].value_counts(normalize=True)).items()},
            "mean_confidence": float(conf.mean()),
            "confidence_histogram": (hist / hist.sum()).tolist(),
            "mean_text_length": float(df["text"].str.len().mean()),
        }

        # 6. artifacts
        rep_dir = resolve(params["reports_dir"])
        cm_path = rep_dir / "confusion_matrix.png"
        save_confusion_matrix(ev["confusion_matrix"], labels, cm_path)
        write_json(rep_dir / "classification_report.json", ev["report"])
        write_json(rep_dir / "slice_metrics.json", ev["slices"])

        # 7. quality gate + champion/challenger
        registry = ModelRegistry(params=params)
        champion = registry.get_production()
        gate = quality_gate(metrics, params, champion)

        if tracking:
            mlflow.log_metrics({k: float(v) for k, v in metrics.items()})
            for s, d in ev["slices"].items():
                mlflow.log_metric(f"slice_accuracy_{s}", d["accuracy"])
            mlflow.log_artifact(str(cm_path))
            mlflow.log_artifact(str(rep_dir / "classification_report.json"))
            mlflow.log_artifact(str(rep_dir / "slice_metrics.json"))
            mlflow.log_artifact(str(rep_dir / "data_validation.json"))
            mlflow.log_artifact(str(resolve("params.yaml")))
            mlflow.set_tag("quality_gate", "PASSED" if gate["passed"] else "REJECTED")

        result = {
            "run_id": run_id, "metrics": metrics, "gate": gate, "slices": ev["slices"],
            "data_version_hash": data_hash, "version": None, "promoted": False,
        }

        # 8. registry
        if register:
            meta = registry.register(
                model, metrics, used_params, data_hash, mlflow_run_id=run_id,
                git_commit=git_commit(), baseline_stats=baseline_stats, gate=gate,
            )
            result["version"] = meta["version"]
            if gate["passed"]:
                registry.promote(meta["version"])
                result["promoted"] = True

            if tracking:
                mlflow.set_tag("registry_version", f"v{meta['version']}")
                mlflow.set_tag("registry_stage", "Production" if gate["passed"] else "Rejected")
                if gate["passed"]:
                    _log_mlflow_model(model, X_test, ev["preds"], params)
                    _set_champion_alias(params["mlflow"]["registered_model_name"])

        write_json(rep_dir / "metrics.json", {k: round(v, 4) for k, v in metrics.items()})
        return result


def print_summary(res: dict):
    m = res["metrics"]
    print("\n" + "=" * 62)
    print("TRAINING SUMMARY")
    print("=" * 62)
    print(f"Accuracy                 : {m['accuracy']:.3f}")
    print(f"Macro F1                 : {m['macro_f1']:.3f}")
    print(f"Keyword baseline accuracy: {m['baseline_keyword_accuracy']:.3f}")
    print(f"Improvement over baseline: {m['improvement_over_baseline']:+.3f}")
    if "cv_macro_f1" in m:
        print(f"CV macro F1 (train set)  : {m['cv_macro_f1']:.3f}")
    print("\nPer-language accuracy:")
    for s, d in res["slices"].items():
        print(f"   {s:<10} n={d['n']:<3} accuracy={d['accuracy']:.2f}")
    print("\nQuality gate:")
    for k, ok in res["gate"]["checks"].items():
        print(f"   [{'PASS' if ok else 'FAIL'}] {k}")
    if res["version"]:
        stage = "PROMOTED to Production" if res["promoted"] else "REJECTED (production unchanged)"
        print(f"\nRegistry: v{res['version']} -> {stage}")
    print("=" * 62)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-tune", action="store_true", help="skip grid search")
    ap.add_argument("--no-feedback", action="store_true", help="ignore user feedback data")
    ap.add_argument("--no-mlflow", action="store_true")
    args = ap.parse_args()
    res = run(
        tune=False if args.no_tune else None,
        include_feedback=False if args.no_feedback else None,
        tracking=not args.no_mlflow,
    )
    print_summary(res)
    print(json.dumps({"run_id": res["run_id"], "version": res["version"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
