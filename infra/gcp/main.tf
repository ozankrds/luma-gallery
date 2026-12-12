locals {
  # Bootstrap owns Storage, Resource Manager, Monitoring and billing APIs.
  apis = toset([
    "artifactregistry.googleapis.com", "cloudbuild.googleapis.com",
    "cloudfunctions.googleapis.com", "eventarc.googleapis.com",
    "firestore.googleapis.com", "iam.googleapis.com", "iamcredentials.googleapis.com",
    "logging.googleapis.com", "pubsub.googleapis.com", "run.googleapis.com",
    "secretmanager.googleapis.com", "sts.googleapis.com",
  ])
  service_agents = {
    functions = { service = "cloudfunctions.googleapis.com", role = "roles/cloudfunctions.serviceAgent" }
    build     = { service = "cloudbuild.googleapis.com", role = "roles/cloudbuild.serviceAgent" }
    eventarc  = { service = "eventarc.googleapis.com", role = "roles/eventarc.serviceAgent" }
    pubsub    = { service = "pubsub.googleapis.com", role = "roles/pubsub.serviceAgent" }
    run       = { service = "run.googleapis.com", role = "roles/run.serviceAgent" }
  }
}

resource "google_project_service" "application" {
  for_each           = local.apis
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_project_service_identity" "agent" {
  provider   = google-beta
  for_each   = local.service_agents
  project    = var.project_id
  service    = each.value.service
  depends_on = [google_project_service.application]
}

resource "google_project_iam_member" "service_agent" {
  for_each = local.service_agents
  project  = var.project_id
  role     = each.value.role
  member   = google_project_service_identity.agent[each.key].member
}

resource "google_service_account" "application" {
  for_each     = toset(["api", "worker", "events", "build"])
  account_id   = "luma-${each.value}"
  display_name = "Luma Gallery ${each.value}"
  depends_on   = [google_project_service.application]
}

resource "google_firestore_database" "gallery" {
  project                           = var.project_id
  name                              = "(default)"
  location_id                       = var.region
  type                              = "FIRESTORE_NATIVE"
  concurrency_mode                  = "OPTIMISTIC"
  app_engine_integration_mode       = "DISABLED"
  point_in_time_recovery_enablement = "POINT_IN_TIME_RECOVERY_DISABLED"
  delete_protection_state           = "DELETE_PROTECTION_DISABLED"
  deletion_policy                   = "DELETE"
  depends_on                        = [google_project_service.application]
}

resource "google_storage_bucket" "photos" {
  for_each                    = toset(["originals", "thumbnails"])
  name                        = "${var.project_id}-${each.key}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
  soft_delete_policy { retention_duration_seconds = 0 }
  cors {
    origin          = [var.frontend_origin]
    method          = each.key == "originals" ? ["GET", "HEAD", "PUT"] : ["GET", "HEAD"]
    response_header = ["Content-Type", "x-goog-if-generation-match", "ETag"]
    max_age_seconds = 3600
  }
  # No age-based deletion: removing an object without its Firestore record would break the gallery.
  lifecycle_rule {
    action { type = "AbortIncompleteMultipartUpload" }
    condition { age = 1 }
  }
}

resource "google_storage_bucket" "source" {
  name                        = "${var.project_id}-build-source"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
  soft_delete_policy { retention_duration_seconds = 0 }
  lifecycle_rule {
    action { type = "Delete" }
    condition { age = 7 }
  }
}

resource "google_artifact_registry_repository" "images" {
  location               = var.region
  repository_id          = "luma-gallery"
  format                 = "DOCKER"
  description            = "Gallery API and function build images"
  cleanup_policy_dry_run = false
  cleanup_policies {
    id     = "remove-old-builds"
    action = "DELETE"
    condition { older_than = "604800s" }
  }
  cleanup_policies {
    id     = "retain-three-recent"
    action = "KEEP"
    most_recent_versions { keep_count = 3 }
  }
  depends_on = [google_project_service.application]
}

resource "google_secret_manager_secret" "ga4" {
  secret_id = "ga4-api-secret"
  replication {
    auto {}
  }
  depends_on = [google_project_service.application]
}

# Insert the secret payload securely after creation; never put it in a TF variable or state.
resource "google_secret_manager_secret_iam_member" "worker" {
  secret_id = google_secret_manager_secret.ga4.id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.application["worker"].member
}
