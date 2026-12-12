variable "project_id" {
  description = "Globally unique ID for the dedicated assignment project."
  type        = string

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project_id))
    error_message = "Use a Google project ID of 6-30 lowercase letters, digits and hyphens."
  }
}

variable "billing_account_id" {
  description = "Existing billing account ID, without the billingAccounts/ prefix."
  type        = string

  validation {
    condition     = can(regex("^[A-Fa-f0-9]{6}-[A-Fa-f0-9]{6}-[A-Fa-f0-9]{6}$", var.billing_account_id))
    error_message = "Use the billing account ID in XXXXXX-XXXXXX-XXXXXX form."
  }
}

variable "alert_email" {
  description = "The single email notification channel for this project's budget."
  type        = string
  sensitive   = true

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.alert_email))
    error_message = "Enter a valid email address."
  }
}

variable "budget_currency" {
  description = "ISO currency code reported by the existing billing account."
  type        = string
  default     = "USD"

  validation {
    condition     = can(regex("^[A-Z]{3}$", var.budget_currency))
    error_message = "Use the billing account's three-letter currency code."
  }
}

variable "monthly_budget_amount" {
  description = "Conservative monthly alert level in the billing account's currency; not a spending cap."
  type        = number
  default     = 5

  validation {
    condition     = var.monthly_budget_amount > 0 && floor(var.monthly_budget_amount) == var.monthly_budget_amount
    error_message = "Use a positive whole-number budget in the billing currency."
  }
}

variable "region" {
  description = "Default region and location of the private state bucket."
  type        = string
  default     = "us-central1"
}
