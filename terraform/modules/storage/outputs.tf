output "storage_account_id" {
  description = "ID of the storage account"
  value       = azurerm_storage_account.datalake.id
}

output "storage_account_name" {
  description = "Name of the storage account"
  value       = azurerm_storage_account.datalake.name
}

output "primary_dfs_endpoint" {
  description = "Primary DFS endpoint for ADLS Gen2"
  value       = azurerm_storage_account.datalake.primary_dfs_endpoint
}

output "primary_blob_endpoint" {
  description = "Primary blob endpoint"
  value       = azurerm_storage_account.datalake.primary_blob_endpoint
}

output "bronze_container_name" {
  description = "Name of the bronze container"
  value       = azurerm_storage_container.bronze.name
}

output "silver_container_name" {
  description = "Name of the silver container"
  value       = azurerm_storage_container.silver.name
}

output "gold_container_name" {
  description = "Name of the gold container"
  value       = azurerm_storage_container.gold.name
}

output "unity_catalog_container_name" {
  description = "Name of the Unity Catalog container"
  value       = azurerm_storage_container.unity_catalog.name
}
