variable "aws_profile" {
  type        = string
  default     = null
  description = "Optional local temporary-credential profile; omit for GitHub OIDC."
}

variable "enable_cloudfront" {
  type        = bool
  default     = false
  description = "Enable after AWS completes CloudFront account verification; otherwise use the HTTPS Lambda frontend."
}

variable "aws_region" {
  type    = string
  default = "eu-central-1"
}

variable "expected_account_id" {
  type        = string
  description = "Expected AWS account to protect against applying in the wrong account."
  validation {
    condition     = can(regex("^[0-9]{12}$", var.expected_account_id))
    error_message = "Use a 12-digit AWS account ID."
  }
}

variable "name_prefix" {
  type    = string
  default = "luma-gallery"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,24}$", var.name_prefix))
    error_message = "Use a lowercase application prefix with 3-25 characters."
  }
}
