data "azuread_client_config" "current" {}

locals {
  # Scope identifiers are public, stable within this API registration and are not credentials.
  photos_scope_id = "1ef08736-40b5-4d80-b79e-4a686d606a2b"
}

resource "azuread_application" "api" {
  display_name     = "Luma Gallery API"
  sign_in_audience = "AzureADMyOrg"
  owners           = [data.azuread_client_config.current.object_id]

  api {
    requested_access_token_version = 2
    oauth2_permission_scope {
      id                         = local.photos_scope_id
      value                      = "Photos.ReadWrite"
      type                       = "User"
      enabled                    = true
      admin_consent_display_name = "Manage the signed-in user's Luma photos"
      admin_consent_description  = "Allow Luma Gallery to upload, view, rename and delete the signed-in user's own photos."
      user_consent_display_name  = "Manage your Luma photos"
      user_consent_description   = "Allow Luma Gallery to upload, view, rename and delete your photos."
    }
  }

  lifecycle {
    # A separate resource sets api://CLIENT_ID after Microsoft generates the client ID.
    ignore_changes = [identifier_uris]
    precondition {
      condition     = lower(data.azuread_client_config.current.tenant_id) == lower(var.tenant_id)
      error_message = "The Microsoft login must belong to the intended tenant."
    }
  }
}

resource "azuread_application_identifier_uri" "api" {
  application_id = azuread_application.api.id
  identifier_uri = "api://${azuread_application.api.client_id}"
}

resource "azuread_application" "spa" {
  display_name     = "Luma Gallery Web"
  sign_in_audience = "AzureADMyOrg"
  owners           = [data.azuread_client_config.current.object_id]

  single_page_application {
    redirect_uris = ["${var.frontend_origin}/", "http://localhost:5173/"]
  }

  # The browser requests only the gallery's delegated scope, not Microsoft Graph data.
  required_resource_access {
    resource_app_id = azuread_application.api.client_id
    resource_access {
      id   = local.photos_scope_id
      type = "Scope"
    }
  }
}

resource "azuread_service_principal" "api" {
  client_id                    = azuread_application.api.client_id
  owners                       = [data.azuread_client_config.current.object_id]
  app_role_assignment_required = false
}

resource "azuread_service_principal" "spa" {
  client_id                    = azuread_application.spa.client_id
  owners                       = [data.azuread_client_config.current.object_id]
  app_role_assignment_required = false
}

# Some directories require an administrator for this operation. It is off by default;
# the ordinary interactive consent path can be used when the tenant permits it.
resource "azuread_application_pre_authorized" "spa" {
  count                = var.pre_authorize_spa ? 1 : 0
  application_id       = azuread_application.api.id
  authorized_client_id = azuread_application.spa.client_id
  permission_ids       = [local.photos_scope_id]
  depends_on           = [azuread_service_principal.api, azuread_service_principal.spa]
}
