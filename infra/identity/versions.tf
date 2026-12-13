terraform {
  required_version = ">= 1.10, < 2.0"
  backend "gcs" {}
  required_providers {
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 3.0"
    }
  }
}

# This provider calls Microsoft Graph for identity only; it provisions no Azure hosting.
# Authenticate as the directory user with Azure CLI, without a client secret.
provider "azuread" {
  tenant_id = var.tenant_id
  use_cli   = true
}
