"""MLflow pyfunc wrapper so the registered model accepts a DataFrame
with a `text` column (the standard MLflow serving format)."""
import joblib
import mlflow.pyfunc


class EmotionPyfunc(mlflow.pyfunc.PythonModel):
    def load_context(self, context):
        self.model = joblib.load(context.artifacts["sklearn_model"])

    def predict(self, context, model_input, params=None):
        if hasattr(model_input, "columns"):
            texts = model_input["text"].astype(str).tolist()
        else:
            texts = [str(t) for t in model_input]
        return self.model.predict(texts)
