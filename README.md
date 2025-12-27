# ML Retrain Pipeline

Automated model retraining pipeline with quality checks, MLflow integration, and email notifications.

## Screenshots

### Airflow DAGs List
![Airflow DAGs List](screenshots/Screenshot%202025-12-27%20at%2011.56.21.png)
*Список DAG в Airflow UI — ml_retrain_pipeline с тегами ml, production, retrain*

### Airflow DAG Details
![Airflow DAG Details](screenshots/Screenshot%202025-12-27%20at%2011.54.08.png)
*Детали DAG: успешный запуск всех 9 тасков, статистика выполнения*

### MLflow Metrics
![MLflow Metrics](screenshots/Screenshot%202025-12-27%20at%2011.55.50.png)
*MLflow UI с метриками модели v2.3.1: accuracy=0.87, f1_score=0.85, precision=0.73, recall=0.86*

### Email Notification (MailHog)
![Email Notification](screenshots/Screenshot%202025-12-27%20at%2011.55.57.png)
*Email уведомление о завершении пайплайна в MailHog*

## Overview

This project implements an MLOps pipeline using Apache Airflow that:
- Loads training data
- Trains a model
- Evaluates model metrics
- Registers metrics in MLflow
- Checks quality threshold before deployment
- Deploys model only if quality check passes
- Sends email notification on completion

Notification method: Email (EmailOperator)

## DAG Structure

```
load_data -> train_model -> evaluate_model -> register_metrics -> check_quality
                                                                       |
                                              +------------------------+------------------------+
                                              |                                                 |
                                        deploy_model                                      skip_deploy
                                              |                                                 |
                                              +------------------------+------------------------+
                                                                       |
                                                                     join
                                                                       |
                                                                notify_success
```

Key features:
- BranchPythonOperator for conditional deployment
- Quality threshold check (default: accuracy >= 0.8)
- MLflow metrics registration
- Email notification on completion

## Project Structure

```
airflow_project/
  dags/
    ml_retrain_pipeline.py      # Main DAG file
  terraform/
    main.tf                     # Infrastructure configuration
    variables.tf                # Terraform variables
    outputs.tf                  # Output values
    terraform.tfvars.example    # Example variables
  .github/
    workflows/
      ci-cd.yml                 # CI/CD pipeline
  docker-compose.yml            # Docker Compose configuration
  .env.example                  # Environment variables example
  README.md                     # This file
```

## Quick Start with Docker Compose

### 1. Clone and configure

```bash
cd airflow_project
cp .env.example .env
```

### 2. Create required directories

```bash
mkdir -p logs plugins
```

### 3. Start services

```bash
docker compose up -d
```

### 4. Access services

- Airflow UI: http://localhost:8080 (admin / admin)
- MLflow UI: http://localhost:5001
- MailHog UI: http://localhost:8025 (view sent emails)

### 5. Run the pipeline

1. Open Airflow UI
2. Enable DAG "ml_retrain_pipeline"
3. Trigger DAG manually or wait for scheduled run
4. Check MailHog for email notifications

### 6. Stop services

```bash
docker compose down
```

## Terraform Deployment

### 1. Configure variables

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

### 2. Initialize and apply

```bash
terraform init
terraform plan
terraform apply
```

### 3. Copy DAG to container

```bash
docker cp ../dags/ml_retrain_pipeline.py mlops-airflow:/opt/airflow/dags/
```

### 4. Destroy infrastructure

```bash
terraform destroy
```

## CI/CD Pipeline

GitHub Actions workflow includes:

1. **validate-dag**: Validates DAG Python syntax
2. **terraform-validate**: Checks Terraform format and configuration
3. **docker-compose-validate**: Validates docker-compose.yml
4. **deploy**: Runs on merge to main branch

### Setup GitHub Actions

Add repository variable:
- MODEL_VERSION: Model version (e.g., v2.3.1)

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| MODEL_VERSION | Model version string | v1.0.0 |
| QUALITY_THRESHOLD | Minimum accuracy for deployment | 0.8 |
| MLFLOW_TRACKING_URI | MLflow server URL | http://mlflow:5001 |

### Email Configuration

Default: Uses MailHog (local email testing)

For production SMTP:
```bash
export SMTP_HOST=smtp.gmail.com
export SMTP_PORT=587
export SMTP_USER=your-email@gmail.com
export SMTP_PASSWORD=your-app-password
export SMTP_MAIL_FROM=your-email@gmail.com
```

## Testing

### Test individual tasks

```bash
docker exec mlops-airflow airflow tasks test ml_retrain_pipeline load_data 2025-01-01
docker exec mlops-airflow airflow tasks test ml_retrain_pipeline train_model 2025-01-01
docker exec mlops-airflow airflow tasks test ml_retrain_pipeline evaluate_model 2025-01-01
docker exec mlops-airflow airflow tasks test ml_retrain_pipeline check_quality 2025-01-01
```

### Validate DAG locally

```bash
python -c "from dags.ml_retrain_pipeline import dag; print('OK')"
```

### Validate Terraform

```bash
cd terraform
terraform init -backend=false
terraform validate
```

## Troubleshooting

1. **DAG not visible**: Check file permissions and syntax errors
2. **Email not received**: Check MailHog UI at http://localhost:8025
3. **Quality check fails**: Adjust QUALITY_THRESHOLD or check model metrics
4. **MLflow errors**: Verify MLFLOW_TRACKING_URI and network connectivity
5. **Docker errors**: Ensure Docker daemon is running
