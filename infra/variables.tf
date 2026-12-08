variable "resource_group_name" {
  description = "Resource group du groupe, créé par le formateur"
  type        = string
}

variable "image" {
  description = "Image du coffre, référencée par son digest (nom@sha256:...), vérifiée par le pipeline"
  type        = string

  validation {
    condition     = can(regex("@sha256:[0-9a-f]{64}$", var.image))
    error_message = "L'image doit être référencée par son digest (nom@sha256:...), pas par un tag."
  }
}

variable "auth_tenant_id" {
  description = "Tenant Microsoft Entra ID qui émet les jetons des agents (valeur publique)"
  type        = string
}

variable "auth_audience" {
  description = "Audience attendue dans les jetons des agents, par exemple api://<id de l'application> (valeur publique)"
  type        = string
}

variable "alert_email" {
  description = "Adresse de la personne prévenue en cas d'attaque détectée (E6)"
  type        = string
}

variable "container_app_environment_name" {
  description = "Environnement Container Apps partagé, créé par le formateur"
  type        = string
  default     = "cae-st2dso-partage"
}

variable "container_app_environment_resource_group" {
  description = "Resource group de l'environnement partagé"
  type        = string
  default     = "rg-st2dso-partage"
}
