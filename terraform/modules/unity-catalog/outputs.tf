output "metastore_id" {
  description = "ID of the Unity Catalog metastore"
  value       = databricks_metastore.main.id
}

output "metastore_name" {
  description = "Name of the metastore"
  value       = databricks_metastore.main.name
}

output "storage_credential_id" {
  description = "ID of the storage credential"
  value       = databricks_storage_credential.main.id
}

output "storage_credential_name" {
  description = "Name of the storage credential"
  value       = databricks_storage_credential.main.name
}

# Catalog outputs
output "catalog_banking_raw_name" {
  description = "Name of the banking_raw catalog"
  value       = databricks_catalog.banking_raw.name
}

output "catalog_banking_standardized_name" {
  description = "Name of the banking_standardized catalog"
  value       = databricks_catalog.banking_standardized.name
}

output "catalog_banking_curated_name" {
  description = "Name of the banking_curated catalog"
  value       = databricks_catalog.banking_curated.name
}

# Schema outputs
output "schema_germany_name" {
  description = "Full name of the Germany schema"
  value       = "${databricks_catalog.banking_raw.name}.${databricks_schema.germany.name}"
}

output "schema_netherlands_name" {
  description = "Full name of the Netherlands schema"
  value       = "${databricks_catalog.banking_raw.name}.${databricks_schema.netherlands.name}"
}

output "schema_customers_name" {
  description = "Full name of the customers schema"
  value       = "${databricks_catalog.banking_standardized.name}.${databricks_schema.customers.name}"
}

output "schema_customer_analytics_name" {
  description = "Full name of the customer_analytics schema"
  value       = "${databricks_catalog.banking_curated.name}.${databricks_schema.customer_analytics.name}"
}
