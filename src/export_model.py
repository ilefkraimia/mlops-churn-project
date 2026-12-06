import os
import shutil

import mlflow.sklearn
from mlflow import MlflowClient

client = MlflowClient()
client.set_registered_model_alias(name="churn-predictor", alias="production", version="1")

if os.path.exists("models/production_model"):
    shutil.rmtree("models/production_model")

model = mlflow.sklearn.load_model("models:/churn-predictor@production")
mlflow.sklearn.save_model(model, "models/production_model")
print("Modele exporte avec succes dans models/production_model !")
