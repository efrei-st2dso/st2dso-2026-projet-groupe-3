terraform {
  required_version = ">= 1.6"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.10"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "azurerm" {
  features {}
  # L'identité du pipeline n'a de droits que sur le resource group du groupe.
  resource_provider_registrations = "none"
  # Le compte de stockage n'a pas de clé : tout passe par Microsoft Entra ID.
  storage_use_azuread = true
}
