data "google_project" "gallery" { project_id = var.project_id }

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "luma-github"
  display_name              = "Luma GitHub Actions"
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "github"
  display_name                       = "Exact Luma repository and cloud workflow"
  attribute_mapping = {
    "google.subject"       = "assertion.sub"
    "attribute.repository" = "assertion.repository"
    "attribute.stage"      = "assertion.ref == 'refs/heads/main' && assertion.event_name == 'push' ? 'deploy' : 'plan'"
  }
  attribute_condition = "assertion.repository_id == '${var.repository_id}' && assertion.repository_owner_id == '${var.repository_owner_id}' && assertion.workflow_ref.startsWith('${var.repository}/.github/workflows/cloud.yml@') && ((assertion.ref == 'refs/heads/main' && assertion.event_name == 'push') || assertion.event_name == 'pull_request')"
  oidc { issuer_uri = "https://token.actions.githubusercontent.com" }
}

resource "google_service_account" "github" {
  for_each     = toset(["plan", "deploy"])
  account_id   = "luma-github-${each.value}"
  display_name = "Luma GitHub ${each.value}"
}

resource "google_service_account_iam_member" "github" {
  for_each           = google_service_account.github
  service_account_id = each.value.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.stage/${each.key}"
}

resource "google_project_iam_member" "plan" {
  for_each = toset(["roles/viewer", "roles/iam.securityReviewer", "roles/secretmanager.viewer", "roles/serviceusage.serviceUsageConsumer"])
  project  = var.project_id
  role     = each.value
  member   = google_service_account.github["plan"].member
}

# Infrastructure deployment can modify IAM inside the dedicated assignment project.
# It never receives billing-account or organization permissions. Treat main as privileged.
resource "google_project_iam_member" "deploy" {
  for_each = toset([
    "roles/serviceusage.serviceUsageAdmin", "roles/iam.serviceAccountAdmin",
    "roles/resourcemanager.projectIamAdmin", "roles/iam.roleAdmin",
    "roles/artifactregistry.admin", "roles/datastore.owner", "roles/storage.admin",
    "roles/secretmanager.admin", "roles/cloudfunctions.admin", "roles/run.admin",
    "roles/eventarc.admin", "roles/pubsub.admin", "roles/cloudbuild.builds.editor",
    "roles/logging.viewer", "roles/viewer",
  ])
  project = var.project_id
  role    = each.value
  member  = google_service_account.github["deploy"].member
}

resource "google_service_account_iam_member" "deploy_runtime" {
  for_each           = toset(["api", "worker", "events", "build"])
  service_account_id = "projects/${var.project_id}/serviceAccounts/luma-${each.value}@${var.project_id}.iam.gserviceaccount.com"
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.github["deploy"].member
}

resource "google_project_iam_custom_role" "state_metadata" {
  role_id     = "lumaStateMetadata"
  title       = "Read Luma state bucket metadata"
  permissions = ["storage.buckets.get", "storage.objects.list"]
}

resource "google_storage_bucket_iam_member" "plan_metadata" {
  bucket = var.state_bucket
  role   = google_project_iam_custom_role.state_metadata.name
  member = google_service_account.github["plan"].member
}

resource "google_storage_bucket_iam_member" "plan_read_state" {
  bucket = var.state_bucket
  role   = "roles/storage.objectViewer"
  member = google_service_account.github["plan"].member
  condition {
    title      = "OnlyApplicationState"
    expression = "resource.name.startsWith('projects/_/buckets/${var.state_bucket}/objects/luma/application/')"
  }
}

resource "google_storage_bucket_iam_member" "plan_lock_state" {
  bucket = var.state_bucket
  role   = "roles/storage.objectAdmin"
  member = google_service_account.github["plan"].member
  condition {
    title      = "OnlyApplicationLockFiles"
    expression = "resource.name.startsWith('projects/_/buckets/${var.state_bucket}/objects/luma/application/') && resource.name.endsWith('.tflock')"
  }
}

output "google_wif_provider" { value = google_iam_workload_identity_pool_provider.github.name }
output "google_plan_service_account" { value = google_service_account.github["plan"].email }
output "google_deploy_service_account" { value = google_service_account.github["deploy"].email }
