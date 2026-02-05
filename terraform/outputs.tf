output "resource_group_name" {
  description = "Name of the resource group"
  value       = azurerm_resource_group.main.name
}

output "resource_group_id" {
  description = "ID of the resource group"
  value       = azurerm_resource_group.main.id
}

# Storage outputs
output "storage_account_name" {
  description = "Name of the ADLS Gen2 storage account"
  value       = module.storage.storage_account_name
}

output "storage_account_id" {
  description = "ID of the storage account"
  value       = module.storage.storage_account_id
}

output "bronze_container_name" {
  description = "Name of the bronze container"
  value       = module.storage.bronze_container_name
}

output "silver_container_name" {
  description = "Name of the silver container"
  value       = module.storage.silver_container_name
}

output "gold_container_name" {
  description = "Name of the gold container"
  value       = module.storage.gold_container_name
}

output "storage_primary_dfs_endpoint" {
  description = "Primary DFS endpoint for ADLS Gen2"
  value       = module.storage.primary_dfs_endpoint
}

# Databricks outputs
output "databricks_workspace_url" {
  description = "URL of the Databricks workspace"
  value       = module.databricks.workspace_url
}

output "databricks_workspace_id" {
  description = "ID of the Databricks workspace"
  value       = module.databricks.workspace_id
}

output "databricks_managed_resource_group" {
  description = "Managed resource group for Databricks"
  value       = module.databricks.managed_resource_group_name
}

# Unity Catalog outputs
output "unity_catalog_metastore_id" {
  description = "ID of the Unity Catalog metastore"
  value       = module.unity_catalog.metastore_id
}

output "unity_catalog_storage_credential_id" {
  description = "ID of the storage credential"
  value       = module.unity_catalog.storage_credential_id
}

# Connection strings (for notebook configuration)
output "adls_connection_string" {
  description = "Connection string pattern for ADLS Gen2 access"
  value       = "abfss://<container>@${module.storage.storage_account_name}.dfs.core.windows.net/"
}

output "bronze_path" {
  description = "Full path to bronze container"
  value       = "abfss://${module.storage.bronze_container_name}@${module.storage.storage_account_name}.dfs.core.windows.net/"
}

output "silver_path" {
  description = "Full path to silver container"
  value       = "abfss://${module.storage.silver_container_name}@${module.storage.storage_account_name}.dfs.core.windows.net/"
}

output "gold_path" {
  description = "Full path to gold container"
  value       = "abfss://${module.storage.gold_container_name}@${module.storage.storage_account_name}.dfs.core.windows.net/"
}
