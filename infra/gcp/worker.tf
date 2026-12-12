data "archive_file" "worker" {
  type        = "zip"
  output_path = "${path.module}/.build/worker.zip"
  dynamic "source" {
    for_each = toset(["main.py", "image_processing.py", "requirements.txt"])
    content {
      content  = file("${path.module}/../../worker/${source.value}")
      filename = source.value
    }
  }
}

resource "google_storage_bucket_object" "worker" {
  name   = "functions/${data.archive_file.worker.output_sha256}.zip"
  bucket = google_storage_bucket.source.name
  source = data.archive_file.worker.output_path
}

resource "google_cloudfunctions2_function" "thumbnail" {
  name        = "luma-thumbnail"
  location    = var.region
  description = "Generate a thumbnail after a private original upload"
  build_config {
    runtime           = "python313"
    entry_point       = "process_photo"
    service_account   = google_service_account.application["build"].name
    docker_repository = google_artifact_registry_repository.images.id
    source {
      storage_source {
        bucket = google_storage_bucket.source.name
        object = google_storage_bucket_object.worker.name
      }
    }
  }
  service_config {
    min_instance_count               = 0
    max_instance_count               = 2
    available_cpu                    = "1"
    available_memory                 = "512M"
    timeout_seconds                  = 60
    max_instance_request_concurrency = 1
    ingress_settings                 = "ALLOW_INTERNAL_ONLY"
    all_traffic_on_latest_revision   = true
    service_account_email            = google_service_account.application["worker"].email
    environment_variables = {
      GOOGLE_CLOUD_PROJECT   = var.project_id
      ORIGINALS_BUCKET       = google_storage_bucket.photos["originals"].name
      THUMBNAILS_BUCKET      = google_storage_bucket.photos["thumbnails"].name
      GA4_MEASUREMENT_ID     = var.ga4_measurement_id
      GA4_API_SECRET_VERSION = "${google_secret_manager_secret.ga4.id}/versions/latest"
    }
  }
  event_trigger {
    trigger_region        = var.region
    event_type            = "google.cloud.storage.object.v1.finalized"
    retry_policy          = "RETRY_POLICY_RETRY"
    service_account_email = google_service_account.application["events"].email
    event_filters {
      attribute = "bucket"
      value     = google_storage_bucket.photos["originals"].name
    }
  }
  depends_on = [
    google_project_iam_member.service_agent, google_project_iam_member.storage_events,
    google_project_iam_member.event_receiver, google_service_account_iam_member.event_tokens,
    google_artifact_registry_repository_iam_member.build, google_storage_bucket_iam_member.build_source,
    google_project_iam_member.build, google_project_iam_member.database, google_project_iam_member.function_build_source,
    google_storage_bucket_iam_member.worker_originals, google_storage_bucket_iam_member.worker_thumbnails,
    google_firestore_database.gallery,
  ]
}

resource "google_cloud_run_v2_service_iam_member" "event_invoker" {
  project  = var.project_id
  location = var.region
  name     = google_cloudfunctions2_function.thumbnail.name
  role     = "roles/run.invoker"
  member   = google_service_account.application["events"].member
}
