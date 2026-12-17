"""
MLOps concept: AUTOMATED, REPRODUCIBLE ML PIPELINE
One command runs the whole workflow:

   [1] data validation  ->  [2] train + tune + evaluate  ->  [3] quality gate
   ->  [4] register / promote model  ->  [5] drift status of what is live

Run:  python -m mlops.pipeline            (same stages are declared in dvc.yaml)
"""
import argparse
import sys
import time

from mlops import monitoring
from mlops.config import load_params
from mlops.registry import ModelRegistry, print_registry
from mlops.train import print_summary, run


def banner(n, title):
    print(f"\n{'#' * 70}\n# STAGE {n}: {title}\n{'#' * 70}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-tune", action="store_true")
    ap.add_argument("--no-feedback", action="store_true")
    ap.add_argument("--strict", action="store_true",
                    help="exit with code 2 when the quality gate rejects the model (CI)")
    args = ap.parse_args(argv)

    t0 = time.time()
    params = load_params()

    banner(1, "Data validation, cleaning & versioning")
    banner(2, "Training, hyper-parameter tuning, evaluation (tracked in MLflow)")
    try:
        res = run(params, tune=False if args.no_tune else None,
                  include_feedback=False if args.no_feedback else None)
    except RuntimeError as exc:
        print("PIPELINE STOPPED:", exc)
        return 1
    print_summary(res)

    banner(3, "Model registry")
    print_registry()

    banner(4, "Post-deployment monitoring status")
    meta = ModelRegistry(params=params).get_production()
    rep = monitoring.drift_report(meta["baseline_stats"] if meta else None,
                                  meta["version"] if meta else None)
    print("drift status:", rep["status"], "-", rep.get("note", ""))

    print(f"\nPipeline finished in {time.time() - t0:.1f}s")
    if args.strict and not res["gate"]["passed"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
