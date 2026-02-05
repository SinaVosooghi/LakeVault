variable "metastore_name" {
  description = "Name of the Unity Catalog metastore"
  type        = string
}

variable "metastore_region" {
  description = "Region for the metastore"
  type        = string
}

variable "storage_account_id" {
  description = "ID of the ADLS Gen2 storage account"
  type        = string
}

variable "storage_account_name" {
  description = "Name of the storage account"
  type        = string
}

variable "bronze_container_name" {
  description = "Name of the bronze container"
  type        = string
}

variable "silver_container_name" {
  description = "Name of the silver container"
  type        = string
}

variable "gold_container_name" {
  description = "Name of the gold container"
  type        = string
}

variable "databricks_workspace_id" {
  description = "ID of the Databricks workspace to assign metastore to"
  type        = string
}

variable "access_connector_id" {
  description = "ID of the Databricks Access Connector"
  type        = string
}
