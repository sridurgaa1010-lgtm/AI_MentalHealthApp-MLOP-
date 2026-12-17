"""
MLOps concept: MODEL MONITORING, DATA/PREDICTION DRIFT, OBSERVABILITY
---------------------------------------------------------------------
 * Every prediction is logged (privacy-safe: text is hashed, not stored)
 * Prometheus metrics are exposed on /metrics  (-> Grafana dashboards)
 * Drift detection with PSI (Population Stability Index) comparing live
   traffic against the statistics saved with the production model
 * A retrain recommendation is produced when drift / low confidence is found

CLI:  python -m mlops.monitoring            (prints + saves drift report)
"""
import json
import threading
from collections import Counter
from pathlib import Path

import numpy as np
from prometheus_client import Counter as PCounter
from prometheus_client import Gauge, Histogram

from mlops.config import load_params, resolve
from mlops.utils import detect_script, sha256_text, utcnow, write_json

_params = load_params()
_lock = threading.Lock()

# ------------------------------------------------------------ Prometheus
HTTP_REQUESTS = PCounter("supportify_http_requests_total", "HTTP requests",
                         ["method", "path", "status"])
HTTP_LATENCY = Histogram("supportify_http_request_seconds", "HTTP latency (s)", ["path"])
PREDICTIONS = PCounter("supportify_predictions_total", "Emotion predictions",
                       ["emotion", "model_version", "source"])
PRED_CONFIDENCE = Histogram("supportify_prediction_confidence", "Model confidence",
                            buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
PRED_LATENCY = Histogram("supportify_inference_seconds", "Model inference time (s)",
                         buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5])
FEEDBACK = PCounter("supportify_feedback_total", "User feedback labels received")
MODEL_VERSION = Gauge("supportify_model_version", "Production model version in use")
DRIFT_PSI = Gauge("supportify_drift_psi", "PSI vs. training baseline", ["feature"])
LOW_CONF_RATE = Gauge("supportify_low_confidence_rate", "Share of low-confidence predictions")


def _log_path() -> Path:
    return resolve(_params["monitoring"]["prediction_log"])


# ----------------------------------------------------------- prediction log
def record_prediction(text: str, emotion: str, confidence: float, model_version,
                      source: str, latency_s: float, endpoint: str = "chat"):
    """Log one prediction. Raw text is NOT stored unless explicitly enabled."""
    cfg = _params["monitoring"]
    entry = {
        "ts": utcnow(),
        "endpoint": endpoint,
        "model_version": model_version,
        "emotion": emotion,
        "confidence": round(float(confidence), 4),
        "source": source,
        "script": detect_script(text),
        "text_len": len(text),
        "text_hash": sha256_text(text)[:16],
        "latency_ms": round(latency_s * 1000, 2),
    }
    if cfg.get("log_raw_text"):
        entry["text"] = text

    PREDICTIONS.labels(emotion, str(model_version), source).inc()
    PRED_CONFIDENCE.observe(float(confidence))
    PRED_LATENCY.observe(latency_s)

    path = _log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock, open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_recent(n: int = None) -> list:
    path = _log_path()
    if not path.exists():
        return []
    n = n or _params["monitoring"]["window"]
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()[-n:]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


# ------------------------------------------------------------------- PSI
def psi(expected: dict, actual: dict, eps: float = 0.01) -> float:
    """Population Stability Index between two categorical distributions.
    <0.10 stable | 0.10-0.25 moderate shift | >0.25 significant drift
    `eps` smooths empty bins so small samples do not explode the score."""
    keys = set(expected) | set(actual)
    total = 0.0
    for k in keys:
        e = max(expected.get(k, 0.0), eps)
        a = max(actual.get(k, 0.0), eps)
        total += (a - e) * np.log(a / e)
    return float(total)


def _rebin(hist10) -> np.ndarray:
    """10 confidence bins -> 5 bins (more stable on small samples)."""
    h = np.asarray(hist10, dtype=float)
    return h.reshape(5, 2).sum(axis=1)


def _normalise(counter: Counter) -> dict:
    total = sum(counter.values()) or 1
    return {k: v / total for k, v in counter.items()}


def _level(value: float, cfg: dict) -> str:
    if value >= cfg["psi_drift"]:
        return "drift"
    if value >= cfg["psi_warning"]:
        return "warning"
    return "ok"


def drift_report(baseline: dict = None, model_version=None) -> dict:
    """Compare recent live traffic with the production model's training baseline."""
    cfg = _params["monitoring"]
    logs = [r for r in read_recent() if r.get("endpoint") != "feedback"]

    report = {
        "generated_at": utcnow(),
        "model_version": model_version,
        "window_size": len(logs),
        "status": "insufficient_data",
        "retrain_recommended": False,
        "reasons": [],
    }
    if len(logs) < cfg["min_samples_for_drift"] or not baseline:
        report["note"] = (f"need at least {cfg['min_samples_for_drift']} logged predictions "
                          f"and a baseline (have {len(logs)})")
        return report

    # 1. prediction (label) drift
    live_dist = _normalise(Counter(r["emotion"] for r in logs))
    base_dist = baseline["class_distribution"]
    psi_label = psi(base_dist, live_dist)

    # 2. confidence drift
    conf = np.array([r["confidence"] for r in logs])
    hist, _ = np.histogram(conf, bins=10, range=(0, 1))
    live_hist = _rebin(hist / max(hist.sum(), 1))
    base_hist = _rebin(np.array(baseline["confidence_histogram"]))
    psi_conf = psi({i: v for i, v in enumerate(base_hist)},
                   {i: v for i, v in enumerate(live_hist)})

    # 3. input drift: which scripts/languages are we receiving?
    script_dist = _normalise(Counter(r["script"] for r in logs))

    low_conf_rate = float((conf < _params["serving"]["confidence_threshold"]).mean())
    mean_len = float(np.mean([r["text_len"] for r in logs]))

    levels = {"label_distribution": _level(psi_label, cfg),
              "confidence": _level(psi_conf, cfg)}
    reasons = []
    if levels["label_distribution"] != "ok":
        reasons.append(f"prediction distribution shifted (PSI={psi_label:.3f})")
    if levels["confidence"] != "ok":
        reasons.append(f"model confidence distribution shifted (PSI={psi_conf:.3f})")
    if low_conf_rate >= cfg["low_confidence_rate_alert"]:
        reasons.append(f"{low_conf_rate:.0%} of predictions are low-confidence")

    # Label-distribution drift or many low-confidence answers = real drift.
    # A confidence-histogram shift alone is only a warning (secondary signal).
    if levels["label_distribution"] == "drift" or low_conf_rate >= cfg["low_confidence_rate_alert"]:
        status = "drift"
    elif levels["label_distribution"] != "ok" or levels["confidence"] != "ok":
        status = "warning"
    else:
        status = "ok"

    DRIFT_PSI.labels("label_distribution").set(psi_label)
    DRIFT_PSI.labels("confidence").set(psi_conf)
    LOW_CONF_RATE.set(low_conf_rate)

    report.update({
        "status": status,
        "retrain_recommended": status == "drift",
        "reasons": reasons,
        "psi": {"label_distribution": round(psi_label, 4), "confidence": round(psi_conf, 4)},
        "levels": levels,
        "low_confidence_rate": round(low_conf_rate, 4),
        "mean_confidence_live": round(float(conf.mean()), 4),
        "mean_confidence_baseline": round(baseline["mean_confidence"], 4),
        "mean_text_length_live": round(mean_len, 1),
        "mean_text_length_baseline": round(baseline["mean_text_length"], 1),
        "live_label_distribution": {k: round(v, 4) for k, v in live_dist.items()},
        "baseline_label_distribution": {k: round(v, 4) for k, v in base_dist.items()},
        "live_script_distribution": {k: round(v, 4) for k, v in script_dist.items()},
        "p95_latency_ms": round(float(np.percentile([r["latency_ms"] for r in logs], 95)), 2),
    })
    return report


def save_drift_plot(report: dict, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = sorted(set(report["baseline_label_distribution"]) | set(report["live_label_distribution"]))
    base = [report["baseline_label_distribution"].get(k, 0) for k in labels]
    live = [report["live_label_distribution"].get(k, 0) for k in labels]
    x = np.arange(len(labels))

    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].bar(x - 0.2, base, 0.4, label="Training baseline", color="#8aa9d6")
    ax[0].bar(x + 0.2, live, 0.4, label="Live traffic", color="#e07a5f")
    ax[0].set_xticks(x, labels, rotation=30)
    ax[0].set_title(f"Emotion distribution  (PSI={report['psi']['label_distribution']})")
    ax[0].legend()

    conf = report["mean_confidence_baseline"], report["mean_confidence_live"]
    ax[1].bar(["Baseline", "Live"], conf, color=["#8aa9d6", "#e07a5f"])
    ax[1].set_ylim(0, 1)
    ax[1].set_title(f"Mean model confidence  (status: {report['status'].upper()})")
    for i, v in enumerate(conf):
        ax[1].text(i, v + 0.02, f"{v:.2f}", ha="center")
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=140)
    plt.close(fig)


def main():
    from mlops.registry import ModelRegistry
    meta = ModelRegistry().get_production()
    report = drift_report(meta["baseline_stats"] if meta else None,
                          meta["version"] if meta else None)
    write_json(resolve("reports/drift_report.json"), report)
    print("\nDRIFT MONITORING REPORT")
    print("=" * 60)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["status"] != "insufficient_data":
        save_drift_plot(report, resolve("reports/drift_report.png"))
        print("\nplot saved -> reports/drift_report.png")


if __name__ == "__main__":
    main()
