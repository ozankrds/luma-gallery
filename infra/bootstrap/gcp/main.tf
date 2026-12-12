# Project/API bootstrap uses the signed-in user's ADC before a quota project exists.
provider "google" {
  project               = var.project_id
  region                = var.region
  user_project_override = false
}

# The Budgets API requires an explicit quota project when using user ADC.
provider "google" {
  alias                 = "billing"
  project               = var.project_id
  region                = var.region
  billing_project       = var.project_id
  user_project_override = true
}

resource "google_project" "gallery" {
  project_id      = var.project_id
  name            = "Luma Gallery"
  billing_account = var.billing_account_id
  deletion_policy = "PREVENT"

  labels = {
    application = "luma-gallery"
    environment = "assignment"
  }
}

resource "google_project_service" "bootstrap" {
  for_each = toset([
    "billingbudgets.googleapis.com",
    "cloudbilling.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "monitoring.googleapis.com",
    "serviceusage.googleapis.com",
    "storage.googleapis.com",
  ])

  project            = google_project.gallery.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_monitoring_notification_channel" "budget_email" {
  project      = google_project.gallery.project_id
  display_name = "Luma Gallery budget email"
  type         = "email"

  labels = {
    email_address = var.alert_email
  }

  depends_on = [google_project_service.bootstrap]
}

resource "google_billing_budget" "gallery" {
  provider        = google.billing
  billing_account = var.billing_account_id
  display_name    = "luma-gallery-monthly"

  budget_filter {
    projects               = ["projects/${google_project.gallery.number}"]
    calendar_period        = "MONTH"
    credit_types_treatment = "EXCLUDE_ALL_CREDITS"
  }

  amount {
    specified_amount {
      currency_code = var.budget_currency
      units         = tostring(var.monthly_budget_amount)
    }
  }

  threshold_rules {
    threshold_percent = 0.8
    spend_basis       = "CURRENT_SPEND"
  }

  threshold_rules {
    threshold_percent = 1.0
    spend_basis       = "CURRENT_SPEND"
  }

  threshold_rules {
    threshold_percent = 1.0
    spend_basis       = "FORECASTED_SPEND"
  }

  all_updates_rule {
    monitoring_notification_channels = [google_monitoring_notification_channel.budget_email.id]
    disable_default_iam_recipients   = true
  }

  depends_on = [google_project_service.bootstrap]
}

# Storage is created only once the budget exists. No application hosting is
# provisioned by this stack. The project and API enables are budget prerequisites.
resource "google_storage_bucket" "state" {
  project                     = google_project.gallery.project_id
  name                        = "${var.project_id}-tfstate"
  location                    = var.region
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false

  versioning {
    enabled = true
  }

  soft_delete_policy {
    retention_duration_seconds = 0
  }

  lifecycle_rule {
    action {
      type = "Delete"
    }
    condition {
      with_state         = "ARCHIVED"
      num_newer_versions = 10
    }
  }

  labels = {
    application = "luma-gallery"
    purpose     = "terraform-state"
  }

  lifecycle {
    prevent_destroy = true
  }

  depends_on = [google_billing_budget.gallery]
}
