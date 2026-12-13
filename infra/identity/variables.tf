variable "tenant_id" {
  type        = string
  description = "Existing Entra tenant where the signed-in user may register applications."
  validation {
    condition     = can(regex("^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$", var.tenant_id))
    error_message = "Use the real directory tenant ID, in GUID form."
  }
}

variable "frontend_origin" {
  type        = string
  description = "Exact deployed HTTPS origin without a trailing slash."
  validation {
    condition     = can(regex("^https://[a-zA-Z0-9.-]+$", var.frontend_origin))
    error_message = "Use the exact HTTPS AWS frontend origin."
  }
}

variable "pre_authorize_spa" {
  type        = bool
  default     = false
  description = "Optional API pre-authorization; enable only when the directory administrator permits it."
}
