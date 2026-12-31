locals {
  baseline_workload_roles = {
    probe_events_receiver              = { workload = "probe", role_definition_name = "Azure Event Hubs Data Receiver", scope = module.eventhubs.resource_eventhubs["document-events"].id }
    probe_single_action_contributor    = { workload = "probe", role_definition_name = "Storage Blob Data Contributor", scope = module.storage.containers.single_action.id }
    verifier_single_action_reader      = { workload = "verifier", role_definition_name = "Storage Blob Data Reader", scope = module.storage.containers.single_action.id }
    loadgen_events_sender              = { workload = "loadgen", role_definition_name = "Azure Event Hubs Data Sender", scope = module.eventhubs.resource_eventhubs["document-events"].id }
    loadgen_ledger_contributor         = { workload = "loadgen", role_definition_name = "Storage Blob Data Contributor", scope = module.storage.containers.ledger.id }
    enrichment_events_receiver         = { workload = "enrichment-consumer", role_definition_name = "Azure Event Hubs Data Receiver", scope = module.eventhubs.resource_eventhubs["document-events"].id }
    enrichment_state_sender            = { workload = "enrichment-consumer", role_definition_name = "Azure Event Hubs Data Sender", scope = azurerm_eventhub.state.id }
    enrichment_dlq_sender              = { workload = "enrichment-consumer", role_definition_name = "Azure Event Hubs Data Sender", scope = module.eventhubs.resource_eventhubs["document-events-dlq"].id }
    enrichment_claim_check_contributor = { workload = "enrichment-consumer", role_definition_name = "Storage Blob Data Contributor", scope = module.storage.containers.claim_check.id }
    verifier_events_receiver           = { workload = "verifier", role_definition_name = "Azure Event Hubs Data Receiver", scope = module.eventhubs.resource_eventhubs["document-events"].id }
    verifier_ledger_reader             = { workload = "verifier", role_definition_name = "Storage Blob Data Reader", scope = module.storage.containers.ledger.id }
    verifier_results_contributor       = { workload = "verifier", role_definition_name = "Storage Blob Data Contributor", scope = module.storage.containers.verifier.id }
  }
  native_monitoring_roles = {
    for workload in ["loadgen", "probe", "verifier", "enrichment-consumer"] :
    "${workload}_native_monitoring_contributor" => {
      workload             = workload
      role_definition_name = "Storage Blob Data Contributor"
      scope                = module.storage.containers.native_monitoring.id
    }
  }
  workload_roles = merge(local.baseline_workload_roles, var.probe_namespace_data_roles ? {
    probe_namespace_sender   = { workload = "probe", role_definition_name = "Azure Event Hubs Data Sender", scope = module.eventhubs.resource_id }
    probe_namespace_receiver = { workload = "probe", role_definition_name = "Azure Event Hubs Data Receiver", scope = module.eventhubs.resource_id }
    } : {}, var.probe_namespace_owner_enabled ? {
    probe_namespace_owner = { workload = "probe", role_definition_name = "Azure Event Hubs Data Owner", scope = module.eventhubs.resource_id }
  } : {})
}

resource "azurerm_role_assignment" "workload" {
  for_each                         = local.workload_roles
  role_definition_name             = each.value.role_definition_name
  principal_id                     = local.persistent.workload_identities[each.value.workload].principal_id
  scope                            = each.value.scope
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}

# ADR-003 and ADR-024: loadgen may send to the dedicated K03 producer topic, and only while that topic exists.
# This grant stays out of local.workload_roles because the probe_v2_role_scope output reports every entry of that map.
resource "azurerm_role_assignment" "k03_producer_sender" {
  count                            = var.k03_producer_topic_enabled ? 1 : 0
  role_definition_name             = "Azure Event Hubs Data Sender"
  principal_id                     = local.persistent.workload_identities["loadgen"].principal_id
  scope                            = module.eventhubs.resource_eventhubs["k03-producer"].id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}

resource "azurerm_role_assignment" "native_monitoring" {
  for_each                         = local.native_monitoring_roles
  role_definition_name             = each.value.role_definition_name
  principal_id                     = local.persistent.workload_identities[each.value.workload].principal_id
  scope                            = each.value.scope
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}

resource "azurerm_role_assignment" "consumer_record" {
  for_each = {
    enrichment_consumer_record_contributor = { workload = "enrichment-consumer", role_definition_name = "Storage Blob Data Contributor" }
    verifier_consumer_record_reader        = { workload = "verifier", role_definition_name = "Storage Blob Data Reader" }
  }
  role_definition_name             = each.value.role_definition_name
  principal_id                     = local.persistent.workload_identities[each.value.workload].principal_id
  scope                            = module.storage.containers.consumer_record.id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}

resource "azurerm_role_assignment" "workflow_evidence_reader" {
  for_each                         = toset(["ledger", "verifier", "single_action", "native_monitoring", "consumer_record"])
  role_definition_name             = "Storage Blob Data Reader"
  principal_id                     = local.persistent.workflow_principal_id
  scope                            = module.storage.containers[each.key].id
  principal_type                   = "ServicePrincipal"
  skip_service_principal_aad_check = true
}
