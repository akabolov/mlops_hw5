import os
import json
import random
from datetime import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.email import EmailOperator
from airflow.operators.empty import EmptyOperator

MODEL_VERSION = os.getenv("MODEL_VERSION", "v1.0.0")
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow:5001")
QUALITY_THRESHOLD = float(os.getenv("QUALITY_THRESHOLD", "0.8"))


def load_data(**context):
    print("Loading training data...")
    data_info = {
        "samples": 10000,
        "features": 50,
        "source": "data_warehouse"
    }
    context["ti"].xcom_push(key="data_info", value=data_info)
    print(f"Data loaded: {data_info}")


def train_model(**context):
    print(f"Training model version {MODEL_VERSION}...")
    model_info = {
        "version": MODEL_VERSION,
        "algorithm": "RandomForest",
        "parameters": {"n_estimators": 100, "max_depth": 10}
    }
    context["ti"].xcom_push(key="model_info", value=model_info)
    print(f"Model trained: {model_info}")


def evaluate_model(**context):
    print("Evaluating model...")
    metrics = {
        "accuracy": round(random.uniform(0.75, 0.95), 4),
        "precision": round(random.uniform(0.70, 0.92), 4),
        "recall": round(random.uniform(0.72, 0.90), 4),
        "f1_score": round(random.uniform(0.71, 0.91), 4)
    }
    context["ti"].xcom_push(key="metrics", value=metrics)
    print(f"Metrics: {json.dumps(metrics, indent=2)}")


def register_metrics(**context):
    metrics = context["ti"].xcom_pull(key="metrics", task_ids="evaluate_model")
    print(f"Registering metrics to MLflow at {MLFLOW_TRACKING_URI}")
    print(f"Metrics registered: {metrics}")
    try:
        import mlflow
        mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
        mlflow.set_experiment("ml_retrain_pipeline")
        with mlflow.start_run(run_name=f"model_{MODEL_VERSION}"):
            for metric_name, metric_value in metrics.items():
                mlflow.log_metric(metric_name, metric_value)
            mlflow.log_param("model_version", MODEL_VERSION)
        print("Metrics successfully logged to MLflow")
    except Exception as e:
        print(f"MLflow logging skipped: {e}")


def check_quality(**context):
    metrics = context["ti"].xcom_pull(key="metrics", task_ids="evaluate_model")
    accuracy = metrics.get("accuracy", 0)
    print(f"Quality check: accuracy={accuracy}, threshold={QUALITY_THRESHOLD}")
    if accuracy >= QUALITY_THRESHOLD:
        print("Quality check PASSED - proceeding to deploy")
        return "deploy_model"
    else:
        print("Quality check FAILED - skipping deploy")
        return "skip_deploy"


def deploy_model(**context):
    metrics = context["ti"].xcom_pull(key="metrics", task_ids="evaluate_model")
    print(f"Deploying model {MODEL_VERSION} to production...")
    print(f"Model metrics: {metrics}")
    try:
        import mlflow
        mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
        mlflow.set_experiment("ml_retrain_pipeline")
        client = mlflow.tracking.MlflowClient()
        print(f"Model {MODEL_VERSION} registered in MLflow")
    except Exception as e:
        print(f"MLflow registration skipped: {e}")
    print(f"Model {MODEL_VERSION} deployed successfully")
    context["ti"].xcom_push(key="deploy_status", value="success")


def skip_deploy(**context):
    print(f"Deployment skipped due to quality check failure")
    context["ti"].xcom_push(key="deploy_status", value="skipped")


with DAG(
    dag_id="ml_retrain_pipeline",
    start_date=datetime(2025, 1, 1),
    schedule_interval="@daily",
    catchup=False,
    default_args={
        "owner": "mlops-team",
        "retries": 1,
    },
    tags=["ml", "retrain", "production"],
) as dag:

    load = PythonOperator(
        task_id="load_data",
        python_callable=load_data,
    )

    train = PythonOperator(
        task_id="train_model",
        python_callable=train_model,
    )

    evaluate = PythonOperator(
        task_id="evaluate_model",
        python_callable=evaluate_model,
    )

    register = PythonOperator(
        task_id="register_metrics",
        python_callable=register_metrics,
    )

    quality_check = BranchPythonOperator(
        task_id="check_quality",
        python_callable=check_quality,
    )

    deploy = PythonOperator(
        task_id="deploy_model",
        python_callable=deploy_model,
    )

    skip = PythonOperator(
        task_id="skip_deploy",
        python_callable=skip_deploy,
    )

    join = EmptyOperator(
        task_id="join",
        trigger_rule="none_failed_min_one_success",
    )

    notify = EmailOperator(
        task_id="notify_success",
        to="mlops-team@example.com",
        subject=f"ML Pipeline completed - {MODEL_VERSION}",
        html_content=f"""
        <h3>ML Pipeline Report</h3>
        <p>Model version: <b>{MODEL_VERSION}</b></p>
        <p>Pipeline completed at: {{{{ ts }}}}</p>
        <p>Check Airflow UI for details.</p>
        """,
        trigger_rule="none_failed_min_one_success",
    )

    load >> train >> evaluate >> register >> quality_check
    quality_check >> [deploy, skip] >> join >> notify
