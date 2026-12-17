# MLOps in Supportify

| Concept | Where |
|---|---|
| Training pipeline with data validation | `ai_backend/train_emotion_model.py` |
| Parameters kept out of code | `ai_backend/params.json` |
| Experiment tracking (file based) | `ai_backend/experiments.jsonl` |
| Data fingerprinting (SHA-256, not full data versioning) | each run record |
| Cross-validation and quality gate | `train_emotion_model.py` |
| Model serialization and serving (FastAPI) | `models/emotion_model.pkl`, `/predict-emotion` |
| Automated tests | `ai_backend/tests/` |
| CI (train, test, build) | `.github/workflows/mlops.yml` |
| Containerization | `ai_backend/Dockerfile` |
| Monitoring and basic label drift | `ai_backend/monitoring.py`, `/metrics`, `/health` |

Not implemented: model registry, cloud deployment (CD), automatic retraining, DVC/MLflow.

## Current model status
5-fold macro F1 is about 0.17, no better than a random baseline (about 0.20), on 96 rows.
The gate therefore does not save new models. The committed `.pkl` predates the gate.
`/chat` uses keyword detection plus Gemini, not this model.

## Run (inside ai_backend)
    pip install -r requirements.txt
    python train_emotion_model.py
    python -m unittest discover -s tests
    uvicorn main:app --port 8001     # needs GEMINI_API_KEY in .env
