.PHONY: install validate train pipeline demo serve test lint mlflow-ui drift retrain simulate docker-up

install:      ## install everything
	pip install -r requirements-dev.txt
validate:     ## data validation
	python -m mlops.data_validation
train:        ## quick training run (tracked in MLflow)
	python -m mlops.train
pipeline:     ## full pipeline: validate -> train -> gate -> registry
	python -m mlops.pipeline
demo:         ## full model lifecycle demo (reset + 4 runs + rollback)
	python -m mlops.demo --reset
serve:        ## start the API
	ADMIN_TOKEN=demo-token uvicorn main:app --port 8001 --reload
test:         ## unit tests
	pytest -q
lint:
	ruff check .
mlflow-ui:    ## experiment tracking UI -> http://127.0.0.1:5000
	mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
drift:        ## drift report + plot from logged predictions
	python -m mlops.monitoring
retrain:      ## automated retraining (feedback / drift triggers)
	python -m mlops.retrain
simulate:     ## fake traffic: normal, then drifted
	python scripts/simulate_traffic.py --mode normal --n 150
	python scripts/simulate_traffic.py --mode drift --n 150
docker-up:
	cd .. && docker compose up --build
