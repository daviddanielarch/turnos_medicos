# AWS Secrets Manager for sensitive data
resource "aws_secretsmanager_secret" "auth0_secret" {
  name        = "turnos-medicos/auth0-management-client-secret"
  description = "Auth0 Management Client Secret for Turnos Médicos"
}

resource "aws_secretsmanager_secret" "postgres_password" {
  name        = "turnos-medicos/postgres-password"
  description = "PostgreSQL password for Turnos Médicos"
}

# Password of turnos_app, the database user the API and the cron connect as.
# It owns the app's tables but is not a superuser; postgres is kept for
# administration and backups.
resource "aws_secretsmanager_secret" "postgres_app_password" {
  name        = "turnos-medicos/postgres-app-password"
  description = "Password of the turnos_app PostgreSQL user for Turnos Médicos"
}

# Fernet keys that encrypt the patients' Allende credentials, comma separated,
# newest first. Make one with:
#   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
resource "aws_secretsmanager_secret" "patient_credentials_keys" {
  name        = "turnos-medicos/patient-credentials-keys"
  description = "Fernet keys for the patients' Allende credentials in Turnos Médicos"
}

# Data sources to fetch secrets
data "aws_secretsmanager_secret_version" "auth0_secret" {
  secret_id = aws_secretsmanager_secret.auth0_secret.id
}

data "aws_secretsmanager_secret_version" "postgres_password" {
  secret_id = aws_secretsmanager_secret.postgres_password.id
}

data "aws_secretsmanager_secret_version" "patient_credentials_keys" {
  secret_id = aws_secretsmanager_secret.patient_credentials_keys.id
}

data "aws_secretsmanager_secret_version" "postgres_app_password" {
  secret_id = aws_secretsmanager_secret.postgres_app_password.id
}
