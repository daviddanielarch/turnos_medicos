resource "railway_service" "frontend" {
  name       = "turnos-medicos-web"
  project_id = railway_project.allende-turnos.id
  # Deployed with `railway up frontend --path-as-root`, which picks up frontend/railway.json

  lifecycle {
    ignore_changes = [
      regions
    ]
  }
}

resource "railway_service_domain" "frontend" {
  subdomain      = "turnos-medicos-web"
  service_id     = railway_service.frontend.id
  environment_id = railway_environment.production.id
}

# secancelo.com.ar and www.secancelo.com.ar (here) and api.secancelo.com.ar
# (on the API service) were added as custom domains with `railway domain`;
# their DNS lives in Cloudflare.

resource "railway_variable" "frontend_vars" {
  for_each = {
    # Inlined into the web bundle at build time
    "VITE_API_HOST" = "https://api.secancelo.com.ar"
  }

  service_id     = railway_service.frontend.id
  environment_id = railway_environment.production.id
  name           = each.key
  value          = each.value
}

output "frontend_url" {
  value = "https://${railway_service_domain.frontend.domain}"
}
