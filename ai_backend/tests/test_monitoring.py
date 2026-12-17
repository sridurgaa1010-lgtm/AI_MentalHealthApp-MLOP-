from mlops import monitoring


def test_psi_identical_is_zero():
    d = {"a": .5, "b": .5}
    assert monitoring.psi(d, d) == 0


def test_psi_detects_shift():
    assert monitoring.psi({"a": .5, "b": .5}, {"a": .95, "b": .05}) > 0.25


def _logs(n, emotion="Happy", conf=0.9):
    return [{"endpoint": "chat", "emotion": emotion, "confidence": conf, "script": "Latin",
             "text_len": 30, "latency_ms": 2.0} for _ in range(n)]


BASELINE = {"class_distribution": {"Happy": .5, "Sad": .5}, "mean_confidence": .9,
            "confidence_histogram": [0, 0, 0, 0, 0, 0, 0, 0, 0, 1.0], "mean_text_length": 30}


def test_insufficient_data(monkeypatch):
    monkeypatch.setattr(monitoring, "read_recent", lambda n=None: _logs(3))
    assert monitoring.drift_report(BASELINE)["status"] == "insufficient_data"


def test_drift_flagged_when_labels_collapse(monkeypatch):
    monkeypatch.setattr(monitoring, "read_recent", lambda n=None: _logs(100, "Happy"))
    rep = monitoring.drift_report(BASELINE)
    assert rep["status"] == "drift" and rep["retrain_recommended"] is True


def test_low_confidence_triggers_drift(monkeypatch):
    logs = _logs(50, "Happy", 0.2) + _logs(50, "Sad", 0.2)
    monkeypatch.setattr(monitoring, "read_recent", lambda n=None: logs)
    rep = monitoring.drift_report(BASELINE)
    assert rep["status"] == "drift"
    assert rep["low_confidence_rate"] == 1.0


def test_prediction_log_does_not_store_raw_text(tmp_path, monkeypatch):
    monkeypatch.setattr(monitoring, "_log_path", lambda: tmp_path / "p.jsonl")
    monitoring.record_prediction("I feel very private things", "Sad", 0.9, 1, "ml_model", 0.001)
    content = (tmp_path / "p.jsonl").read_text()
    assert "private" not in content          # privacy: only hash + length stored
    assert "text_hash" in content
