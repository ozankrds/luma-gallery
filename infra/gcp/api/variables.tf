variable "project_id" { type = string }
variable "region" {
  type    = string
  default = "us-central1"
}
variable "frontend_origin" {
  type = string
  validation {
    condition     = can(regex("^https://[a-zA-Z0-9.-]+$", var.frontend_origin))
    error_message = "Use the exact HTTPS frontend origin."
  }
}
variable "image" {
  type = string
  validation {
    condition     = can(regex("-docker.pkg.dev/.+@sha256:[a-f0-9]{64}$", var.image))
    error_message = "Deploy an immutable Artifact Registry image digest."
  }
}
variable "tenant_id" {
  type = string
  validation {
    condition     = can(regex("^[a-fA-F0-9-]{36}$", var.tenant_id))
    error_message = "The real Entra tenant ID is required."
  }
}
variable "api_client_id" {
  type = string
  validation {
    condition     = can(regex("^[a-fA-F0-9-]{36}$", var.api_client_id))
    error_message = "The real Entra API registration client ID is required."
  }
}
variable "spa_client_id" {
  type = string
  validation {
    condition     = can(regex("^[a-fA-F0-9-]{36}$", var.spa_client_id))
    error_message = "The real Entra SPA registration client ID is required."
  }
}
