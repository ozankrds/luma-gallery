# The foundation owns these resources. This stack deploys only the HTTP API.
resource "google_cloud_run_v2_service" "api" {
  name                = "luma-api"
  location            = var.region
  deletion_protection = false
  ingress             = "INGRESS_TRAFFIC_ALL"
  template {
    service_account                  = "luma-api@${var.project_id}.iam.gserviceaccount.com"
    timeout                          = "30s"
    max_instance_request_concurrency = 20
    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }
    containers {
      image = var.image
      ports { container_port = 8080 }
      resources {
        limits            = { cpu = "1", memory = "512Mi" }
        cpu_idle          = true
        startup_cpu_boost = false
      }
      dynamic "env" {
        for_each = {
          APP_ENV                 = "cloud"
          GOOGLE_CLOUD_PROJECT    = var.project_id
          FRONTEND_ORIGIN         = var.frontend_origin
          ORIGINALS_BUCKET        = "${var.project_id}-originals"
          THUMBNAILS_BUCKET       = "${var.project_id}-thumbnails"
          SIGNING_SERVICE_ACCOUNT = "luma-api@${var.project_id}.iam.gserviceaccount.com"
          ENTRA_TENANT_ID         = var.tenant_id
          ENTRA_API_CLIENT_ID     = var.api_client_id
          ENTRA_SPA_CLIENT_ID     = var.spa_client_id
        }
        content {
          name  = env.key
          value = env.value
        }
      }
      startup_probe {
        initial_delay_seconds = 0
        timeout_seconds       = 2
        period_seconds        = 3
        failure_threshold     = 20
        http_get { path = "/health" }
      }
    }
  }
}

# Browsers present Entra tokens to FastAPI. Cloud Run's Google IAM gate must permit reachability.
# APP_ENV=cloud enforces Entra signature, issuer, audience, tenant, SPA and scope on every photo route.
resource "google_cloud_run_v2_service_iam_member" "browser" {
  location = google_cloud_run_v2_service.api.location
  name     = google_cloud_run_v2_service.api.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}

output "api_url" { value = google_cloud_run_v2_service.api.uri }
