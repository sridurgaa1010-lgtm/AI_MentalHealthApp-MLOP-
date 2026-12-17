import json

import pytest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from mlops.registry import ModelRegistry
from mlops.train import quality_gate, run


def _tiny_model():
    m = Pipeline([("t", TfidfVectorizer()), ("c", LogisticRegression())])
    m.fit(["happy day", "sad day", "angry man", "happy man", "sad man", "angry day"],
          ["Happy", "Sad", "Angry", "Happy", "Sad", "Angry"])
    return m


GOOD = {"passed": True}
BAD = {"passed": False}


def test_registry_versioning_and_promotion(tmp_params):
    reg = ModelRegistry(params=tmp_params)
    v1 = reg.register(_tiny_model(), {"accuracy": .8, "macro_f1": .8}, {}, "hash1", gate=GOOD)
    v2 = reg.register(_tiny_model(), {"accuracy": .9, "macro_f1": .9}, {}, "hash2", gate=GOOD)
    assert (v1["version"], v2["version"]) == (1, 2)
    assert v1["stage"] == v2["stage"] == "Staging"

    reg.promote(1)
    assert reg.get_production()["version"] == 1
    reg.promote(2)
    assert reg.get_production()["version"] == 2
    assert reg.get_version(1)["stage"] == "Archived"      # old champion archived


def test_rollback_restores_previous_version(tmp_params):
    reg = ModelRegistry(params=tmp_params)
    reg.register(_tiny_model(), {"accuracy": .8, "macro_f1": .8}, {}, "h1", gate=GOOD)
    reg.register(_tiny_model(), {"accuracy": .9, "macro_f1": .9}, {}, "h2", gate=GOOD)
    reg.promote(1)
    reg.promote(2)
    reg.rollback()
    assert reg.get_production()["version"] == 1


def test_rejected_model_cannot_be_promoted(tmp_params):
    reg = ModelRegistry(params=tmp_params)
    meta = reg.register(_tiny_model(), {"accuracy": .1, "macro_f1": .1}, {}, "h", gate=BAD)
    assert meta["stage"] == "Rejected"
    with pytest.raises(ValueError):
        reg.promote(meta["version"])


def test_rollback_without_history_raises(tmp_params):
    reg = ModelRegistry(params=tmp_params)
    reg.register(_tiny_model(), {"accuracy": .8, "macro_f1": .8}, {}, "h1", gate=GOOD)
    reg.promote(1)
    with pytest.raises(RuntimeError):
        reg.rollback()


def test_loaded_model_predicts(tmp_params):
    reg = ModelRegistry(params=tmp_params)
    reg.register(_tiny_model(), {"accuracy": .8, "macro_f1": .8}, {}, "h1", gate=GOOD)
    reg.promote(1)
    model, meta = reg.load_production()
    assert model.predict(["happy day"])[0] == "Happy"
    assert meta["version"] == 1


def test_quality_gate_logic(tmp_params):
    good = {"accuracy": 0.9, "macro_f1": 0.9}
    assert quality_gate(good, tmp_params, None)["passed"]
    assert not quality_gate({"accuracy": 0.1, "macro_f1": 0.1}, tmp_params, None)["passed"]
    champion = {"version": 1, "metrics": {"macro_f1": 0.95}}
    assert not quality_gate({"accuracy": .8, "macro_f1": .8}, tmp_params, champion)["passed"]


def test_full_training_run_registers_and_promotes(tmp_params):
    res = run(tmp_params, tune=False, tracking=False)
    assert res["metrics"]["accuracy"] >= 0.3
    assert res["gate"]["passed"] and res["promoted"]
    reg = ModelRegistry(params=tmp_params)
    assert reg.get_production()["version"] == res["version"]
    reports = tmp_params["reports_dir"]
    for name in ("metrics.json", "confusion_matrix.png", "classification_report.json",
                 "data_validation.json"):
        assert (__import__("pathlib").Path(reports) / name).exists()
    json.load(open(__import__("pathlib").Path(reports) / "metrics.json"))


def test_training_is_reproducible(tmp_params):
    a = run(tmp_params, tune=False, tracking=False, register=False)["metrics"]
    b = run(tmp_params, tune=False, tracking=False, register=False)["metrics"]
    assert a["accuracy"] == b["accuracy"] and a["macro_f1"] == b["macro_f1"]


def test_training_refuses_bad_data(tmp_params):
    tmp_params["data"]["min_rows"] = 10_000
    with pytest.raises(RuntimeError):
        run(tmp_params, tune=False, tracking=False)
