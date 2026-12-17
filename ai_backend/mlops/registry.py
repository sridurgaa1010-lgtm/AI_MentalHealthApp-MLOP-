"""
MLOps concept: MODEL REGISTRY + VERSIONING + STAGE PROMOTION + ROLLBACK
-----------------------------------------------------------------------
Every trained model becomes an immutable, numbered version:

    models/registry/registry.json     <- index (which version is Production)
    models/registry/v1/model.joblib   <- the model artifact
    models/registry/v1/metadata.json  <- metrics, params, data hash, git commit ...

Stages:  Staging -> Production -> Archived      (or Rejected by the quality gate)

The API only ever loads the *Production* version, so deploying a new model
(or rolling back) is just changing a pointer - no code change.
"""
import json
import os
import shutil
import tempfile
import threading
from pathlib import Path

import joblib
import sklearn

from mlops.config import load_params, resolve
from mlops.utils import utcnow

_lock = threading.Lock()


class ModelRegistry:
    def __init__(self, root=None, params=None):
        self.params = params or load_params()
        self.root = Path(root) if root else resolve(self.params["registry"]["root"])
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "registry.json"
        self.legacy_path = resolve(self.params["registry"]["legacy_export_path"])

    # ---------- index helpers ----------
    def _load(self) -> dict:
        if self.index_path.exists():
            with open(self.index_path, encoding="utf-8") as f:
                return json.load(f)
        return {
            "model_name": self.params["mlflow"]["registered_model_name"],
            "production_version": None,
            "versions": [],
        }

    def _save(self, index: dict):
        # atomic write so a crash can never corrupt the registry
        fd, tmp = tempfile.mkstemp(dir=self.root, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(index, f, indent=2, ensure_ascii=False)
        os.replace(tmp, self.index_path)

    # ---------- public API ----------
    def list_versions(self) -> list:
        return self._load()["versions"]

    def get_version(self, version: int) -> dict:
        for v in self._load()["versions"]:
            if v["version"] == version:
                return v
        raise KeyError(f"model version {version} not found")

    def get_production(self):
        index = self._load()
        pv = index["production_version"]
        if pv is None:
            return None
        return self.get_version(pv)

    def register(self, model, metrics: dict, params_used: dict, data_hash: str,
                 mlflow_run_id: str = None, git_commit: str = "unknown",
                 baseline_stats: dict = None, gate: dict = None) -> dict:
        """Store a new immutable version. Stage is decided by the quality gate."""
        with _lock:
            index = self._load()
            version = max([v["version"] for v in index["versions"]], default=0) + 1
            vdir = self.root / f"v{version}"
            vdir.mkdir(parents=True, exist_ok=True)
            joblib.dump(model, vdir / "model.joblib")

            passed = bool(gate and gate.get("passed"))
            meta = {
                "version": version,
                "stage": "Staging" if passed else "Rejected",
                "created_at": utcnow(),
                "metrics": metrics,
                "params": params_used,
                "data_version_hash": data_hash,
                "git_commit": git_commit,
                "mlflow_run_id": mlflow_run_id,
                "sklearn_version": sklearn.__version__,
                "baseline_stats": baseline_stats or {},
                "quality_gate": gate or {},
                "artifact": f"v{version}/model.joblib",
            }
            with open(vdir / "metadata.json", "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)

            index["versions"].append(meta)
            self._save(index)
            return meta

    def promote(self, version: int) -> dict:
        """Make `version` the Production model (previous one is Archived)."""
        with _lock:
            index = self._load()
            target = None
            for v in index["versions"]:
                if v["version"] == version:
                    target = v
            if target is None:
                raise KeyError(f"model version {version} not found")
            if target["stage"] == "Rejected":
                raise ValueError("a version rejected by the quality gate cannot be promoted")

            for v in index["versions"]:
                if v["stage"] == "Production":
                    v["stage"] = "Archived"
            target["stage"] = "Production"
            target["promoted_at"] = utcnow()
            index["production_version"] = version
            self._save(index)
            self._export_legacy(target)
            return target

    def rollback(self) -> dict:
        """Re-promote the most recent Archived version."""
        index = self._load()
        current = index["production_version"]
        candidates = [v for v in index["versions"]
                      if v["stage"] == "Archived" and v["version"] != current]
        if not candidates:
            raise RuntimeError("no archived version available for rollback")
        previous = max(candidates, key=lambda v: v["version"])
        return self.promote(previous["version"])

    def load_model(self, version: int):
        meta = self.get_version(version)
        if meta.get("sklearn_version") != sklearn.__version__:
            print(f"[registry] WARNING: model trained with scikit-learn "
                  f"{meta.get('sklearn_version')}, running {sklearn.__version__}")
        return joblib.load(self.root / meta["artifact"]), meta

    def load_production(self):
        meta = self.get_production()
        if meta is None:
            return None, None
        return self.load_model(meta["version"])

    # ---------- backwards compatibility ----------
    def _export_legacy(self, meta: dict):
        """Keep models/emotion_model.pkl in sync so older scripts still work."""
        self.legacy_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.root / meta["artifact"], self.legacy_path)


def print_registry():
    reg = ModelRegistry()
    versions = reg.list_versions()
    print(f"\nMODEL REGISTRY  ({reg.root})")
    print("=" * 86)
    print(f"{'ver':<5}{'stage':<12}{'accuracy':<10}{'macro_f1':<10}{'data_hash':<14}{'created_at':<26}")
    print("-" * 86)
    for v in versions:
        m = v["metrics"]
        print(f"v{v['version']:<4}{v['stage']:<12}{m.get('accuracy', 0):<10.3f}"
              f"{m.get('macro_f1', 0):<10.3f}{v['data_version_hash'][:12]:<14}{v['created_at']:<26}")
    print("=" * 86)


if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        print_registry()
    elif cmd == "promote":
        ModelRegistry().promote(int(sys.argv[2]))
        print_registry()
    elif cmd == "rollback":
        ModelRegistry().rollback()
        print_registry()
    else:
        print("usage: python -m mlops.registry [list | promote <version> | rollback]")
