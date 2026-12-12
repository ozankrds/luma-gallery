variable "project_id" {
  type = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "frontend_origin" {
  type = string
  validation {
    condition     = can(regex("^https://[a-zA-Z0-9.-]+$", var.frontend_origin))
    error_message = "Use the exact HTTPS frontend origin without a trailing slash."
  }
}

variable "ga4_measurement_id" {
  type    = string
  default = ""
  validation {
    condition     = var.ga4_measurement_id == "" || can(regex("^G-[A-Z0-9]+$", var.ga4_measurement_id))
    error_message = "Use a GA4 measurement ID or leave empty until GA4 is configured."
  }
}
