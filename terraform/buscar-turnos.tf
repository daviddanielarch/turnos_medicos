resource "railway_service" "buscar_turnos" {
  name          = "Buscar turnos"
  project_id    = railway_project.allende-turnos.id
  cron_schedule = "*/5 * * * *"
  config_path   = "terraform/configs/buscar_turnos.json"

  lifecycle {
    ignore_changes = [
      regions
    ]
  }
}

resource "railway_variable" "buscar_turnos_vars" {
  for_each = {
    # Encrypts the patients' Allende credentials
    "PATIENT_CREDENTIALS_KEYS" = data.aws_secretsmanager_secret_version.patient_credentials_keys.secret_string

    # Database Configuration
    "PGDATABASE" = "railway"
    "PGHOST"     = "postgres.railway.internal"
    "PGPORT"     = "5432"
    "PGUSER"     = "turnos_app"
    "PGPASSWORD" = data.aws_secretsmanager_secret_version.postgres_app_password.secret_string
  }

  service_id     = railway_service.buscar_turnos.id
  environment_id = railway_environment.production.id
  name           = each.key
  value          = each.value
}
