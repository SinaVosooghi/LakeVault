output "workspace_id" {
  description = "ID of the Databricks workspace"
  value       = azurerm_databricks_workspace.main.id
}

output "workspace_url" {
  description = "URL of the Databricks workspace"
  value       = "https://${azurerm_databricks_workspace.main.workspace_url}"
}

output "workspace_resource_id" {
  description = "Azure resource ID of the workspace"
  value       = azurerm_databricks_workspace.main.workspace_id
}

output "managed_resource_group_name" {
  description = "Name of the managed resource group"
  value       = azurerm_databricks_workspace.main.managed_resource_group_name
}

output "access_connector_id" {
  description = "ID of the Databricks Access Connector"
  value       = azurerm_databricks_access_connector.unity.id
}

output "access_connector_principal_id" {
  description = "Principal ID of the Access Connector managed identity"
  value       = azurerm_databricks_access_connector.unity.identity[0].principal_id
}
