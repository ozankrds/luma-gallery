variable "aws_profile" {
  description = "Optional local CLI profile. Leave null in CloudShell or CI to use the environment's temporary credentials."
  type        = string
  default     = null
}

variable "aws_region" {
  description = "Region used to call AWS APIs. The budget covers the entire account, across regions."
  type        = string
  default     = "eu-central-1"
}

variable "expected_account_id" {
  description = "Your 12-digit AWS account ID. Prevents applying to the wrong account."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{12}$", var.expected_account_id))
    error_message = "Enter the AWS account's 12-digit ID."
  }
}

variable "alert_email" {
  description = "Email address that should receive budget notifications."
  type        = string
  sensitive   = true

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.alert_email))
    error_message = "Enter a valid budget notification email address."
  }
}

variable "monthly_budget_usd" {
  description = "Monthly account-wide cost alert amount in USD. Not an automatic spending cap."
  type        = number
  default     = 5

  validation {
    condition     = var.monthly_budget_usd > 0 && var.monthly_budget_usd <= 30
    error_message = "Use a positive budget no higher than the assignment's USD 30 ceiling."
  }
}
