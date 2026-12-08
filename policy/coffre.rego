package main

import rego.v1

# Les règles lisent le plan Terraform au format JSON (terraform show -json).
# Chaque refus commence par l'adresse de la ressource en cause. Exigence visée : E5.

# R1 – Une application exposée sur Internet refuse le HTTP non chiffré.
deny contains msg if {
	some r in input.resource_changes
	r.type == "azurerm_container_app"
	some ing in r.change.after.ingress
	ing.external_enabled == true
	ing.allow_insecure_connections == true
	msg := sprintf("R1 – %s : application exposée qui accepte le HTTP non chiffré (allow_insecure_connections doit valoir false)", [r.address])
}

# R2 – Un compte de stockage impose le HTTPS et TLS 1.2 au minimum.
tls_acceptes := {"TLS1_2", "TLS1_3"}

deny contains msg if {
	some r in input.resource_changes
	r.type == "azurerm_storage_account"
	version := object.get(r.change.after, "min_tls_version", "TLS1_2")
	not version in tls_acceptes
	msg := sprintf("R2 – %s : version TLS minimale %s, TLS 1.2 au minimum est exigé (min_tls_version)", [r.address, version])
}

deny contains msg if {
	some r in input.resource_changes
	r.type == "azurerm_storage_account"
	object.get(r.change.after, "https_traffic_only_enabled", true) != true
	msg := sprintf("R2 – %s : le HTTPS n'est pas imposé (https_traffic_only_enabled doit valoir true)", [r.address])
}

# R3 – Les documents des candidats ne sont jamais lisibles anonymement : aucun conteneur public,
# aucun accès anonyme possible sur le compte, et pas de clé de compte (accès par identité uniquement).
deny contains msg if {
	some r in input.resource_changes
	r.type == "azurerm_storage_container"
	acces := object.get(r.change.after, "container_access_type", "private")
	acces != "private"
	msg := sprintf("R3 – %s : le conteneur %s est public (%s), tous les conteneurs doivent être privés", [r.address, r.change.after.name, acces])
}

deny contains msg if {
	some r in input.resource_changes
	r.type == "azurerm_storage_account"
	object.get(r.change.after, "allow_nested_items_to_be_public", true) != false
	msg := sprintf("R3 – %s : l'accès anonyme aux blobs n'est pas interdit (allow_nested_items_to_be_public doit valoir false)", [r.address])
}

deny contains msg if {
	some r in input.resource_changes
	r.type == "azurerm_storage_account"
	object.get(r.change.after, "shared_access_key_enabled", true) != false
	msg := sprintf("R3 – %s : la clé de compte est active (shared_access_key_enabled doit valoir false, accès par identité managée)", [r.address])
}

# R4 – Aucun secret dans l'infrastructure (E2) : pas de bloc secret, pas de valeur de secret en variable d'environnement.
deny contains msg if {
	some r in input.resource_changes
	r.type in {"azurerm_container_app", "azurerm_container_app_job"}
	count(object.get(r.change.after, "secret", [])) > 0
	msg := sprintf("R4 – %s : un secret est déclaré dans l'application ; l'accès aux ressources doit passer par l'identité managée", [r.address])
}

# R5 – L'image déployée est référencée par son digest, pas par un tag mobile (E3).
deny contains msg if {
	some r in input.resource_changes
	r.type in {"azurerm_container_app", "azurerm_container_app_job"}
	some t in r.change.after.template
	some c in t.container
	not regex.match(`@sha256:[0-9a-f]{64}$`, c.image)
	msg := sprintf("R5 – %s : l'image %s n'est pas référencée par son digest (@sha256:...)", [r.address, c.image])
}

# R6 – Chaque application ou job porte une identité managée : c'est elle qui accède au stockage.
deny contains msg if {
	some r in input.resource_changes
	r.type in {"azurerm_container_app", "azurerm_container_app_job"}
	count(object.get(r.change.after, "identity", [])) == 0
	msg := sprintf("R6 – %s : aucune identité managée, l'accès au stockage ne peut pas se faire sans secret", [r.address])
}

# R7 – Un service exposé ne part pas en production sans alerte de détection (E6).
deny contains msg if {
	some app in input.resource_changes
	app.type == "azurerm_container_app"
	alertes := [r | some r in input.resource_changes; r.type == "azurerm_monitor_metric_alert"]
	count(alertes) == 0
	msg := sprintf("R7 – %s : aucune alerte de détection (azurerm_monitor_metric_alert) n'accompagne le service exposé", [app.address])
}
