"""
One-command demo of the model lifecycle (great for screenshots / viva).

  python -m mlops.demo --reset

  Run A  small original dataset  -> weak model   -> REJECTED by quality gate
  Run B  expanded dataset (v2)   -> good model   -> PROMOTED to Production
  Run C  weaker 'challenger'     -> (no tuning, C=0.1) -> REJECTED (worse than champion)
  Run D  improved challenger     -> PROMOTED, old model Archived
  Then   registry table + rollback demo
"""
import argparse
import copy
import shutil

from mlops.config import load_params, resolve
from mlops.registry import ModelRegistry, print_registry
from mlops.train import print_summary, run


def reset():
    for rel in ["mlflow.db", "mlruns", "models/registry", "reports", "logs",
                "data/feedback/feedback.csv"]:
        p = resolve(rel)
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        elif p.exists():
            p.unlink()
    print("workspace reset")


def title(t):
    print(f"\n{'=' * 70}\n{t}\n{'=' * 70}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    args = ap.parse_args()
    if args.reset:
        reset()

    base = load_params()

    title("RUN A - only the original 96-row dataset")
    pa = copy.deepcopy(base)
    pa["data"]["paths"] = pa["data"]["paths"][:2]
    pa["data"]["include_feedback"] = False
    print_summary(run(pa))

    title("RUN B - expanded dataset v2 (360 rows) + hyper-parameter tuning")
    pb = copy.deepcopy(base)
    pb["data"]["include_feedback"] = False
    print_summary(run(pb))

    title("RUN C - weak challenger (no tuning, very strong regularisation C=0.1)")
    pc = copy.deepcopy(pb)
    pc["model"]["classifier"]["C"] = 0.1
    pc["tuning"]["enabled"] = False
    print_summary(run(pc))

    title("RUN D - improved challenger (wider search: C up to 300, n-grams 2-6)")
    pd_ = copy.deepcopy(pb)
    pd_["tuning"]["param_grid"] = {
        "tfidf__ngram_range": [[2, 5], [2, 6]],
        "classifier__C": [30.0, 100.0, 300.0],
    }
    print_summary(run(pd_))

    print_registry()
    reg = ModelRegistry(params=base)
    title("ROLLBACK DEMO")
    try:
        reg.rollback()
        print("rolled back ->", reg.get_production()["version"])
        newest = max(v["version"] for v in reg.list_versions() if v["stage"] != "Rejected")
        reg.promote(newest)
        print("re-promoted newest good model -> v", reg.get_production()["version"])
    except RuntimeError as exc:
        print("rollback skipped:", exc)
    print_registry()


if __name__ == "__main__":
    main()
