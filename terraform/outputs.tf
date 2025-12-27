output "airflow_url" {
  description = "Airflow Web UI URL"
  value       = "http://localhost:${var.airflow_port}"
}

output "mlflow_url" {
  description = "MLflow UI URL"
  value       = "http://localhost:${var.mlflow_port}"
}

output "mailhog_url" {
  description = "MailHog UI URL"
  value       = "http://localhost:${var.mailhog_port}"
}
