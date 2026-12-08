package main

import rego.v1

digest := "ghcr.io/efrei-st2dso/coffre@sha256:0000000000000000000000000000000000000000000000000000000000000000"

app_saine := {
	"address": "azurerm_container_app.api",
	"type": "azurerm_container_app",
	"change": {"after": {
		"ingress": [{"external_enabled": true, "allow_insecure_connections": false}],
		"identity": [{"type": "SystemAssigned"}],
		"template": [{"container": [{"name": "api", "image": digest}]}],
		"secret": [],
	}},
}

alerte := {"address": "azurerm_monitor_metric_alert.a", "type": "azurerm_monitor_metric_alert", "change": {"after": {}}}

stockage_sain := {
	"address": "azurerm_storage_account.coffre",
	"type": "azurerm_storage_account",
	"change": {"after": {
		"min_tls_version": "TLS1_2",
		"https_traffic_only_enabled": true,
		"allow_nested_items_to_be_public": false,
		"shared_access_key_enabled": false,
	}},
}

avec(ressources) := {"resource_changes": ressources}

# --- Plan sain : aucun refus --------------------------------------------------------

test_plan_sain_accepte if {
	count(deny) == 0 with input as avec([app_saine, alerte, stockage_sain])
}

# --- R1 -----------------------------------------------------------------------------

test_r1_refuse_http_expose if {
	r := object.union(app_saine, {"change": {"after": {"ingress": [{"external_enabled": true, "allow_insecure_connections": true}]}}})
	denied := deny with input as avec([r, alerte])
	some msg in denied
	startswith(msg, "R1")
}

# --- R2 -----------------------------------------------------------------------------

test_r2_refuse_tls_ancien if {
	s := object.union(stockage_sain, {"change": {"after": {"min_tls_version": "TLS1_0"}}})
	some msg in deny with input as avec([s])
	startswith(msg, "R2")
}

test_r2_refuse_http_stockage if {
	s := object.union(stockage_sain, {"change": {"after": {"https_traffic_only_enabled": false}}})
	some msg in deny with input as avec([s])
	startswith(msg, "R2")
}

# --- R3 -----------------------------------------------------------------------------

test_r3_refuse_conteneur_public if {
	c := {"address": "azurerm_storage_container.x", "type": "azurerm_storage_container", "change": {"after": {"name": "x", "container_access_type": "blob"}}}
	some msg in deny with input as avec([c])
	startswith(msg, "R3")
}

test_r3_accepte_conteneur_prive if {
	c := {"address": "azurerm_storage_container.x", "type": "azurerm_storage_container", "change": {"after": {"name": "x", "container_access_type": "private"}}}
	count(deny) == 0 with input as avec([c])
}

test_r3_refuse_acces_anonyme_possible if {
	s := object.union(stockage_sain, {"change": {"after": {"allow_nested_items_to_be_public": true}}})
	some msg in deny with input as avec([s])
	startswith(msg, "R3")
}

test_r3_refuse_cle_de_compte_active if {
	s := object.union(stockage_sain, {"change": {"after": {"shared_access_key_enabled": true}}})
	some msg in deny with input as avec([s])
	startswith(msg, "R3")
}

# --- R4 -----------------------------------------------------------------------------

test_r4_refuse_secret_dans_l_application if {
	r := object.union(app_saine, {"change": {"after": {"secret": [{"name": "cle", "value": "x"}]}}})
	some msg in deny with input as avec([r, alerte])
	startswith(msg, "R4")
}

# --- R5 -----------------------------------------------------------------------------

test_r5_refuse_image_par_tag if {
	r := object.union(app_saine, {"change": {"after": {"template": [{"container": [{"name": "api", "image": "ghcr.io/efrei-st2dso/coffre:latest"}]}]}}})
	some msg in deny with input as avec([r, alerte])
	startswith(msg, "R5")
}

# --- R6 -----------------------------------------------------------------------------

test_r6_refuse_application_sans_identite if {
	r := object.union(app_saine, {"change": {"after": {"identity": []}}})
	some msg in deny with input as avec([r, alerte])
	startswith(msg, "R6")
}

# --- R7 -----------------------------------------------------------------------------

test_r7_refuse_service_sans_alerte if {
	some msg in deny with input as avec([app_saine])
	startswith(msg, "R7")
}
