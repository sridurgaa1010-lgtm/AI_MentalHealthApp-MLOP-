"""
MLOps concept: CONTINUOUS TRAINING (CT) - automated retraining triggers
Retraining happens when ANY of these is true:
  1. enough new human feedback has been collected
  2. the drift monitor reports "drift"
  3. --force is passed
The new model still has to pass the quality gate + beat the champion.

Run:  python -m mlops.retrain [--force]
"""
import argparse
import json
import os
import sys
import urllib.request

from mlops import feedback, monitoring
from mlops.config import load_params
from mlops.registry import ModelRegistry, print_registry
from mlops.train import print_summary, run


def decide(params, force=False):
    reasons = []
    n_fb = feedback.count_feedback()
    needed = params["monitoring"]["retrain_min_feedback"]
    if n_fb >= needed:
        reasons.append(f"{n_fb} new feedback labels (threshold {needed})")

    meta = ModelRegistry(params=params).get_production()
    rep = monitoring.drift_report(meta["baseline_stats"] if meta else None,
                                  meta["version"] if meta else None)
    if rep.get("retrain_recommended"):
        reasons.append("drift detected: " + "; ".join(rep["reasons"]))
    if force:
        reasons.append("forced by user")
    return reasons


def notify_api(url):
    token = os.getenv("ADMIN_TOKEN")
    if not (url and token):
        return
    req = urllib.request.Request(url.rstrip("/") + "/admin/reload-model", method="POST",
                                 headers={"x-admin-token": token})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            print("API reload:", json.loads(r.read()))
    except Exception as exc:
        print("API reload failed:", exc)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--api-url", default=os.getenv("API_URL"))
    args = ap.parse_args()

    params = load_params()
    reasons = decide(params, args.force)
    if not reasons:
        print("No retraining trigger fired - nothing to do.")
        return 0

    print("RETRAINING TRIGGERED BY:")
    for r in reasons:
        print("  -", r)
    res = run(params, include_feedback=True)
    print_summary(res)
    print_registry()
    if res["promoted"]:
        notify_api(args.api_url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
