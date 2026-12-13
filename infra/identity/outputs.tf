output "tenant_id" { value = var.tenant_id }
output "api_client_id" { value = azuread_application.api.client_id }
output "spa_client_id" { value = azuread_application.spa.client_id }
output "api_scope" { value = "${azuread_application_identifier_uri.api.identifier_uri}/Photos.ReadWrite" }
