output "project_id" {
  value = google_project.gallery.project_id
}

output "project_number" {
  value = google_project.gallery.number
}

output "state_bucket" {
  value = google_storage_bucket.state.name
}

output "budget_name" {
  value = google_billing_budget.gallery.name
}

output "notification_channel" {
  value = google_monitoring_notification_channel.budget_email.id
}
