variable "airflow_port" {
  description = "External port for Airflow webserver"
  type        = number
  default     = 8080
}

variable "mlflow_port" {
  description = "External port for MLflow UI"
  type        = number
  default     = 5001
}

variable "mailhog_port" {
  description = "External port for MailHog UI"
  type        = number
  default     = 8025
}

variable "model_version" {
  description = "Model version for deployment"
  type        = string
  default     = "v1.0.0"
}

variable "quality_threshold" {
  description = "Minimum accuracy threshold for deployment"
  type        = string
  default     = "0.8"
}
