terraform {
  required_version = ">= 1.0.0"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {
  host = "unix:///var/run/docker.sock"
}

resource "docker_network" "mlops_network" {
  name = "mlops-network"
}

resource "docker_volume" "postgres_data" {
  name = "postgres-data"
}

resource "docker_volume" "mlflow_data" {
  name = "mlflow-data"
}

resource "docker_volume" "airflow_logs" {
  name = "airflow-logs"
}

resource "docker_image" "postgres" {
  name         = "postgres:13"
  keep_locally = true
}

resource "docker_image" "airflow" {
  name         = "apache/airflow:2.7.0"
  keep_locally = true
}

resource "docker_image" "mlflow" {
  name         = "ghcr.io/mlflow/mlflow:v2.9.0"
  keep_locally = true
}

resource "docker_image" "mailhog" {
  name         = "mailhog/mailhog:v1.0.1"
  keep_locally = true
}

resource "docker_container" "postgres" {
  name  = "mlops-postgres"
  image = docker_image.postgres.image_id

  env = [
    "POSTGRES_USER=airflow",
    "POSTGRES_PASSWORD=airflow",
    "POSTGRES_DB=airflow",
  ]

  volumes {
    volume_name    = docker_volume.postgres_data.name
    container_path = "/var/lib/postgresql/data"
  }

  networks_advanced {
    name = docker_network.mlops_network.name
  }

  healthcheck {
    test     = ["CMD", "pg_isready", "-U", "airflow"]
    interval = "5s"
    retries  = 5
  }

  restart = "unless-stopped"
}

resource "docker_container" "mlflow" {
  name  = "mlops-mlflow"
  image = docker_image.mlflow.image_id

  command = [
    "mlflow", "server",
    "--host", "0.0.0.0",
    "--port", "5001",
    "--backend-store-uri", "sqlite:///mlflow.db",
    "--default-artifact-root", "/mlflow/artifacts"
  ]

  ports {
    internal = 5001
    external = var.mlflow_port
  }

  volumes {
    volume_name    = docker_volume.mlflow_data.name
    container_path = "/mlflow"
  }

  networks_advanced {
    name = docker_network.mlops_network.name
  }

  restart = "unless-stopped"
}

resource "docker_container" "mailhog" {
  name  = "mlops-mailhog"
  image = docker_image.mailhog.image_id

  ports {
    internal = 1025
    external = 1025
  }

  ports {
    internal = 8025
    external = var.mailhog_port
  }

  networks_advanced {
    name = docker_network.mlops_network.name
  }

  restart = "unless-stopped"
}

resource "docker_container" "airflow" {
  name  = "mlops-airflow"
  image = docker_image.airflow.image_id

  env = [
    "AIRFLOW__CORE__EXECUTOR=LocalExecutor",
    "AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=postgresql+psycopg2://airflow:airflow@mlops-postgres/airflow",
    "AIRFLOW__CORE__FERNET_KEY=",
    "AIRFLOW__CORE__LOAD_EXAMPLES=False",
    "AIRFLOW__SMTP__SMTP_HOST=mlops-mailhog",
    "AIRFLOW__SMTP__SMTP_PORT=1025",
    "AIRFLOW__SMTP__SMTP_STARTTLS=False",
    "AIRFLOW__SMTP__SMTP_SSL=False",
    "AIRFLOW__SMTP__SMTP_MAIL_FROM=airflow@example.com",
    "MODEL_VERSION=${var.model_version}",
    "MLFLOW_TRACKING_URI=http://mlops-mlflow:5001",
    "QUALITY_THRESHOLD=${var.quality_threshold}",
    "_PIP_ADDITIONAL_REQUIREMENTS=mlflow==2.9.0",
  ]

  ports {
    internal = 8080
    external = var.airflow_port
  }

  volumes {
    volume_name    = docker_volume.airflow_logs.name
    container_path = "/opt/airflow/logs"
  }

  networks_advanced {
    name = docker_network.mlops_network.name
  }

  command = ["standalone"]

  restart = "unless-stopped"

  depends_on = [
    docker_container.postgres,
    docker_container.mlflow,
    docker_container.mailhog,
  ]
}
