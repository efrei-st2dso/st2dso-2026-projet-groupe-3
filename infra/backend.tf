terraform {
  # Valeurs fournies par le pipeline (variables du dépôt TFSTATE_*).
  backend "azurerm" {
    use_oidc         = true
    use_azuread_auth = true
  }
}
