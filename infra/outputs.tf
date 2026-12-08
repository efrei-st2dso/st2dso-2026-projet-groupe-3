output "api_url" {
  value = "https://${azurerm_container_app.api.ingress[0].fqdn}"
}

output "storage_account" {
  value = azurerm_storage_account.coffre.name
}
