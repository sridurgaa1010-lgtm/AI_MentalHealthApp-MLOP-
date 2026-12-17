"""Central configuration loader (params.yaml + environment overrides)."""
import os
from pathlib import Path

import yaml

BASE_DIR = Path(__file__).resolve().parents[1]          # .../ai_backend
PARAMS_PATH = BASE_DIR / "params.yaml"


def load_params(path=None) -> dict:
    with open(path or PARAMS_PATH, encoding="utf-8") as f:
        params = yaml.safe_load(f)

    # Environment overrides (used by Docker / CI)
    uri = os.getenv("MLFLOW_TRACKING_URI")
    if uri:
        params["mlflow"]["tracking_uri"] = uri
    return params


def resolve(relative_path: str) -> Path:
    """Resolve a path from params.yaml relative to the backend folder."""
    p = Path(relative_path)
    return p if p.is_absolute() else BASE_DIR / p
