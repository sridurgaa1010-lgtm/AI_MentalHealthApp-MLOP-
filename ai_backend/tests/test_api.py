import pytest
from fastapi.testclient import TestClient
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

import main
import ml_emotion_service as svc
from mlops import feedback as fb
from mlops import monitoring


@pytest.fixture()
def client(tmp_path, monkeypatch):
    model = Pipeline([("t", TfidfVectorizer()), ("c", LogisticRegression(C=50))])
    model.fit(["i am happy", "so happy today", "i am sad", "very sad now", "angry man", "so angry"],
              ["Happy", "Happy", "Sad", "Sad", "Angry", "Angry"])
    monkeypatch.setitem(svc._state, "model", model)
    monkeypatch.setitem(svc._state, "meta", {"version": 7, "stage": "Production", "metrics": {"macro_f1": .8},
                                             "baseline_stats": {}})
    monkeypatch.setitem(svc._state, "loaded", True)
    monkeypatch.setattr(monitoring, "_log_path", lambda: tmp_path / "pred.jsonl")
    monkeypatch.setattr(fb, "_path", lambda: tmp_path / "feedback.csv")
    monkeypatch.setattr(main, "generate_reply", lambda *a, **k: {
        "reply": "mock reply", "response_language": "English", "response_style": "mock"})
    with TestClient(main.app) as c:
        yield c


def test_health_and_ready(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json()["model_version"] == 7


def test_model_info(client):
    info = client.get("/model-info").json()
    assert info["version"] == 7 and info["stage"] == "Production"


def test_predict_emotion_logs_prediction(client, tmp_path):
    r = client.post("/predict-emotion", json={"message": "i am so happy"})
    assert r.status_code == 200 and r.json()["emotion"] == "Happy"
    assert r.json()["model_version"] == 7
    assert (tmp_path / "pred.jsonl").exists()


def test_chat_uses_model_and_reports_source(client):
    r = client.post("/chat", json={"message": "i am so happy today", "language": "English"})
    body = r.json()
    assert r.status_code == 200
    assert body["reply"] == "mock reply"
    assert body["emotion_model_version"] == 7
    assert body["emotion_source"] in ("ml_model", "keyword_fallback")


def test_feedback_requires_consent_and_valid_label(client, tmp_path):
    assert client.post("/feedback", json={"message": "x y", "correct_emotion": "Sad"}).status_code == 400
    bad = client.post("/feedback", json={"message": "x y", "correct_emotion": "Nope", "consent": True})
    assert bad.status_code == 422
    ok = client.post("/feedback", json={"message": "x y", "correct_emotion": "sad", "consent": True})
    assert ok.status_code == 200 and ok.json()["feedback_total"] == 1


def test_admin_endpoints_are_protected(client, monkeypatch):
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    assert client.post("/admin/reload-model").status_code == 403
    monkeypatch.setenv("ADMIN_TOKEN", "secret")
    assert client.post("/admin/reload-model", headers={"x-admin-token": "wrong"}).status_code == 401


def test_prometheus_metrics_exposed(client):
    client.post("/predict-emotion", json={"message": "i am so sad"})
    text = client.get("/metrics").text
    assert "supportify_predictions_total" in text
    assert "supportify_http_requests_total" in text
    assert "supportify_model_version" in text


def test_drift_endpoint(client):
    assert client.get("/monitoring/drift").json()["status"] == "insufficient_data"
