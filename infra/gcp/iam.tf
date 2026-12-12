resource "google_project_iam_member" "database" {
  for_each = toset(["api", "worker"])
  project  = var.project_id
  role     = "roles/datastore.user"
  member   = google_service_account.application[each.value].member
}

resource "google_storage_bucket_iam_member" "api" {
  for_each = google_storage_bucket.photos
  bucket   = each.value.name
  role     = "roles/storage.objectAdmin"
  member   = google_service_account.application["api"].member
}

resource "google_service_account_iam_member" "sign_urls" {
  service_account_id = google_service_account.application["api"].name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = google_service_account.application["api"].member
}

resource "google_project_iam_custom_role" "read_originals" {
  role_id     = "lumaOriginalProcessor"
  title       = "Luma original photo processor"
  permissions = ["storage.objects.get", "storage.objects.delete"]
  depends_on  = [google_project_service.application]
}

resource "google_storage_bucket_iam_member" "worker_originals" {
  bucket = google_storage_bucket.photos["originals"].name
  role   = google_project_iam_custom_role.read_originals.name
  member = google_service_account.application["worker"].member
}

resource "google_storage_bucket_iam_member" "worker_thumbnails" {
  bucket = google_storage_bucket.photos["thumbnails"].name
  role   = "roles/storage.objectAdmin"
  member = google_service_account.application["worker"].member
}

data "google_storage_project_service_account" "storage" { project = var.project_id }

resource "google_project_iam_member" "storage_events" {
  project    = var.project_id
  role       = "roles/pubsub.publisher"
  member     = "serviceAccount:${data.google_storage_project_service_account.storage.email_address}"
  depends_on = [google_project_service.application]
}

resource "google_project_iam_member" "event_receiver" {
  project = var.project_id
  role    = "roles/eventarc.eventReceiver"
  member  = google_service_account.application["events"].member
}

resource "google_service_account_iam_member" "event_tokens" {
  service_account_id = google_service_account.application["events"].name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = google_project_service_identity.agent["pubsub"].member
}

resource "google_artifact_registry_repository_iam_member" "build" {
  location   = google_artifact_registry_repository.images.location
  repository = google_artifact_registry_repository.images.name
  role       = "roles/artifactregistry.writer"
  member     = google_service_account.application["build"].member
}

resource "google_storage_bucket_iam_member" "build_source" {
  bucket = google_storage_bucket.source.name
  role   = "roles/storage.objectViewer"
  member = google_service_account.application["build"].member
}

resource "google_project_iam_member" "build" {
  for_each = toset(["roles/logging.logWriter", "roles/serviceusage.serviceUsageConsumer"])
  project  = var.project_id
  role     = each.value
  member   = google_service_account.application["build"].member
}
