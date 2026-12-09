data "azurerm_resource_group" "rg" {
  name = var.resource_group_name
}

resource "random_string" "suffixe" {
  length  = 6
  upper   = false
  special = false
}

locals {
  # Les noms d'applications sont uniques dans l'environnement partagé : préfixe imposé projet-g3-.
  app = "projet-g3-coffre"
}

# --- Stockage des dossiers et des documents ------------------------------------------------------
# Pas de clé de compte, pas d'accès anonyme, TLS 1.2 minimum : l'accès se fait par identité managée.

resource "azurerm_storage_account" "coffre" {
  name                            = "stcoffre${random_string.suffixe.result}"
  resource_group_name             = data.azurerm_resource_group.rg.name
  location                        = data.azurerm_resource_group.rg.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
}

resource "azurerm_storage_container" "dossiers" {
  name                  = "dossiers"
  storage_account_id    = azurerm_storage_account.coffre.id
  container_access_type = "private"
}

resource "azurerm_storage_container" "jetons" {
  name                  = "jetons"
  storage_account_id    = azurerm_storage_account.coffre.id
  container_access_type = "private"
}

resource "azurerm_storage_container" "documents" {
  name                  = "documents"
  storage_account_id    = azurerm_storage_account.coffre.id
  container_access_type = "private"
}

# --- API et purge planifiée ----------------------------------------------------------------------

# Environnement Container Apps partagé par tous les groupes (un seul autorisé dans l'abonnement).
data "azurerm_container_app_environment" "env" {
  name                = var.container_app_environment_name
  resource_group_name = var.container_app_environment_resource_group
}

resource "azurerm_container_app" "api" {
  name                         = local.app
  container_app_environment_id = data.azurerm_container_app_environment.env.id
  resource_group_name          = data.azurerm_resource_group.rg.name
  revision_mode                = "Single"

  identity {
    type = "SystemAssigned"
  }

  template {
    min_replicas = 0
    max_replicas = 2

    container {
      name   = "api"
      image  = var.image
      cpu    = 0.25
      memory = "0.5Gi"

      env {
        name  = "STORAGE_ACCOUNT_URL"
        value = azurerm_storage_account.coffre.primary_blob_endpoint
      }
      env {
        name  = "AUTH_TENANT_ID"
        value = var.auth_tenant_id
      }
      env {
        name  = "AUTH_AUDIENCE"
        value = var.auth_audience
      }
      env {
        name  = "PUBLIC_BASE_URL"
        value = "https://${local.app}.${data.azurerm_container_app_environment.env.default_domain}"
      }

      liveness_probe {
        transport = "HTTP"
        path      = "/health"
        port      = 8000
      }
    }
  }

  ingress {
    external_enabled           = true
    target_port                = 8000
    allow_insecure_connections = false

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }
}

# Suppression des documents 30 jours après la décision : même image, commande différente.
resource "azurerm_container_app_job" "purge" {
  name                         = "projet-g3-purge"
  location                     = data.azurerm_container_app_environment.env.location
  resource_group_name          = data.azurerm_resource_group.rg.name
  container_app_environment_id = data.azurerm_container_app_environment.env.id
  replica_timeout_in_seconds   = 600

  identity {
    type = "SystemAssigned"
  }

  schedule_trigger_config {
    cron_expression          = "0 3 * * *"
    parallelism              = 1
    replica_completion_count = 1
  }

  template {
    container {
      name    = "purge"
      image   = var.image
      cpu     = 0.25
      memory  = "0.5Gi"
      command = ["python", "-m", "coffre.purge"]

      env {
        name  = "STORAGE_ACCOUNT_URL"
        value = azurerm_storage_account.coffre.primary_blob_endpoint
      }
    }
  }
}

# --- Droits des deux composants sur le stockage (identité managée, aucun secret) ------------------

resource "azurerm_role_assignment" "api_stockage" {
  scope                = azurerm_storage_account.coffre.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_container_app.api.identity[0].principal_id
}

resource "azurerm_role_assignment" "purge_stockage" {
  scope                = azurerm_storage_account.coffre.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_container_app_job.purge.identity[0].principal_id
}
