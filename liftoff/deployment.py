from typing import Mapping

# Where production serves the API and the web app. The Railway domains come
# second: apps installed before the move to secancelo.com.ar still run there,
# and notifications already sent link to the old API host.
API_HOSTS = ("api.secancelo.com.ar", "turnos-medicos.up.railway.app")
FRONTEND_ORIGINS = (
    "https://secancelo.com.ar",
    "https://turnos-medicos-web.up.railway.app",
)

# Start low: if HTTPS ever breaks, browsers stop insisting on it within a day
DEFAULT_HSTS_SECONDS = 24 * 60 * 60


def is_production(environ: Mapping[str, str]) -> bool:
    """Railway always sets RAILWAY_ENVIRONMENT_NAME; local runs and tests don't"""
    return bool(environ.get("RAILWAY_ENVIRONMENT_NAME"))


def hsts_seconds_from(environ: Mapping[str, str]) -> int:
    """
    How long browsers must use HTTPS for the API (Strict-Transport-Security),
    from DJANGO_HSTS_SECONDS. Zero outside production, which runs over HTTP.
    """
    if not is_production(environ):
        return 0
    return int(environ.get("DJANGO_HSTS_SECONDS", DEFAULT_HSTS_SECONDS))


def admin_enabled_from(environ: Mapping[str, str]) -> bool:
    """
    Whether to serve the Django admin, from DJANGO_ADMIN_ENABLED. On by
    default locally; off by default in production, where its login has no rate
    limit or second factor.
    """
    default = "false" if is_production(environ) else "true"
    return environ.get("DJANGO_ADMIN_ENABLED", default).strip().lower() == "true"


def allowed_hosts_from(environ: Mapping[str, str]) -> list[str]:
    """
    Hosts Django answers for: the production API hosts, the host Railway's
    healthchecks use, local runs, and any extra ones (a domain) listed
    comma separated in DJANGO_ALLOWED_HOSTS.
    """
    return [
        *API_HOSTS,
        "healthcheck.railway.app",
        "localhost",
        "127.0.0.1",
        *_comma_separated(environ.get("DJANGO_ALLOWED_HOSTS", "")),
    ]


def cors_allowed_origins_from(environ: Mapping[str, str]) -> list[str]:
    """
    Sites whose pages may call the API: the production web app, the Vite dev
    server, and any extra ones listed comma separated in CORS_ALLOWED_ORIGINS.
    """
    return [
        *FRONTEND_ORIGINS,
        "http://localhost:5173",
        *_comma_separated(environ.get("CORS_ALLOWED_ORIGINS", "")),
    ]


def _comma_separated(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]
