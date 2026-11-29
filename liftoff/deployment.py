from typing import Mapping

# Where production serves the API and the web app
API_HOST = "turnos-medicos.up.railway.app"
FRONTEND_ORIGIN = "https://turnos-medicos-web.up.railway.app"


def allowed_hosts_from(environ: Mapping[str, str]) -> list[str]:
    """
    Hosts Django answers for: the production API, the host Railway's
    healthchecks use, local runs, and any extra ones (a custom domain) listed
    comma separated in DJANGO_ALLOWED_HOSTS.
    """
    return [
        API_HOST,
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
        FRONTEND_ORIGIN,
        "http://localhost:5173",
        *_comma_separated(environ.get("CORS_ALLOWED_ORIGINS", "")),
    ]


def _comma_separated(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]
